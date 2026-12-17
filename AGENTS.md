# AGENTS.md — AIエージェントへの指示

このリポジトリで作業するAIエージェント（GitHub Copilot など）は、このファイルのルールに従うこと。

## 0. 作業前に読むもの

- 仕様（機能F1〜F8の受け入れ条件・業務ルール・画面一覧）：`docs/spec.md`
- アプリの概要と起動方法：`README.md`

仕様は `docs/spec.md` だけを正とする。このファイルと仕様が食い違うときは、作業を止めて質問する。

## 1. 技術の制約

- Python 3 + Flask（画面は Jinja2 テンプレート）、データベースは SQLite（標準の `sqlite3`。ORMは使わない）
- JavaScriptは、入力中の自動計算など必要な部分だけに使う
- 依存ライブラリは `requirements.txt` に書く。新しく追加するときは、理由を報告する
- 外部のWeb API、クラウドサービス、ログイン機能は使わない
  - 例外：F4のレシート読み取りに限り、授業で配られた Azure OpenAI（Responses API）を `receipt.py` から使ってよい。ほかのファイルからは呼ばない
  - エンドポイント・デプロイ名・APIキーは環境変数（`.env`）から読み、コードやリポジトリに書かない。ログや画面にキーを出さない
  - APIが使えないとき（キーがない、通信できない、読み取れない）は、エラーで止めずに手入力に切り替える
  - APIを呼ぶテストは書かない。テストでは API を呼ぶ関数を差し替えて動かす
- 金額はすべて「円」の整数（`int`）で扱う

## 2. ファイルの役割

- 画面ごとのルート（URLと処理）は `app.py`、データベースは `db.py`、入力チェックは `checker.py`、計算は `calc.py`、レシート読み取りは `receipt.py` に書く
- 計算やチェックの処理を `app.py` やテンプレートに書かない
- データベースへのアクセスは必ず `db.py` を通す
- `README.md` のファイル構成にないファイルを作るときは、理由を報告する

## 3. 作業手順

1. 依頼された機能の番号（F1〜F8）の受け入れ条件を `docs/spec.md` で確認する
2. 受け入れ条件をテストとして `tests/` に書く
3. テストが通るように実装する。依頼された機能以外のファイルは変更しない
4. `python3 -m pytest` を実行し、結果と変更したファイルの一覧を報告する
5. 仕様に書かれていない点は推測で決めない。`TODO:` コメントを残すか、質問する
6. MVPの範囲外の機能（LINE通知、金融機関との連携、ログインなど）は追加しない
7. 名前は必ず下の命名規則と用語集を使う。用語集にない言葉が必要になったら、新しく作らずに質問する

## 4. コーディングのルール

- PEP 8 に従う。コメントと画面の文言は日本語で書く
- 関数は1つの役割だけにし、長くなったら分ける
- 画面の文言は、会計に慣れていない人にも分かる言葉にする（専門用語や英語を避ける）
- エラーで画面が真っ白にならないようにし、何をすればよいかを日本語で表示する

## 5. Gitのルール

- `main` に直接 commit・push しない。ブランチ名は 6.5 のとおり
- コミットメッセージには機能番号を付ける
- `.venv/`、`__pycache__/`、`*.db`、`.env`、アップロードされたレシート画像はコミットしない

## 6. 命名規則

AIエージェントやメンバーによって名前がぶれないよう、名前はすべてこの章に従う。迷ったら、この章にある名前を優先する。

### 6.1 用語集（日本語とコード上の名前）

画面やコメントでは日本語、コードでは右の英語を必ず使う。ローマ字（`kaikei`、`nyukin` など）と、表にない言い換え（`record`、`transaction`、`payment` など）は使わない。

| 日本語 | コード上の名前 | 補足 |
|---|---|---|
| 入出金記録（1件） | `entry` | 複数は `entries`。テーブル名も `entries` |
| 収入・支出の区分 | `kind` | 値は日本語の `"収入"` / `"支出"` |
| 項目（科目） | `item` | 値は `"会費"` など`docs/spec.md` の項目名 |
| 支払方法 | `method` | 値は `"現金"` / `"銀行振込"` |
| 金額 | `amount` | 整数の円 |
| 単価・数量 | `unit_price`・`quantity` | F3で使う |
| 日付 | `date` | 文字列 `"YYYY-MM-DD"` |
| 会員 | `member` | 複数は `members`。テーブル名も `members` |
| 会員名 | `member_name` | |
| 会費額 | `MEMBERSHIP_FEE` | 項目の値としては `"会費"` |
| 残高 | `balance` | |
| 未入金者 | `unpaid_members` | |
| 収支報告 | `report` | |
| レシート | `receipt` | |
| 年度 | `fiscal_year` | 4月始まりの年（2026年度 = `2026`） |
| 入力チェックの結果 | `errors` | エラーメッセージ（文字列）のリスト。空なら問題なし |

### 6.2 コードの名前

| 対象 | 書き方 | 例 |
|---|---|---|
| ファイル（モジュール） | 英語の小文字1語、または `snake_case` | `db.py`、`checker.py`、`receipt.py` |
| 関数 | `snake_case`、動詞から始める | `get_entries()`、`save_entry()`、`calc_balance()` |
| 値を返すだけの判定 | `is_` / `has_` で始める | `is_digit_error()`、`has_paid()` |
| 変数 | `snake_case`。リストは複数形、1件は単数形 | `entries`、`entry`、`unpaid_members` |
| 定数 | `UPPER_SNAKE_CASE`、ファイルの先頭に置く | `MEMBERSHIP_FEE`、`ITEMS`、`METHODS`、`DIGIT_ERROR_RATIO` |
| クラス | 原則使わない。必要なときだけ `PascalCase` | |
| 略語 | 使わない。例外は `id`、`db`、`url` のみ | `cnt` ではなく `count` |

関数名の動詞は、意味ごとに次の1つに決める。

| 意味 | 動詞 | 例 |
|---|---|---|
| データベースから読む | `get_` | `get_entries()`、`get_members()` |
| データベースに書く | `save_` | `save_entry()` |
| 計算する | `calc_` | `calc_balance()`、`calc_monthly_totals()` |
| 入力を調べる | `check_` | `check_entry()` → `errors` を返す |
| 画像などから読み取る | `read_` | `read_receipt()` |
| 設定や環境変数を読み込む | `load_` | `load_settings()` |

- そのファイルの中だけで使う関数は、名前の先頭に `_` を付ける（例：`_call_api()`）
- 環境変数の名前は `UPPER_SNAKE_CASE` で、Azure OpenAI の設定は `AZURE_OPENAI_` で始める

### 6.3 画面（URL・関数・テンプレート）

画面ごとに、URL・Flaskの関数名・テンプレート名を次のようにそろえる。新しい画面もこの形に合わせる。

| 画面 | URL | 関数名 | テンプレート |
|---|---|---|---|
| ホーム | `/` | `home` | `home.html` |
| 入出金一覧 | `/entries` | `entry_list` | `entry_list.html` |
| 入出金の入力 | `/entries/new` | `entry_new` | `entry_new.html` |
| 未入金者一覧 | `/unpaid` | `unpaid_list` | `unpaid_list.html` |
| 現金受領の記録（POSTのみ） | `/unpaid/<member_id>/cash` | `unpaid_cash` | なし（`unpaid_list` に戻る） |
| レシートの読み取り（POSTのみ） | `/receipt` | `receipt_upload` | なし（`entry_new.html` を表示） |
| 収支報告 | `/report` | `report` | `report.html` |

- URLは英語の小文字と `-` / `/` だけで書き、ローマ字は使わない
- 画面の中でリンクを書くときは、URLを直接書かずに `url_for('<関数名>')` を使う

### 6.4 データベース

- テーブル名：英語の複数形、`snake_case`（`entries`、`members`）
- 列名：6.1の用語集の名前をそのまま使う（`date`、`kind`、`item`、`method`、`amount`、`member_name`）
- 主キーは `id INTEGER PRIMARY KEY AUTOINCREMENT`

### 6.5 画面の見た目・テスト・Git

| 対象 | 書き方 | 例 |
|---|---|---|
| CSSのクラス | `kebab-case` | `balance-big`、`warn-box`、`button-primary` |
| テストファイル | `tests/test_<モジュール名>.py` | `tests/test_checker.py` |
| テスト関数 | `test_f<機能番号>_<確かめる内容>` | `test_f7_blank_amount_is_rejected` |
| ブランチ | `develop-f<機能番号>-<英語の短い名前>` | `develop-f7-input-check`、`develop-f4-receipt` |
| コミットメッセージ | `F<機能番号>: <何をしたかを日本語で>` | `F7: 桁違いの金額を検知する処理を追加` |

### 6.6 画面に出すメッセージ

同じ種類のメッセージは、次の決まった文にする。`<>` の部分だけを入れ替える。

| 場面 | 文 |
|---|---|
| 未入力 | `<項目名>が入力されていません` |
| 0円以下 | `金額は1円以上で入力してください` |
| 桁違い | `金額 <金額>円 は、いつもの「<項目>」（<中央値>円）と桁が違う可能性があります` |
| 会費の会員未選択 | `会費のときは会員名を選んでください` |
| 保存しなかったとき | `保存しませんでした。入力を見直してください。` |
| レシートを読めなかったとき | `読み取れませんでした。手で入力してください` |
| 保存したとき | `保存しました` |
