"""画面のテスト。

F4：レシートの読み取り（POST /receipt）。Azure OpenAI は呼ばずに、
receipt.read_receipt を差し替えて確かめる。
F8：保存したあとの残高の再計算と、入出金一覧（/entries）。
"""
import io

import pytest

import app as app_module
import db
import receipt

FULL_RESULT = {"amount": 1210, "date": "2026-12-16", "item": "備品代"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    # テストごとに空のデータベースを使う
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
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
    # Windows のファイル選択で PDF が出るよう、拡張子 .pdf も書く
    accept = 'accept="image/jpeg,image/png,image/webp,application/pdf,.pdf"'
    assert accept in html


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


def post_entry(client, kind, amount, date="2026-12-16"):
    return client.post(
        "/entries/new",
        data={
            "date": date,
            "kind": kind,
            "item": "その他",
            "method": "現金",
            "amount": str(amount),
        },
    )


def test_f8_saved_entry_goes_to_entry_list(client):
    response = post_entry(client, "収入", 3000)
    assert response.status_code == 302
    assert response.headers["Location"].startswith("/entries")
    assert len(db.get_entries()) == 1


def test_f8_saved_message_is_shown(client):
    response = post_entry(client, "収入", 3000)
    html = client.get(response.headers["Location"]).get_data(as_text=True)
    assert "保存しました" in html


def test_f8_balance_is_recalculated_after_each_save(client):
    post_entry(client, "収入", 3000)
    html = client.get("/entries").get_data(as_text=True)
    assert 'class="balance-now">3,000円' in html
    post_entry(client, "支出", 1210)
    html = client.get("/entries").get_data(as_text=True)
    assert 'class="balance-now">1,790円' in html


def test_f8_entry_list_shows_balance_of_each_row(client):
    post_entry(client, "収入", 3000, "2026-04-01")
    post_entry(client, "支出", 1210, "2026-04-10")
    post_entry(client, "収入", 3000, "2026-05-01")
    html = client.get("/entries").get_data(as_text=True)
    row_balances = [
        '<td class="balance-cell">3,000円</td>',
        '<td class="balance-cell">1,790円</td>',
        '<td class="balance-cell">4,790円</td>',
    ]
    positions = [html.index(text) for text in row_balances]
    assert positions == sorted(positions)


def test_f8_entry_list_without_entries(client):
    response = client.get("/entries")
    assert response.status_code == 200
    assert 'class="balance-now">0円' in response.get_data(as_text=True)


def test_f8_amount_not_number_is_not_saved(client):
    response = post_entry(client, "収入", "abc")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "保存しませんでした。入力を見直してください。" in html
    assert db.get_entries() == []


def test_f6_home_shows_balance(client):
    post_entry(client, "収入", 3000)
    post_entry(client, "支出", 1210)
    html = client.get("/").get_data(as_text=True)
    assert '<p class="balance-big">1,790円</p>' in html


def test_f6_balance_is_at_top_of_home(client):
    html = client.get("/").get_data(as_text=True)
    main = html[html.index("<main>"):]
    assert main.index("balance-big") < main.index("入出金を入力する")


def test_f6_balance_of_no_entries_is_zero(client):
    html = client.get("/").get_data(as_text=True)
    assert '<p class="balance-big">0円</p>' in html


def test_f6_minus_balance_is_red(client):
    post_entry(client, "支出", 500)
    html = client.get("/").get_data(as_text=True)
    assert '<p class="balance-big balance-minus">-500円</p>' in html


def test_f6_plus_balance_is_not_red(client):
    post_entry(client, "収入", 500)
    html = client.get("/").get_data(as_text=True)
    assert "balance-minus" not in html


def test_f6_home_has_entry_new_button(client):
    html = client.get("/").get_data(as_text=True)
    assert (
        '<a href="/entries/new" class="button-primary">入出金を入力する</a>'
        in html
    )


def test_f4_pdf_type_is_passed_to_read_receipt(client, monkeypatch):
    received = use_result(monkeypatch, FULL_RESULT)
    client.post(
        "/receipt",
        data={
            "receipt": (
                io.BytesIO(b"%PDF-1.4"), "receipt.pdf", "application/pdf"
            )
        },
        content_type="multipart/form-data",
    )
    assert received["mime_type"] == "application/pdf"


def test_f4_read_success_message_is_shown(client, monkeypatch):
    use_result(monkeypatch, FULL_RESULT)
    html = post_receipt(client).get_data(as_text=True)
    assert (
        '<p class="info-box">'
        "レシートから読み取りました。内容を確かめてから保存してください</p>"
    ) in html
    assert "読み取れませんでした" not in html


def test_f4_success_message_is_not_shown_when_unread(client, monkeypatch):
    use_result(monkeypatch, None)
    html = post_receipt(client).get_data(as_text=True)
    assert "レシートから読み取りました" not in html
