"""データベースの作成・保存・読み出し。データベースへのアクセスは必ずここを通す。"""
import sqlite3
from pathlib import Path

# データベースのファイル（.gitignore の *.db に入るのでコミットされない）
# TODO: ファイル名と置き場所はチームで決める
DB_PATH = Path(__file__).with_name("app.db")

ENTRY_COLUMNS = ["date", "kind", "item", "method", "amount", "member_name"]

CREATE_ENTRIES_TABLE = """
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    kind TEXT NOT NULL,
    item TEXT NOT NULL,
    method TEXT NOT NULL,
    amount INTEGER NOT NULL,
    member_name TEXT NOT NULL DEFAULT ''
)
"""


def _connect():
    """データベースにつなぐ。entries テーブルがなければ作る。"""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute(CREATE_ENTRIES_TABLE)
    return connection


def save_entry(entry):
    """入出金記録を1件保存し、その id を返す。"""
    values = [entry.get(column, "") for column in ENTRY_COLUMNS]
    connection = _connect()
    try:
        with connection:
            cursor = connection.execute(
                "INSERT INTO entries (date, kind, item, method, amount,"
                " member_name) VALUES (?, ?, ?, ?, ?, ?)",
                values,
            )
        return cursor.lastrowid
    finally:
        connection.close()


def get_entries():
    """すべての入出金記録を、日付の古い順（同じ日付は保存した順）で返す。"""
    connection = _connect()
    try:
        rows = connection.execute(
            "SELECT id, date, kind, item, method, amount, member_name"
            " FROM entries ORDER BY date, id"
        ).fetchall()
    finally:
        connection.close()
    return [dict(row) for row in rows]
