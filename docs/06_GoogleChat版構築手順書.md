# Google Chat版構築手順書

## 1. 前提

- 通知対象のGoogle Chatスペースを用意する。
- スペースの「アプリと統合」からIncoming Webhookを作成する。
- Webhook URLはメールアドレスから作成できない。
- URLをチャット、文書、Gitへ貼らない。

## 2. Secret作成

```powershell
gcloud secrets create google-chat-webhook `
  --project=$PROJECT_ID `
  --replication-policy=automatic

gcloud secrets versions add google-chat-webhook `
  --project=$PROJECT_ID `
  --data-file=-
```

2番目のコマンド実行後、Webhook URLを標準入力から与える。コマンド引数へ値を直接書かない。

## 3. Secretアクセス権

```powershell
gcloud secrets add-iam-policy-binding google-chat-webhook `
  --project=$PROJECT_ID `
  --member="serviceAccount:$SERVICE_ACCOUNT" `
  --role=roles/secretmanager.secretAccessor
```

## 4. アプリ差し替え

`05_アプリケーション詳細設計書.md` のChat通知リファレンスを使用し、GmailのSMTP処理をWebhook POSTへ差し替える。共通の分析処理は変更しない。

## 5. Cloud Run Jobデプロイ

```powershell
gcloud run jobs deploy $RUN_JOB `
  --source=. `
  --project=$PROJECT_ID `
  --region=$RUN_REGION `
  --service-account=$SERVICE_ACCOUNT `
  --set-env-vars="PROJECT_ID=$PROJECT_ID,AGENT_LOCATION=$AGENT_LOCATION,DATA_AGENT_ID=$DATA_AGENT_ID,TIMEZONE=Asia/Tokyo" `
  --set-secrets="CHAT_WEBHOOK_URL=google-chat-webhook:latest" `
  --max-retries=0 `
  --task-timeout=15m `
  --memory=512Mi
```

## 6. 手動テスト

```powershell
gcloud run jobs execute $RUN_JOB `
  --project=$PROJECT_ID `
  --region=$RUN_REGION `
  --wait
```

確認事項:

- Chatスペースに1件だけ投稿された。
- 対象日、サマリー、注目ポイント、分析コメントがある。
- ログにWebhook URLがない。
- ジョブが成功終了した。

## 7. 制約

- Webhookは作成したスペースだけへ投稿できる。
- 個人のメールアドレスをWebhookの送信先には指定できない。
- 長文は分割するか、上限内に要約する。本PoCリファレンスは4,000文字で切る。
- Webhook漏えい時はChat側で削除・再発行し、Secretの新バージョンへ更新する。

