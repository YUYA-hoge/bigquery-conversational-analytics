# IAM・セキュリティ設計書

## 1. 原則

- Cloud Run Job専用サービスアカウントを作成する。
- ユーザー資格情報やサービスアカウント鍵ファイルをコンテナへ入れない。
- Application Default Credentialsを使用する。
- 通知資格情報はSecret Managerで管理する。
- 分析対象を専用データセットまたはViewに限定する。

## 2. 実行サービスアカウント権限

| ロール | 目的 | 推奨スコープ |
|---|---|---|
| `roles/geminidataanalytics.dataAgentUser` | Data Agentで会話する | Project |
| `roles/bigquery.jobUser` | BigQuery Query Jobを作成する | Project |
| `roles/bigquery.dataViewer` | 分析テーブルを読む | 対象Dataset |
| `roles/logging.logWriter` | アプリログを書く | Project |
| `roles/secretmanager.secretAccessor` | 通知Secretを読む | 対象Secretのみ |
| `roles/run.invoker` | SchedulerからJobを起動する | 対象Job |

PoC現行環境では `bigquery.dataViewer` がProjectスコープで付与されている。本番移植時は対象Datasetスコープへ狭めること。

## 3. 構築者権限

構築者には一時的に以下が必要となる。

- Service Usage Admin相当
- Cloud Run Admin相当
- Cloud Scheduler Admin相当
- Secret Manager Admin相当
- Service Account Admin/User相当
- BigQuery AdminまたはDataset作成・更新権限
- Gemini Data Analytics Data Agent Creator

組織標準に合わせ、構築後に不要な強い権限を外す。

## 4. Secret一覧

| 通知版 | Secret ID | 内容 |
|---|---|---|
| Chat | `google-chat-webhook` | Incoming Webhook URL |
| Gmail | `gmail-app-password` | Gmailアプリパスワード |

Secret値は次の場所へ出してはならない。

- Git、README、Markdown
- Cloud Runの平文環境変数
- Cloud Logging
- チケット、チャット、メール本文
- シェル履歴

## 5. ネットワーク

Cloud Run JobからGoogle API、Chat Webhook、Gmail SMTPへの外向き通信を使用する。VPC Service Controlsや送信制限がある環境では、対象APIとSMTP到達性を事前検証する。

## 6. コスト防御

- BigQuery日付パーティションを使用する。
- Data Agentの参照テーブルを限定する。
- `bigQueryMaxBilledBytes` を設定する。
- プロンプトで最大8日間に限定する。
- Billing BudgetとBigQuery監視アラートを別途設定する。

## 7. ログのデータ分類

記録可: 対象日、処理時間、成功/失敗、通知先識別子、例外種別。

原則記録しない: 全業務明細、アクセストークン、Secret値、Webhook URL、パスワード、個人情報を含むSQL結果。

