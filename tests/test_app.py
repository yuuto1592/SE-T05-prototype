"""F4 レシートの読み取り画面（POST /receipt）のテスト。

Azure OpenAI は呼ばずに、receipt.read_receipt を差し替えて確かめる。
"""
import io

import pytest

import app as app_module
import receipt

FULL_RESULT = {"amount": 1210, "date": "2026-12-16", "item": "備品代"}


@pytest.fixture
def client():
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def use_result(monkeypatch, result):
    """read_receipt が result を返すように差し替え、受け取った引数を記録する。"""
    received = {}

    def fake_read_receipt(image_bytes, mime_type):
        received["image_bytes"] = image_bytes
        received["mime_type"] = mime_type
        return result

    monkeypatch.setattr(receipt, "read_receipt", fake_read_receipt)
    return received


def post_receipt(client, data=b"dummy image"):
    return client.post(
        "/receipt",
        data={"receipt": (io.BytesIO(data), "receipt.jpg", "image/jpeg")},
        content_type="multipart/form-data",
    )


def test_f4_entry_new_has_receipt_upload_form(client):
    html = client.get("/entries/new").get_data(as_text=True)
    assert 'action="/receipt"' in html
    assert 'enctype="multipart/form-data"' in html
    assert 'accept="image/jpeg,image/png,image/webp"' in html


def test_f4_image_and_type_are_passed_to_read_receipt(client, monkeypatch):
    received = use_result(monkeypatch, FULL_RESULT)
    post_receipt(client, b"jpeg bytes")
    assert received == {"image_bytes": b"jpeg bytes", "mime_type": "image/jpeg"}


def test_f4_read_values_are_put_into_form(client, monkeypatch):
    use_result(monkeypatch, FULL_RESULT)
    html = post_receipt(client).get_data(as_text=True)
    assert 'value="1210"' in html
    assert 'value="2026-12-16"' in html
    assert '<option value="備品代" selected>' in html


def test_f4_unread_values_are_blank(client, monkeypatch):
    use_result(monkeypatch, {"amount": 500, "date": None, "item": None})
    html = post_receipt(client).get_data(as_text=True)
    assert 'value="500"' in html
    assert 'name="date" value=""' in html
    assert "None" not in html


def test_f4_read_values_are_not_saved_automatically(client, monkeypatch):
    use_result(monkeypatch, FULL_RESULT)
    response = post_receipt(client)
    html = response.get_data(as_text=True)
    # 保存せずに入力画面を表示し、「保存する」ボタンで確認させる
    assert response.status_code == 200
    assert "保存しました" not in html
    assert "保存する" in html


def test_f4_unreadable_receipt_shows_message(client, monkeypatch):
    use_result(monkeypatch, None)
    html = post_receipt(client).get_data(as_text=True)
    assert "読み取れませんでした。手で入力してください" in html
    assert 'name="amount" min="1" step="1" value=""' in html


def test_f4_no_file_shows_message(client):
    response = client.post(
        "/receipt", data={}, content_type="multipart/form-data"
    )
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "読み取れませんでした。手で入力してください" in html
