# Pinterest Affiliate Automation (Mac Apple Silicon)

A local-first starter project for preparing **5 Pinterest Pins per day**, reviewing each one individually, and publishing approved Pins through the official Pinterest API.

## Important limits and assumptions

- This project does **not** scrape Amazon or download Amazon product images.
- Add only products, affiliate Special Links, and images you are allowed to use under the current Amazon Associates rules.
- Pinterest API publishing requires an approved Pinterest developer app, an access token with the needed scopes, and an account/API access tier that permits public publishing. Trial access may be limited to private/test Pins.
- Pinterest's API is not a guaranteed free publishing entitlement. This project has no paid software subscription, but API access and image hosting may have separate conditions/costs.
- Amazon affiliate commissions are not guaranteed. Add clear disclosures on your Pinterest profile and in Pin descriptions (for example `#ad` / `#CommissionsEarned`) and follow the current Amazon Associates Operating Agreement and policies.
- The local Mac must be awake, connected to the internet, and have the workflow process running at the scheduled time.

## Architecture

Google Sheets (product queue + review) → n8n (daily schedule) → Python (vertical creative) → approval in Sheets → Pinterest API publish → write back status and Pin URL.

This starter uses:
- Google Gemini API by default for AI-generated Pin copy (OpenAI is an optional alternative)
- n8n Community Edition, self-hosted locally
- Google Sheets as the editable queue and approval surface
- Python + Pillow to create 1000×1500 PNG Pin creatives
- Pinterest API v5 `POST /pins` for publishing
- Public HTTPS image URLs supplied by you (the Pinterest API must be able to fetch the image URL)

## 1. Install on macOS Sequoia / Tahoe (Apple Silicon)

Install Homebrew if needed:
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Install runtime tools:
```bash
brew update
brew install node python
npm install -g n8n
```

Create project and Python environment:
```bash
mkdir -p ~/PinterestAffiliate/{scripts,data,pin_images}
cd ~/PinterestAffiliate
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install pillow requests python-dotenv
```

Copy this project's files into `~/PinterestAffiliate`. Then:
```bash
cp .env.example .env
```

Edit `.env` with your Pinterest token and board ID. Do not commit or share `.env`.

Start n8n:
```bash
n8n
```
Open http://localhost:5678 and create your local owner account.

## 2. Google Sheet setup

Create a Google Sheet named `Pinterest Affiliate Queue`. Create a tab named `Pins` and paste these exact headers in row 1:

```text
product_name	affiliate_url	image_path	image_url	category	benefit	pin_title	pin_description	keywords	board_id	approval	publish_status	pinterest_pin_id	pinterest_pin_url	error	created_at	published_at
```

Column guidance:
- `affiliate_url`: your own Amazon Associates Special Link for the exact product.
- `image_path`: local source image path, optional if you create your own creative manually.
- `image_url`: public HTTPS URL for the final creative PNG. Pinterest needs a fetchable image URL.
- `board_id`: Pinterest board ID.
- `approval`: set to `PENDING`, `APPROVED`, or `REJECTED`.
- `publish_status`: use `DRAFT`, `READY`, `PUBLISHED`, or `FAILED`.
- Never populate image fields by scraping Amazon. Use original/authorized creative assets.
- Keep affiliate disclosure in `pin_description` and in your profile as required.

Add 10–20 products to begin. The workflow should prepare no more than 5 new drafts per daily run.

## 3. Pinterest developer setup

1. Create a Pinterest Business account (if you do not already have one).
2. Register an app at https://developers.pinterest.com/
3. Configure OAuth and request the minimum scopes required for your use case, commonly `boards:read`, `pins:read`, and `pins:write`. Add `boards:write` only if your app creates boards.
4. Complete the app review/access process required for public publishing. Confirm the current API access tier and publishing permissions in your developer dashboard.
5. Obtain an access token securely and find the board ID from the API or developer tools.
6. Add `PINTEREST_ACCESS_TOKEN` and `PINTEREST_BOARD_ID` to `.env`.

Do not paste your token into Google Sheets, source files, or messages. For a production deployment, store credentials in n8n Credentials or a secret manager.

## 4. Image hosting requirement

The Pinterest Create Pin API needs a supported media source. This starter uses `image_url`, which must be a public HTTPS URL accessible by Pinterest. A `localhost` URL or Mac file path will not work.

You must choose a permitted public image host and upload your own creative there, or adapt the publisher to Pinterest's supported media-upload flow. Do not assume Google Drive share links are direct image URLs. The script intentionally refuses to publish when `image_url` is blank.

## 5. Create a Pin creative

Example:
```bash
source .venv/bin/activate
python scripts/create_pin.py \
  --title "A Handy Tripod for Travel Vlogging" \
  --benefit "A practical accessory for recording hands-free videos" \
  --category "Vlogging accessories" \
  --output pin_images/tripod.png
```

The script creates a generic design using text only. Add your own product photo to the design only if you have permission to use it.

## 5A. Generate Pin copy with Google Gemini (or OpenAI)

Gemini is the default AI provider in this project. This is configured in the project `.env` file; it does not add Gemini to n8n's own built-in Assistant provider dropdown.

1. Create a Gemini API key in Google AI Studio: https://aistudio.google.com/apikey
2. Copy `.env.example` to `.env` and set `GEMINI_API_KEY` to your key. Keep the key private and never commit `.env`.
3. Leave `AI_PROVIDER=gemini` and set `GEMINI_MODEL` to a model available to your Google AI Studio account (default: `gemini-3.8-flash`).
4. Generate a draft: 

```bash
source .venv/bin/activate
python scripts/generate_content.py \
  --product-name "Portable Mobile Tripod" \
  --category "Vlogging accessories" \
  --benefit "A compact option for hands-free travel videos" \
  --output data/tripod_pin_draft.json
```

The script creates a JSON draft with `approval=PENDING` and `publish_status=DRAFT`. It never approves or publishes a Pin. Review the claims and disclosure, then transfer the copy to your Google Sheet for individual approval.

To use OpenAI instead, set `AI_PROVIDER=openai`, add `OPENAI_API_KEY`, and choose `OPENAI_MODEL`. API usage is billed separately by the provider.

## 6. Connect n8n to Google Sheets

In n8n:
1. Add Google Sheets OAuth2 credentials and connect your Google account.
2. Add a Schedule Trigger for once daily (choose your preferred local time, e.g. 08:00 Asia/Kolkata).
3. Add Google Sheets `Get Row(s)` to read the `Pins` tab.
4. Filter rows where `publish_status` is blank or `DRAFT` and `approval` is blank or `PENDING`.
5. Limit to five rows. Generate or fill `pin_title`, `pin_description`, `keywords`, and `image_url`; use `scripts/generate_content.py` (Gemini by default) for copy generation, and do not invent product claims or prices.
6. Write the generated draft values back to the same rows, with `approval=PENDING` and `publish_status=READY`.
7. For publishing, use a separate Schedule Trigger (e.g. every 15 minutes) to read rows with `approval=APPROVED` and `publish_status=READY`.
8. Use an HTTP Request node to call the Pinterest API. Use the request details below.
9. On success, update `publish_status=PUBLISHED`, `pinterest_pin_id`, `pinterest_pin_url`, and `published_at`. On failure, set `publish_status=FAILED` and save the response in `error`.

### Pinterest HTTP Request node

- Method: `POST`
- URL: `https://api.pinterest.com/v5/pins`
- Authentication: Header Auth / Bearer token (store token in n8n Credentials)
- Header: `Content-Type: application/json`
- Body (JSON):
```json
{
  "board_id": "={{$json.board_id || $env.PINTEREST_BOARD_ID}}",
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
Check the current Pinterest API schema in its official docs before production use. If the API schema changes, update the body accordingly.

## 7. Individual approval rule

Do not connect the generation workflow directly to publishing. The publisher must read only rows where:
- `approval` exactly equals `APPROVED`
- `publish_status` exactly equals `READY`
- `affiliate_url` starts with `https://`
- `image_url` starts with `https://`
- `board_id` is present

Rejected or pending rows must never reach the publisher.

## 8. Manual test publisher

After you have verified your API access and a test board, run:
```bash
source .venv/bin/activate
python scripts/publish_pin.py --dry-run
```
This validates configuration and prints the request without publishing.

To publish one approved row from a JSON file:
```bash
python scripts/publish_pin.py --input data/approved_pin.example.json
```
The script will publish only if `approval=APPROVED` and `publish_status=READY`.

## 9. Five-Pin daily operating plan

- 08:00: prepare up to five draft rows.
- Review each Pin in Google Sheets and set each row to `APPROVED` or `REJECTED`.
- Every 15 minutes, publisher workflow checks approved rows.
- Each successful Pin is marked `PUBLISHED`, preventing duplicate publication.
- Review Amazon Associates reports for qualifying orders/commissions. Pinterest outbound clicks alone are not commission earnings.

## 10. Keep your Mac available

For local scheduling, leave the Mac awake and n8n running. To prevent sleep while running n8n:
```bash
caffeinate -dimsu
```
Run this in a separate Terminal window. Stop it with Ctrl+C when finished.

## Troubleshooting

- `401`: refresh/re-authorize token; verify token has not expired.
- `403`: app access tier, account permissions, or scopes may not allow publishing.
- `400`: inspect Pinterest response; check board ID, media source, link, title and description.
- Image fetch error: ensure the image URL is public HTTPS and does not require cookies/login.
- No drafts: check Google Sheets tab name, column headers and filter values.
- Duplicate Pins: ensure successful rows are updated to `PUBLISHED`; never retry blindly after an ambiguous timeout.

## Official policy and documentation

- Pinterest Developers: https://developers.pinterest.com/
- Pinterest API docs: https://developers.pinterest.com/docs/
- Amazon Associates India: https://affiliate-program.amazon.in/
- Amazon Associates Operating Agreement: https://affiliate-program.amazon.in/help/operating/agreement
- n8n docs: https://docs.n8n.io/
