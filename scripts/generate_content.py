#!/usr/bin/env python3
"""Generate Pinterest Pin copy with Google Gemini or OpenAI.

The script writes a JSON draft only; it never approves or publishes a Pin.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


def load_env(path=Path('.env')):
    if not path.exists():
        return
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def extract_json(text):
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*|\s*```$', '', text, flags=re.I)
    start, end = text.find('{'), text.rfind('}')
    if start < 0 or end < start:
        raise ValueError('Model response did not contain a JSON object.')
    return json.loads(text[start:end + 1])


def request_gemini(prompt, api_key, model):
    url = (f'https://generativelanguage.googleapis.com/v1beta/models/'
           f'{urllib.parse.quote(model, safe="")}:generateContent?key={urllib.parse.quote(api_key)}')
    body = {
        'contents': [{'parts': [{'text': prompt}]}],
        'generationConfig': {'temperature': 0.4, 'responseMimeType': 'application/json'}
    }
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'}, method='POST')
    with urllib.request.urlopen(req, timeout=60) as response:
        payload = json.loads(response.read().decode())
    return payload['candidates'][0]['content']['parts'][0]['text']


def request_openai(prompt, api_key, model):
    body = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'temperature': 0.4, 'response_format': {'type': 'json_object'}}
    req = urllib.request.Request('https://api.openai.com/v1/chat/completions', data=json.dumps(body).encode(), headers={
        'Content-Type': 'application/json', 'Authorization': f'Bearer {api_key}'}, method='POST')
    with urllib.request.urlopen(req, timeout=60) as response:
        payload = json.loads(response.read().decode())
    return payload['choices'][0]['message']['content']


def main():
    load_env()
    ap = argparse.ArgumentParser(description='Generate a Pinterest title, description and keywords.')
    ap.add_argument('--product-name', required=True)
    ap.add_argument('--category', default='')
    ap.add_argument('--benefit', default='')
    ap.add_argument('--output', default='data/generated_pin_content.json')
    args = ap.parse_args()

    provider = os.getenv('AI_PROVIDER', 'gemini').strip().lower()
    disclosure = os.getenv('AFFILIATE_DISCLOSURE', 'As an Amazon Associate I earn from qualifying purchases.')
    prompt = f'''Create Pinterest affiliate Pin copy for this product. Use only the supplied facts; do not invent prices, discounts, ratings, availability, specifications or performance claims.\nProduct: {args.product_name}\nCategory: {args.category}\nKnown benefit/context: {args.benefit}\nAffiliate disclosure to include verbatim in description: {disclosure}\nReturn only a JSON object with keys pin_title (max 100 characters), pin_description (2-4 natural sentences including the disclosure), and keywords (array of 5-10 short search phrases).'''

    if provider == 'gemini':
        key, model = os.getenv('GEMINI_API_KEY'), os.getenv('GEMINI_MODEL', 'gemini-3.8-flash')
        if not key:
            sys.exit('Missing GEMINI_API_KEY in .env')
        raw = request_gemini(prompt, key, model)
    elif provider == 'openai':
        key, model = os.getenv('OPENAI_API_KEY'), os.getenv('OPENAI_MODEL', 'gpt-4.1-mini')
        if not key:
            sys.exit('Missing OPENAI_API_KEY in .env')
        raw = request_openai(prompt, key, model)
    else:
        sys.exit('AI_PROVIDER must be gemini or openai')

    result = extract_json(raw)
    for field in ('pin_title', 'pin_description', 'keywords'):
        if field not in result:
            sys.exit(f'Model response is missing required field: {field}')
    result.update({'product_name': args.product_name, 'approval': 'PENDING', 'publish_status': 'DRAFT', 'ai_provider': provider})
    out = Path(args.output).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Draft created (not approved or published): {out.resolve()}')


if __name__ == '__main__':
    try:
        main()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors='replace')
        sys.exit(f'AI provider returned HTTP {exc.code}: {detail}')
    except (urllib.error.URLError, TimeoutError, KeyError, ValueError, json.JSONDecodeError) as exc:
        sys.exit(f'AI generation failed: {exc}')
