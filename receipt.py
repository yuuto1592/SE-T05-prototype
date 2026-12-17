"""レシートの読み取り（F4）

レシートの画像またはPDFを Azure OpenAI（Responses API）に送り、合計金額・日付・項目を読み取る。
読み取れなかったときは None を返し、画面では手入力に切り替える（docs/spec.md の F4）。

使い方（app.py の receipt_upload から呼ぶ）:
    file = request.files["receipt"]
    result = receipt.read_receipt(file.read(), file.mimetype)
    if result is None:
        # 「読み取れませんでした。手で入力してください」を表示して空のフォームを出す
    else:
        # result["amount"], result["date"], result["item"] を入力フォームに入れて表示する
        # （自動では保存しない。会計担当が確認してから保存する）

APIキーなどの設定は環境変数（.env）から読む。キーをこのファイルに書かないこと。
"""
import base64
import json
import logging
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

# TODO: 結合のときに db.py の ITEMS と1つにまとめる
ITEMS = ["会費", "備品代", "イベント費", "通信費", "その他"]

IMAGE_MIME_TYPES = ["image/jpeg", "image/png", "image/webp"]
PDF_MIME_TYPE = "application/pdf"
ALLOWED_MIME_TYPES = IMAGE_MIME_TYPES + [PDF_MIME_TYPE]
MAX_IMAGE_BYTES = 5 * 1024 * 1024   # 5MB（PDFも同じ上限）
TIMEOUT_SECONDS = 30
DEFAULT_API_VERSION = "2025-04-01-preview"
ENV_FILE = Path(__file__).with_name(".env")

PROMPT = (
    "これは自治会の会計で使うレシートの画像またはPDFです。次の3つを読み取ってください。\n"
    "- amount: 支払った合計金額（税込）。円の整数で書く。読み取れなければ null\n"
    "- date: 購入した日付。YYYY-MM-DD の形で書く。読み取れなければ null\n"
    "- item: 買ったものから判断した項目。次のどれか1つ："
    + "、".join(ITEMS)
    + "。判断できなければ null\n"
    "推測で値を作らず、読み取れたものだけを書いてください。"
)

# 返事の形を決める（Structured Outputs）
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "amount": {"type": ["integer", "null"]},
        "date": {"type": ["string", "null"]},
        "item": {"type": ["string", "null"], "enum": ITEMS + [None]},
    },
    "required": ["amount", "date", "item"],
    "additionalProperties": False,
}

logger = logging.getLogger(__name__)


def load_settings():
    """Azure OpenAI の設定を環境変数（なければ .env）から読み込む。足りなければ None を返す"""
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))

    settings = {
        "endpoint": os.environ.get("AZURE_OPENAI_ENDPOINT", "").rstrip("/"),
        "api_key": os.environ.get("AZURE_OPENAI_API_KEY", ""),
        "deployment": os.environ.get("AZURE_OPENAI_DEPLOYMENT", ""),
        "api_version": os.environ.get("AZURE_OPENAI_API_VERSION", DEFAULT_API_VERSION),
    }
    if not (settings["endpoint"] and settings["api_key"] and settings["deployment"]):
        return None
    return settings


def read_receipt(image_bytes, mime_type):
    """レシート画像から {"amount", "date", "item"} を読み取る。読み取れなければ None を返す

    値ごとに読み取れなかったものは None になる（その欄は空欄で表示する）。
    3つとも読み取れなかったときは、関数全体として None を返す。
    """
    if not _is_acceptable_file(image_bytes, mime_type):
        return None

    settings = load_settings()
    if settings is None:
        logger.warning(
            "Azure OpenAI の設定（.env）がないため、レシートは読み取らない"
        )
        return None

    try:
        response = _call_api(settings, image_bytes, mime_type)
        raw = json.loads(_get_output_text(response))
    except urllib.error.HTTPError as error:
        # キーが含まれないよう、返事の番号だけを記録する
        # （401：キーか接続先の誤り、404：接続先・デプロイ名・バージョンの誤り）
        logger.warning(
            "レシートの読み取りに失敗した: HTTPError %s", error.code
        )
        return None
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, TypeError) as error:
        # キーが含まれないよう、エラーの種類だけを記録する
        logger.warning("レシートの読み取りに失敗した: %s", type(error).__name__)
        return None

    result = _normalize(raw)
    if all(value is None for value in result.values()):
        logger.warning("レシートから読み取れた値がなかった")
        return None
    return result


def _is_acceptable_file(file_bytes, mime_type):
    """受け付けるファイルか調べ、受け付けないときは理由を記録する"""
    if mime_type not in ALLOWED_MIME_TYPES:
        logger.warning("受け付けないファイルの種類: %s", mime_type)
        return False
    if not file_bytes:
        logger.warning("ファイルが空だった")
        return False
    if len(file_bytes) > MAX_IMAGE_BYTES:
        logger.warning(
            "ファイルが大きすぎる: %.1fMB（5MBまで）",
            len(file_bytes) / 1024 / 1024,
        )
        return False
    return True


def _make_file_content(file_bytes, mime_type):
    """画像は input_image、PDF は input_file として送る形にする"""
    encoded = base64.b64encode(file_bytes).decode("ascii")
    data_url = f"data:{mime_type};base64,{encoded}"
    if mime_type == PDF_MIME_TYPE:
        return {
            "type": "input_file",
            "filename": "receipt.pdf",
            "file_data": data_url,
        }
    return {"type": "input_image", "image_url": data_url}


def _call_api(settings, image_bytes, mime_type):
    """Responses API に画像またはPDFと指示文を送り、返事（辞書）を返す"""
    body = {
        "model": settings["deployment"],
        "input": [
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": PROMPT},
                    _make_file_content(image_bytes, mime_type),
                ],
            }
        ],
        "text": {
            "format": {
                "type": "json_schema",
                "name": "receipt",
                "strict": True,
                "schema": RESPONSE_SCHEMA,
            }
        },
    }
    url = f"{settings['endpoint']}/openai/responses?api-version={settings['api_version']}"
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "api-key": settings["api_key"]},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.loads(response.read().decode("utf-8"))


def _get_output_text(response):
    """Responses API の返事から、モデルが書いた文章（JSON）を取り出す"""
    for output in response.get("output", []):
        if output.get("type") != "message":
            continue
        for content in output.get("content", []):
            if content.get("type") == "output_text":
                return content["text"]
    raise ValueError("返事に文章が含まれていない")


def _normalize(raw):
    """読み取った値を確かめ、仕様に合わないものは None にする"""
    amount = raw.get("amount")
    if not isinstance(amount, int) or isinstance(amount, bool) or amount < 1:
        amount = None

    date = raw.get("date")
    if not isinstance(date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        date = None

    item = raw.get("item")
    if item not in ITEMS:
        item = None

    return {"amount": amount, "date": date, "item": item}
