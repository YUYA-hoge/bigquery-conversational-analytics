import json
import subprocess
import requests

PROJECT = "vernal-etching-505605-g7"
LOCATION = "global"
AGENT_ID = "daily-manufacturing-report"

token = subprocess.check_output(["gcloud.cmd", "auth", "print-access-token"], text=True).strip()
headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
url = f"https://geminidataanalytics.googleapis.com/v1/projects/{PROJECT}/locations/{LOCATION}/dataAgents:createSync"
system_instruction = """あなたは製造KPIの日次分析担当です。BigQueryデータだけを根拠に日本語で回答してください。
データにない原因を断定せず、推測は推測と明記してください。大きな変化を優先し、軽微な変化を大量に列挙しません。
前日および対象日より前の7日平均と比較し、10%以上の変化を注目対象とします。割合の差はパーセントポイントも示してください。
必ず対象日で絞り、比較に必要な最大8日間だけを読み取ってください。数値の根拠を明示してください。"""
table = {
    "projectId": PROJECT, "datasetId": "daily_analytics", "tableId": "production_daily",
    "schema": {"description": "製造ライン別の日次KPI。生産、品質、設備稼働を日次比較するためのテーブル。"}
}
payload = {
    "name": f"projects/{PROJECT}/locations/{LOCATION}/dataAgents/{AGENT_ID}",
    "description": "製造KPIを前日・直近7日平均と比較して日本語の日次レポートを生成するPoCエージェント",
    "dataAnalyticsAgent": {"publishedContext": {
        "datasourceReferences": {"bq": {"tableReferences": [table]}},
        "systemInstruction": system_instruction,
        "options": {"datasource": {"bigQueryMaxBilledBytes": "104857600"}}
    }}
}
response = requests.post(url, params={"data_agent_id": AGENT_ID}, headers=headers, json=payload, timeout=180)
print(response.status_code)
print(json.dumps(response.json(), ensure_ascii=False, indent=2))
if response.status_code not in (200, 409):
    response.raise_for_status()
