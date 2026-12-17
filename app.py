"""自治会会計管理アプリ本体。画面ごとのルート（URLと処理）を書く。"""
from flask import Flask, redirect, render_template, request, url_for

import calc
import db
import receipt

# TODO: 結合のときに db.py の ITEMS・METHODS と1つにまとめる
ITEMS = ["会費", "備品代", "イベント費", "通信費", "その他"]
METHODS = ["現金", "銀行振込"]

RECEIPT_ERROR_MESSAGE = "読み取れませんでした。手で入力してください"
RECEIPT_READ_MESSAGE = (
    "レシートから読み取りました。内容を確かめてから保存してください"
)
NOT_SAVED_MESSAGE = "保存しませんでした。入力を見直してください。"
SAVED_MESSAGE = "保存しました"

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


def render_entry_new(entry, messages, notices=None):
    """入出金の入力画面を表示する。

    messages は警告（赤い枠）、notices はお知らせ（青い枠）として表示する。
    """
    return render_template(
        "entry_new.html",
        entry=entry,
        messages=messages,
        notices=notices or [],
        items=ITEMS,
        methods=METHODS,
    )


@app.route("/")
def home():
    """ホーム画面。一番上に、いまの残高を大きな文字で表示する。"""
    # TODO: 未入金者の人数は、F1（calc.py の未入金者の計算）ができたら渡す
    return render_template(
        "home.html", balance=calc.calc_balance(db.get_entries())
    )


@app.route("/entries")
def entry_list():
    """入出金一覧。表示のたびに、すべての入出金から残高を計算し直す。"""
    entries = db.get_entries()
    messages = [SAVED_MESSAGE] if request.args.get("saved") else []
    return render_template(
        "entry_list.html",
        rows=calc.calc_entry_balances(entries),
        balance=calc.calc_balance(entries),
        messages=messages,
    )


@app.route("/entries/new", methods=["GET", "POST"])
def entry_new():
    """入出金の入力画面。保存したら入出金一覧に移る。"""
    if request.method == "GET":
        return render_entry_new(make_empty_entry(), [])
    entry = make_empty_entry()
    entry.update({key: request.form.get(key, "") for key in entry})
    # TODO: F7 の checker.check_entry() ができたら、ここで errors を確かめる
    try:
        amount = int(entry["amount"])
    except ValueError:
        # 入力した内容はフォームに残す
        return render_entry_new(entry, [NOT_SAVED_MESSAGE])
    db.save_entry({**entry, "amount": amount})
    return redirect(url_for("entry_list", saved=1))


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
    return render_entry_new(entry, [], [RECEIPT_READ_MESSAGE])
