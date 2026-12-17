"""F4 レシート読み取りのテスト（Azure OpenAI は呼ばずに、_call_api を差し替えて確かめる）"""
import json

import pytest

import receipt

JPEG = b"\xff\xd8\xff fake image"
PDF = b"%PDF-1.4 fake pdf"


def make_response(values):
    """Responses API の返事の形を作る"""
    return {
        "output": [
            {"type": "reasoning", "summary": []},
            {"type": "message", "content": [{"type": "output_text", "text": json.dumps(values, ensure_ascii=False)}]},
        ]
    }


@pytest.fixture
def settings(monkeypatch):
    monkeypatch.setattr(receipt, "ENV_FILE", receipt.Path("/nonexistent/.env"))
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://example.openai.azure.com")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT", "test-deployment")


def test_f4_reads_amount_date_item(settings, monkeypatch):
    monkeypatch.setattr(receipt, "_call_api", lambda *args: make_response({"amount": 1280, "date": "2026-12-10", "item": "備品代"}))
    assert receipt.read_receipt(JPEG, "image/jpeg") == {"amount": 1280, "date": "2026-12-10", "item": "備品代"}


def test_f4_invalid_values_become_blank(settings, monkeypatch):
    monkeypatch.setattr(receipt, "_call_api", lambda *args: make_response({"amount": 0, "date": "12/10", "item": "食費"}))
    assert receipt.read_receipt(JPEG, "image/jpeg") is None


def test_f4_partly_read(settings, monkeypatch):
    monkeypatch.setattr(receipt, "_call_api", lambda *args: make_response({"amount": 500, "date": None, "item": None}))
    assert receipt.read_receipt(JPEG, "image/jpeg") == {"amount": 500, "date": None, "item": None}


def test_f4_no_settings_falls_back_to_manual(monkeypatch):
    monkeypatch.setattr(receipt, "ENV_FILE", receipt.Path("/nonexistent/.env"))
    for key in ["AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_DEPLOYMENT"]:
        monkeypatch.delenv(key, raising=False)
    assert receipt.read_receipt(JPEG, "image/jpeg") is None


def test_f4_api_error_falls_back_to_manual(settings, monkeypatch):
    def fail(*args):
        raise receipt.urllib.error.URLError("network down")
    monkeypatch.setattr(receipt, "_call_api", fail)
    assert receipt.read_receipt(JPEG, "image/jpeg") is None


def test_f4_rejects_unsupported_file(settings):
    assert receipt.read_receipt(b"GIF89a", "image/gif") is None


def test_f4_reads_pdf(settings, monkeypatch):
    values = {"amount": 1280, "date": "2026-12-10", "item": "備品代"}
    monkeypatch.setattr(
        receipt, "_call_api", lambda *args: make_response(values)
    )
    assert receipt.read_receipt(PDF, "application/pdf") == values


def test_f4_rejects_too_large_pdf(settings):
    too_large = b"%PDF-" + b"x" * receipt.MAX_IMAGE_BYTES
    assert receipt.read_receipt(too_large, "application/pdf") is None


def test_f4_pdf_is_sent_as_file(settings, monkeypatch):
    sent = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            values = {"amount": 300, "date": "2026-12-01", "item": "その他"}
            return json.dumps(make_response(values)).encode("utf-8")

    def fake_urlopen(request, timeout):
        sent["body"] = json.loads(request.data.decode("utf-8"))
        return FakeResponse()

    monkeypatch.setattr(receipt.urllib.request, "urlopen", fake_urlopen)
    receipt.read_receipt(PDF, "application/pdf")
    content = sent["body"]["input"][0]["content"]
    assert content[0]["type"] == "input_text"
    assert content[1]["type"] == "input_file"
    assert content[1]["filename"].endswith(".pdf")
    assert content[1]["file_data"].startswith(
        "data:application/pdf;base64,"
    )


def test_f4_rejects_too_large_image(settings):
    assert receipt.read_receipt(b"x" * (receipt.MAX_IMAGE_BYTES + 1), "image/jpeg") is None


def test_f4_request_matches_responses_api(settings, monkeypatch):
    sent = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps(make_response({"amount": 300, "date": "2026-12-01", "item": "その他"})).encode("utf-8")

    def fake_urlopen(request, timeout):
        sent["url"] = request.full_url
        sent["key"] = request.get_header("Api-key")
        sent["body"] = json.loads(request.data.decode("utf-8"))
        return FakeResponse()

    monkeypatch.setattr(receipt.urllib.request, "urlopen", fake_urlopen)
    assert receipt.read_receipt(JPEG, "image/jpeg") == {"amount": 300, "date": "2026-12-01", "item": "その他"}
    assert sent["url"] == "https://example.openai.azure.com/openai/responses?api-version=2025-04-01-preview"
    assert sent["key"] == "test-key"
    assert sent["body"]["model"] == "test-deployment"
    image = sent["body"]["input"][0]["content"][1]
    assert image["type"] == "input_image" and image["image_url"].startswith("data:image/jpeg;base64,")
    assert sent["body"]["text"]["format"]["type"] == "json_schema"


def test_f4_unsupported_type_reason_is_logged(settings, caplog):
    receipt.read_receipt(b"heic", "image/heic")
    assert "image/heic" in caplog.text


def test_f4_too_large_reason_is_logged(settings, caplog):
    receipt.read_receipt(b"x" * (receipt.MAX_IMAGE_BYTES + 1), "image/jpeg")
    assert "5MB" in caplog.text


def test_f4_http_error_code_is_logged(settings, monkeypatch, caplog):
    def fail(*args):
        raise receipt.urllib.error.HTTPError(
            "https://example", 401, "Unauthorized", {}, None
        )
    monkeypatch.setattr(receipt, "_call_api", fail)
    assert receipt.read_receipt(JPEG, "image/jpeg") is None
    assert "401" in caplog.text
    assert "test-key" not in caplog.text


def test_f4_all_blank_reason_is_logged(settings, monkeypatch, caplog):
    values = {"amount": None, "date": None, "item": None}
    monkeypatch.setattr(
        receipt, "_call_api", lambda *args: make_response(values)
    )
    assert receipt.read_receipt(JPEG, "image/jpeg") is None
    assert "読み取れた値がなかった" in caplog.text
