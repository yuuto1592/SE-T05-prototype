"""自治会会計管理アプリ本体。画面ごとのルート（URLと処理）を書く。"""
from flask import Flask, render_template, request

import receipt

# TODO: 結合のときに db.py の ITEMS・METHODS と1つにまとめる
ITEMS = ["会費", "備品代", "イベント費", "通信費", "その他"]
METHODS = ["現金", "銀行振込"]

RECEIPT_ERROR_MESSAGE = "読み取れませんでした。手で入力してください"

app = Flask(__name__)


def make_empty_entry():
    """空の入力フォーム用の entry を作る。"""
    return {
        "date": "",
        "kind": "",
        "item": "",
        "method": "",
        "amount": "",
        "member_name": "",
    }


def render_entry_new(entry, messages):
    """入出金の入力画面を表示する。"""
    return render_template(
        "entry_new.html",
        entry=entry,
        messages=messages,
        items=ITEMS,
        methods=METHODS,
    )


@app.route("/entries/new", methods=["GET", "POST"])
def entry_new():
    """入出金の入力画面。"""
    if request.method == "POST":
        # TODO: 保存の処理（F7の入力チェック、F8の保存と残高の再計算）はまだない。
        # 入力した内容はフォームに残して、画面をそのまま表示する。
        entry = make_empty_entry()
        entry.update({key: request.form.get(key, "") for key in entry})
        return render_entry_new(entry, ["保存の機能はまだ準備中です"])
    return render_entry_new(make_empty_entry(), [])


@app.route("/receipt", methods=["POST"])
def receipt_upload():
    """レシート画像を読み取り、入力フォームにあらかじめ入れて表示する（保存はしない）。"""
    entry = make_empty_entry()
    image = request.files.get("receipt")
    if not image:
        return render_entry_new(entry, [RECEIPT_ERROR_MESSAGE])
    result = receipt.read_receipt(image.read(), image.mimetype)
    if result is None:
        return render_entry_new(entry, [RECEIPT_ERROR_MESSAGE])
    # 読み取れなかった値（None）は空欄にする
    entry.update(
        {key: value for key, value in result.items() if value is not None}
    )
    # TODO: 収入/支出の区分を「支出」とあらかじめ入れてよいかは spec.md に書かれていない
    return render_entry_new(entry, [])
