#!/usr/bin/env python3
"""Publish exactly one individually approved Pin using Pinterest API v5."""
import argparse, json, os, sys
from pathlib import Path
import requests
from dotenv import load_dotenv

load_dotenv()

def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    raise SystemExit(2)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/approved_pin.example.json")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    token = os.getenv("PINTEREST_ACCESS_TOKEN")
    default_board = os.getenv("PINTEREST_BOARD_ID")
    if not token and not args.dry_run:
        fail("PINTEREST_ACCESS_TOKEN is missing from .env")

    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    if data.get("approval") != "APPROVED":
        fail("This row is not individually approved.")
    if data.get("publish_status") != "READY":
        fail("publish_status must be READY.")
    link = data.get("affiliate_url", "")
    image_url = data.get("image_url", "")
    board_id = data.get("board_id") or default_board
    if not link.startswith("https://"):
        fail("affiliate_url must be an HTTPS URL.")
    if not image_url.startswith("https://"):
        fail("image_url must be a public HTTPS URL.")
    if not board_id:
        fail("board_id is missing.")
    if not data.get("pin_title") or not data.get("pin_description"):
        fail("pin_title and pin_description are required.")

    payload = {
        "board_id": board_id,
        "title": data["pin_title"],
        "description": data["pin_description"],
        "link": link,
        "media_source": {
            "source_type": "image_url",
            "url": image_url,
            "is_standard": True
        }
    }

    if args.dry_run:
        print(json.dumps(payload, indent=2))
        print("DRY RUN: no Pin was published.")
        return

    response = requests.post(
        "https://api.pinterest.com/v5/pins",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        },
        json=payload,
        timeout=45
    )
    if not response.ok:
        fail(f"Pinterest API returned {response.status_code}: {response.text}")

    result = response.json()
    print(json.dumps({
        "id": result.get("id"),
        "url": result.get("url"),
        "status": "PUBLISHED"
    }, indent=2))

if __name__ == "__main__":
    main()
