"""F8 入出金の保存と読み出しのテスト。"""
import pytest

import db


@pytest.fixture(autouse=True)
def use_test_db(tmp_path, monkeypatch):
    """テストごとに空のデータベースを使う。"""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")


def make_entry(date, kind, amount):
    return {
        "date": date,
        "kind": kind,
        "item": "備品代",
        "method": "現金",
        "amount": amount,
        "member_name": "",
    }


def test_f8_no_entries_at_first():
    assert db.get_entries() == []


def test_f8_saved_entry_is_read_back():
    db.save_entry(make_entry("2026-12-16", "支出", 1210))
    entries = db.get_entries()
    assert len(entries) == 1
    assert entries[0]["date"] == "2026-12-16"
    assert entries[0]["kind"] == "支出"
    assert entries[0]["item"] == "備品代"
    assert entries[0]["method"] == "現金"
    assert entries[0]["amount"] == 1210
    assert entries[0]["member_name"] == ""


def test_f8_amount_is_read_back_as_int():
    db.save_entry(make_entry("2026-12-16", "支出", 1210))
    assert isinstance(db.get_entries()[0]["amount"], int)


def test_f8_entries_are_in_date_order():
    db.save_entry(make_entry("2026-05-01", "収入", 3000))
    db.save_entry(make_entry("2026-04-01", "収入", 3000))
    dates = [entry["date"] for entry in db.get_entries()]
    assert dates == ["2026-04-01", "2026-05-01"]


def test_f8_same_date_entries_are_in_saved_order():
    db.save_entry(make_entry("2026-04-01", "収入", 3000))
    db.save_entry(make_entry("2026-04-01", "支出", 500))
    kinds = [entry["kind"] for entry in db.get_entries()]
    assert kinds == ["収入", "支出"]
