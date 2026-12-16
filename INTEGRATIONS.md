# Optional integrations and handoff

Set environment variables in the shell that starts the server. Restart after changes. No .env loader is used. Keep secrets off screenshots and out of source control. Use only an authorized test tenant and synthetic data.

## Gemini

Set GEMINI_API_KEY and GEMINI_MODEL to a model ID available in your account supporting structured JSON output. Choose Upload and explicitly check the Gemini box. The document text goes to the provider. A missing or malformed response stops the upload. Retry in local mode if necessary. Compare the result against the source and reject invented information. No model output invokes tools or performs publication.

## Microsoft Graph and SharePoint

Use an isolated SharePoint test document library. Set GRAPH_DRIVE_ID to the library drive identifier and GRAPH_TOKEN to a short-lived Microsoft Graph access token authorized to write there. Token provisioning and renewal are external. Use only the access your administrator approves. Do not share the token. The app does not sign users into Microsoft.

After approval choose Publish. Verify the destination before confirming. The connector PUTs the original file and approved JSON separately to the root of the specified drive with the prefix siteledger- followed by the file hash. The same hash targets the same names and may replace their existing content. Corrections affect the JSON only. A 2xx response advances the stored checkpoint. Refresh after failure and verify the remote state. Use a new test workspace for a different destination.

## Power Automate

Optional notification after publication. Create a test cloud flow with a permitted HTTP request trigger. Configure it to accept the following sample payload. Use a secured signed HTTPS trigger URL compatible with a server-side POST and set FLOW_URL before publishing. An OAuth-only trigger requires additional authentication code. No flow is installed automatically.

```json
{"eventId":"sample-hash","status":"approved","driveId":"sample-drive","fileName":"siteledger-sample-hash.txt","fields":{"project":"West Pier","reference":"SUB-218","owner":"Noor Lake","kind":"Submittal","due":"2027-02-12","summary":"Review lobby finish samples."}}
```

Deduplicate eventId in a test list. Send only the reference and status to a private test channel, then record success. Inspect run history and the test library. Trigger acceptance does not prove the message was delivered. Without FLOW_URL the workflow ends after metadata upload.

## MCP

Register a local stdio server in a compatible client. Set command to the absolute path of the virtual environment Python executable and args to a one-item array containing the absolute path of tools_server.py. Use the same absolute LEDGER_DB as the web server if overriding the default. Only review_counts and field_gaps are exposed. Ask for the number of pending records and the field names needing attention. Neither tool returns document text or permits approval.

## Container and Azure preparation

For local Docker testing run the following in the project directory.

```sh
docker build -t siteledger .
docker run --rm -p 127.0.0.1:8000:8000 -v ledger-data:/data siteledger
```

For an Azure pilot, first implement authenticated reviewer roles, file isolation, identity-based secrets, storage protection and retention limits. Use a private staging environment, persistent storage and one instance for SQLite. Test permissions, duplicate delivery, audit retention and recovery before inviting reviewers. Do not expose this demo publicly.
