"""残高・集計・未入金者の計算。"""


def _calc_change(entry):
    """1件の入出金で残高がいくら増えるか（支出ならマイナス）を返す。"""
    if entry["kind"] == "収入":
        return entry["amount"]
    if entry["kind"] == "支出":
        return -entry["amount"]
    # TODO: 収入・支出のどちらでもない記録の扱いは spec.md に書かれていない
    return 0


def calc_balance(entries):
    """残高（収入の合計 − 支出の合計）を返す。"""
    return sum(_calc_change(entry) for entry in entries)


def calc_entry_balances(entries):
    """各行の時点での残高を "balance" に入れた entry のリストを返す。

    entries は並べたい順（日付の古い順）で渡す。渡した entries は変更しない。
    """
    rows = []
    balance = 0
    for entry in entries:
        balance += _calc_change(entry)
        rows.append({**entry, "balance": balance})
    return rows
