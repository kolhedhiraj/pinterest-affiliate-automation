# n8n workflow blueprint

This is a build blueprint rather than a pre-connected workflow export: Google OAuth credentials, Pinterest token, sheet ID, board IDs and public image hosting are account-specific and must be configured by you.

## Workflow 1 — Daily Draft Builder

1. **Schedule Trigger** — daily, 08:00, timezone `Asia/Kolkata`.
2. **Google Sheets: Get Row(s)** — spreadsheet `Pinterest Affiliate Queue`, sheet `Pins`.
3. **IF** — include rows where `publish_status` is empty or `DRAFT`, and `approval` is empty or `PENDING`.
4. **Limit** — max 5 rows per run.
5. **Generate copy with Gemini** — use an HTTP Request node to Google Gemini API or call `scripts/generate_content.py` from a trusted local Execute Command node. Read `GEMINI_API_KEY` from a secure credential/environment variable, never from the Sheet.
6. **Edit Fields** — set `pin_title`, `pin_description`, `keywords`, `approval=PENDING`, `publish_status=DRAFT`.
   - Keep descriptions factual; do not invent discounts, prices, performance claims, ratings, or availability.
   - Append a suitable affiliate disclosure.
7. **Google Sheets: Update Row** — write draft fields and status.
8. **Review** — you open the Sheet and approve/reject each row. Change approved rows to `publish_status=READY` only after reviewing them.

For image generation, call a local script with n8n's Execute Command node only if that node is enabled in your n8n installation and you trust the workflow. Otherwise generate images manually or run the Python script separately.

## Workflow 2 — Approved Pin Publisher

1. **Schedule Trigger** — every 15 minutes.
2. **Google Sheets: Get Row(s)** — read `Pins`.
3. **IF** — exact match: `approval=APPROVED` AND `publish_status=READY`.
4. **IF validation** — `affiliate_url` and `image_url` start with `https://`; `board_id` exists; title and description are non-empty.
5. **HTTP Request**:
   - POST `https://api.pinterest.com/v5/pins`
   - Header `Authorization: Bearer <Pinterest credential>`
   - Header `Content-Type: application/json`
   - JSON body:
```json
{
  "board_id": "={{$json.board_id}}",
  "title": "={{$json.pin_title}}",
  "description": "={{$json.pin_description}}",
  "link": "={{$json.affiliate_url}}",
  "media_source": {
    "source_type": "image_url",
    "url": "={{$json.image_url}}",
    "is_standard": true
  }
}
```
6. **Success branch** — update row to `publish_status=PUBLISHED`, store returned `id` and `url`, set `published_at`.
7. **Error branch** — update row to `publish_status=FAILED`, store error details. Review before retrying to avoid duplicates.

Use n8n Credentials for the Pinterest bearer token; do not hard-code it into workflow JSON or Google Sheets.
