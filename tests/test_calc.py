"""F8 残高の計算のテスト。"""
import calc


def make_entry(kind, amount, date="2026-12-01"):
    return {
        "date": date,
        "kind": kind,
        "item": "その他",
        "method": "現金",
        "amount": amount,
        "member_name": "",
    }


def test_f8_balance_is_income_minus_expense():
    entries = [
        make_entry("収入", 3000),
        make_entry("収入", 3000),
        make_entry("支出", 1210),
    ]
    assert calc.calc_balance(entries) == 4790


def test_f8_balance_of_no_entries_is_zero():
    assert calc.calc_balance([]) == 0


def test_f8_balance_can_be_negative():
    entries = [make_entry("収入", 1000), make_entry("支出", 1500)]
    assert calc.calc_balance(entries) == -500


def test_f8_each_row_has_balance_at_that_time():
    entries = [
        make_entry("収入", 3000, "2026-04-01"),
        make_entry("支出", 1210, "2026-04-10"),
        make_entry("収入", 3000, "2026-05-01"),
    ]
    rows = calc.calc_entry_balances(entries)
    assert [row["balance"] for row in rows] == [3000, 1790, 4790]


def test_f8_entry_balances_keep_entry_values():
    entries = [make_entry("収入", 3000, "2026-04-01")]
    row = calc.calc_entry_balances(entries)[0]
    assert row["date"] == "2026-04-01"
    assert row["amount"] == 3000


def test_f8_entry_balances_do_not_change_given_entries():
    entries = [make_entry("収入", 3000)]
    calc.calc_entry_balances(entries)
    assert "balance" not in entries[0]
