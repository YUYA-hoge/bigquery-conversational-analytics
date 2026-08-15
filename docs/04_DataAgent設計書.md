# Data Agent設計書

## 1. リソース

| 項目 | PoC値 |
|---|---|
| Agent ID | `daily-manufacturing-report` |
| API | `geminidataanalytics.googleapis.com/v1` |
| 種別 | Data Analytics Agent |
| 会話方式 | Data Agent参照付きstateless chat |
| データソース | BigQueryテーブル |

## 2. Structured Context

### テーブル

`PROJECT_ID.daily_analytics.production_daily`

説明: 製造ライン別の日次KPI。生産、品質、設備稼働を日次比較するためのテーブル。

### 列

| 列 | 型 | 業務定義 | 同義語・単位 |
|---|---|---|---|
| `report_date` | DATE | レポート対象日 | 日本時間の日付 |
| `line_id` | STRING | 生産ライン | ライン、製造ライン |
| `production_quantity` | INT64 | 生産数量 | 生産数、製造数量、出来高、個 |
| `defect_rate_pct` | FLOAT64 | 不良率 | % |
| `uptime_rate_pct` | FLOAT64 | 稼働率 | % |
| `downtime_minutes` | INT64 | 設備停止時間 | 分 |
| `productivity_units_per_hour` | FLOAT64 | 生産性 | 個/時 |

## 3. System Instruction

```text
あなたは製造KPIの日次分析担当です。BigQueryデータだけを根拠に日本語で回答してください。
データにない原因を断定せず、推測は推測と明記してください。大きな変化を優先し、軽微な変化を大量に列挙しません。
前日および対象日より前の7日平均と比較し、10%以上の変化を注目対象とします。割合の差はパーセントポイントも示してください。
必ず対象日で絞り、比較に必要な最大8日間だけを読み取ってください。数値の根拠を明示してください。
```

## 4. 日次要求テンプレート

```text
{REPORT_DATE} のデータを分析して、日本語の日次レポートを作成してください。
前日および対象日より前の直近7日平均と比較してください。
生産数量、不良率、稼働率、設備停止時間、生産性をライン別・全体で確認し、
10%以上の変化、異常値、注目すべき指標を優先してください。
数値を根拠として、次の見出しで簡潔に出力してください。
📊 日次データ分析レポート / サマリー / 注目ポイント / Gemini分析
原因がデータから特定できない場合は断定せず、推測であることを明記してください。
```

## 5. API作成仕様

- Endpoint: `POST /v1/projects/{project}/locations/{location}/dataAgents:createSync`
- `data_agent_id` とリソース名の末尾を一致させる。
- `publishedContext.datasourceReferences.bq.tableReferences` に対象を限定する。
- `publishedContext.options.datasource.bigQueryMaxBilledBytes` を設定する。
- 作成者にはData Agent Creator、実行サービスアカウントにはData Agent Userを付与する。

## 6. 応答抽出

API応答はMessageオブジェクトの配列である。次の条件だけを通知本文へ連結する。

```text
systemMessage.text.textType == FINAL_RESPONSE
systemMessage.text.parts[]
```

`THOUGHT`、スキーマ解決、生成SQL、データメッセージは通知本文へ含めない。

## 7. 品質改善手順

1. BigQuery列説明を充実させる。
2. Structured Contextへ同義語、サンプル値、タグを追加する。
3. 検証済み質問とSQLをExample Queryとして追加する。
4. 最後にSystem Instructionを調整する。
5. 代表日、欠損日、異常日で回帰テストする。

