import json
import logging
import os
import smtplib
import sys
import time
from datetime import datetime, timedelta
from email.message import EmailMessage
from zoneinfo import ZoneInfo

import google.auth
from google.auth.transport.requests import AuthorizedSession
import requests


logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(message)s")
LOG = logging.getLogger(__name__)

PROJECT_ID = os.getenv("PROJECT_ID", "vernal-etching-505605-g7")
LOCATION = os.getenv("AGENT_LOCATION", "global")
DATA_AGENT_ID = os.getenv("DATA_AGENT_ID", "daily-manufacturing-report")
EMAIL_TO = os.getenv("EMAIL_TO", "zxyuu58585@gmail.com")
EMAIL_FROM = os.getenv("EMAIL_FROM", "zxyuu58585@gmail.com")
EMAIL_APP_PASSWORD = os.getenv("EMAIL_APP_PASSWORD", "").strip()
TIMEZONE = ZoneInfo(os.getenv("TIMEZONE", "Asia/Tokyo"))
BASE_URL = "https://geminidataanalytics.googleapis.com/v1"


def target_date() -> str:
    override = os.getenv("REPORT_DATE")
    return override or (datetime.now(TIMEZONE).date() - timedelta(days=1)).isoformat()


def prompt_for(report_date: str) -> str:
    return f"""{report_date} のデータを分析して、日本語の日次レポートを作成してください。
前日および対象日より前の直近7日平均と比較してください。
生産数量、不良率、稼働率、設備停止時間、生産性をライン別・全体で確認し、
10%以上の変化、異常値、注目すべき指標を優先してください。
数値を根拠として、次の見出しで簡潔に出力してください。
📊 日次データ分析レポート / サマリー / 注目ポイント / Gemini分析
原因がデータから特定できない場合は断定せず、推測であることを明記してください。"""


def iter_json_values(response: requests.Response):
    """Decode either NDJSON/SSE or a regular JSON response."""
    for raw in response.iter_lines(decode_unicode=True):
        if not raw:
            continue
        line = raw.removeprefix("data:").strip()
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            LOG.debug("Ignoring non-JSON stream line: %s", line[:200])
            continue
        if isinstance(value, list):
            yield from value
        else:
            yield value


def extract_final_text(value) -> list[str]:
    found = []
    if isinstance(value, dict):
        # Message objects use systemMessage/text with textType=FINAL_RESPONSE.
        msg = value.get("systemMessage") or value.get("system_message")
        if isinstance(msg, dict):
            text = msg.get("text")
            if isinstance(text, dict):
                text_type = text.get("textType") or text.get("text_type")
                if text_type == "FINAL_RESPONSE":
                    found.extend(part for part in text.get("parts", []) if part)
            elif text:
                found.append(text)
        for child in value.values():
            found.extend(extract_final_text(child))
    elif isinstance(value, list):
        for child in value:
            found.extend(extract_final_text(child))
    return found


def analyze(report_date: str) -> str:
    credentials, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    session = AuthorizedSession(credentials)
    url = f"{BASE_URL}/projects/{PROJECT_ID}/locations/{LOCATION}:chat"
    agent = f"projects/{PROJECT_ID}/locations/{LOCATION}/dataAgents/{DATA_AGENT_ID}"
    payload = {
        "parent": f"projects/{PROJECT_ID}/locations/{LOCATION}",
        "messages": [{"userMessage": {"text": prompt_for(report_date)}}],
        "dataAgentContext": {"dataAgent": agent},
    }
    last_error = None
    for attempt in range(1, 4):
        try:
            response = session.post(url, json=payload, timeout=(30, 600))
            response.raise_for_status()
            final_parts = []
            body = response.json()
            values = body if isinstance(body, list) else [body]
            for value in values:
                final_parts.extend(extract_final_text(value))
            if final_parts:
                return "\n".join(dict.fromkeys(final_parts))
            raise RuntimeError("Conversational Analytics API returned no final response")
        except Exception as exc:
            last_error = exc
            LOG.warning("Analysis attempt %d failed: %s", attempt, exc)
            if attempt < 3:
                time.sleep(2 ** attempt)
    raise RuntimeError("Analysis failed after retries") from last_error


def notify(report: str, report_date: str) -> None:
    if not EMAIL_APP_PASSWORD:
        LOG.warning("EMAIL_APP_PASSWORD is not configured; report for %s is logged only", EMAIL_TO)
        LOG.info("REPORT\n%s", report)
        return
    message = EmailMessage()
    message["Subject"] = f"【日次データ分析レポート】{report_date}"
    message["From"] = EMAIL_FROM
    message["To"] = EMAIL_TO
    message.set_content(report)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
        smtp.login(EMAIL_FROM, EMAIL_APP_PASSWORD)
        smtp.send_message(message)
    LOG.info("Email notification sent recipient=%s", EMAIL_TO)


def main() -> int:
    started = datetime.now(TIMEZONE)
    report_date = target_date()
    LOG.info("Daily report started target_date=%s recipient=%s", report_date, EMAIL_TO)
    try:
        report = analyze(report_date)
        notify(report, report_date)
    except Exception:
        LOG.exception("Daily report failed target_date=%s", report_date)
        return 1
    LOG.info("Daily report completed target_date=%s elapsed_seconds=%.2f", report_date, (datetime.now(TIMEZONE) - started).total_seconds())
    return 0


if __name__ == "__main__":
    sys.exit(main())
