# Gmail版構築手順書

## 1. 前提

- 送信元Googleアカウントで2段階認証を有効化する。
- アプリパスワードを新規発行する。
- 通常のGoogleアカウントパスワードは使用しない。
- Advanced Protectionや組織ポリシーによりアプリパスワードが使えない場合は、OAuth 2.0または組織のSMTP Relayへ設計変更する。

## 2. Secret作成

```powershell
gcloud secrets create gmail-app-password `
  --project=$PROJECT_ID `
  --replication-policy=automatic

gcloud secrets versions add gmail-app-password `
  --project=$PROJECT_ID `
  --data-file=-
```

アプリパスワードは標準入力から与える。ソース、文書、環境変数の平文設定、コマンド引数へ直接記載しない。

## 3. Secretアクセス権

```powershell
gcloud secrets add-iam-policy-binding gmail-app-password `
  --project=$PROJECT_ID `
  --member="serviceAccount:$SERVICE_ACCOUNT" `
  --role=roles/secretmanager.secretAccessor
```

## 4. Cloud Run Jobデプロイ

```powershell
gcloud run jobs deploy $RUN_JOB `
  --source=. `
  --project=$PROJECT_ID `
  --region=$RUN_REGION `
  --service-account=$SERVICE_ACCOUNT `
  --set-env-vars="PROJECT_ID=$PROJECT_ID,AGENT_LOCATION=$AGENT_LOCATION,DATA_AGENT_ID=$DATA_AGENT_ID,EMAIL_TO=$EMAIL_TO,EMAIL_FROM=$EMAIL_FROM,TIMEZONE=Asia/Tokyo" `
  --set-secrets="EMAIL_APP_PASSWORD=gmail-app-password:latest" `
  --max-retries=0 `
  --task-timeout=15m `
  --memory=512Mi
```

## 5. 手動テスト

```powershell
gcloud run jobs execute $RUN_JOB `
  --project=$PROJECT_ID `
  --region=$RUN_REGION `
  --wait
```

確認事項:

- 宛先にメールが1通届いた。
- 件名の日付が対象日と一致した。
- 本文に分析結果がある。
- 送信元、宛先がパラメータどおりである。
- 迷惑メール判定されていないか確認した。
- ログにアプリパスワードがない。

## 6. パスワード更新

新しいアプリパスワードをSecretの新バージョンとして追加する。Jobが `latest` を参照する場合、次回起動時から新値が使用される。動作確認後に古いSecretバージョンを無効化する。

## 7. 注意事項

- Googleアカウントの通常パスワード変更時、アプリパスワードが失効することがある。
- Gmail送信上限、迷惑メール判定、利用規約を考慮する。
- 本番・大量配信ではSMTP Relayまたはトランザクションメールサービスを検討する。

