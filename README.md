# BigQuery 会話型分析 日次レポート PoC

`vernal-etching-505605-g7` に、BigQuery → Conversational Analytics Data Agent → Cloud Run Job → Gmail の日次処理を構築するPoCです。

## PoCの仮決定

- データ: `daily_analytics.production_daily`（30日分の製造サンプル）
- KPI: 生産数量、不良率、稼働率、設備停止時間、生産性
- 異常閾値: 前日または直近7日平均から10%以上
- 実行: 毎日 09:00、`Asia/Tokyo`
- BigQuery上限: 1分析あたり100 MiB
- メール送信元・送信先: `zxyuu58585@gmail.com`

## Gmail通知

GmailのアプリパスワードはSecret Managerの `gmail-app-password` で管理し、Cloud Run Jobへ `EMAIL_APP_PASSWORD` として注入します。通常のGoogleアカウントパスワードは使用しません。

## 再構築ドキュメント

別プロジェクトへの再構築に必要な要件、設計、Chat版・Gmail版の構築手順、IAM、テスト、運用、AIエージェント向け指示は `docs/00_ドキュメント一覧.md` を起点に参照してください。
