# 自治会会計管理アプリ（チームT05）

自治会（町内会）の会計担当の負担を減らすWebアプリのプロトタイプです。入出金を入力すると、入力ミスをチェックしたうえで保存し、残高・未入金者・収支報告を自動で表示します。

- 利用者：会計担当（ペルソナ：田中幸子さん）、内容を確認する役員
- 使っている技術：Python 3、Flask、SQLite

## 初期セットアップ（最初の1回だけ）

必要なもの：Python 3 と Git

1. リポジトリを手元にコピーして、フォルダに入ります。

   ```bash
   git clone https://github.com/yuuto1592/SE-T05-prototype.git
   cd SE-T05-prototype
   ```

2. 仮想環境（このアプリ専用のPython環境）を作って、有効にします。

   Mac・Linux：

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   Windows（PowerShell）：

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

   - Windowsでは `python3` ではなく `python` を使います（以下も同じです）
   - 「スクリプトの実行が無効」と出たときは、`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` を実行してからやり直します
   - 有効になると、行の先頭に `(.venv)` と表示されます

3. 必要なライブラリを入れます。

   ```bash
   pip install -r requirements.txt
   ```

4. テストを実行して、すべて通ることを確かめます。

   ```bash
   python3 -m pytest
   ```

5. レシート読み取り（F4）の設定をします。F4は、授業で配られた Azure OpenAI を使います。`.env.example` をコピーして `.env` を作り、APIキーなどを書き込んでください。

   Mac・Linux：

   ```bash
   cp .env.example .env
   ```

   Windows（PowerShell）：

   ```powershell
   Copy-Item .env.example .env
   ```

   - `.env` は `.gitignore` に入っているので、GitHubには上がりません。APIキーをコードやチャットに貼らないでください
   - `.env` がなくてもアプリは動きます。その場合、レシートは読み取らずに手入力になります

`.venv/`、`__pycache__/`、データベース（`*.db`）、`.env` は `.gitignore` に登録してあり、コミットされません。

## 起動方法

仮想環境を有効にしてから（上の手順2の2行目）、次を実行します。

Mac・Linux:

```bash
python3 -m flask run
```
Windows(PowerShell):

```bash
python -m flask run
```

ブラウザで http://127.0.0.1:5000/ を開きます。テストは `python3 -m pytest` で実行します。

## できること（MVP）

| 番号 | 機能 |
|---|---|
| F1 | 名簿と入金を照合し、未入金者を一覧表示する |
| F2 | 現金受領をワンタップで記録する |
| F3 | 金額を入れると自動計算する |
| F4 | レシート撮影で金額・科目を読み取る |
| F5 | 収支報告書を自動で作成する |
| F6 | ホーム画面の最上部に残高を大きな文字で表示する |
| F7 | 未入力の項目や桁違いの金額を検知する |
| F8 | 記録を保存するたびに残高を再計算する |

各機能の受け入れ条件と業務ルールは [docs/spec.md](docs/spec.md) にあります。

## 画面

| 画面 | URL | 対応する機能 |
|---|---|---|
| ホーム | `/` | F6 |
| 入出金一覧 | `/entries` | F8 |
| 入出金の入力 | `/entries/new` | F3、F4、F7 |
| 未入金者一覧 | `/unpaid` | F1、F2 |
| 収支報告 | `/report` | F5 |

## ファイル構成

```
app.py                 # Flaskアプリ本体。画面ごとのルート（URLと処理）
db.py                  # データベースの作成・保存・読み出し
checker.py             # 入力チェック（未入力・桁違い）
calc.py                # 残高・集計・未入金者の計算
receipt.py             # レシート画像から金額・科目を読み取る（Azure OpenAI）
.env.example           # 環境変数のひな形（コピーして .env を作る）
templates/
  base.html            # 全画面に共通の枠（メニューなど）
  home.html
  entry_list.html
  entry_new.html
  unpaid_list.html
  report.html
static/style.css       # 画面の見た目
tests/                 # pytest のテスト（test_<モジュール名>.py）
requirements.txt
.gitignore             # コミットしないファイル（仮想環境・データベース・.env など）
README.md
AGENTS.md
```

- 計算やチェックの処理は `calc.py` や `checker.py` に書き、`app.py` やテンプレートには書かない
- データベースへのアクセスは必ず `db.py` を通す
- ここにないファイルやフォルダを新しく作るときは、理由をPull Requestに書く

## 開発に参加する人へ

- 作業の前に `git pull` し、機能ごとのブランチ（例：`develop-f7-input-check`）で作業します
- `main` へは Pull Request で取り込み、別のメンバーが動作を確認してからマージします
- 名前の付け方とコードのルールは [AGENTS.md](AGENTS.md) にまとめています。AIに作業を頼むときも、このファイルに従わせます
