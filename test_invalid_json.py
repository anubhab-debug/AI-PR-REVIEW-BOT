import os
import hmac
import hashlib
import urllib.request
import urllib.error
import json

from dotenv import load_dotenv

load_dotenv()

secret = os.getenv("GITHUB_WEBHOOK_SECRET")

if not secret:
    raise RuntimeError("Webhook secret is missing from .env")

# Valid JSON, but missing repository and pull_request
body = json.dumps({
    "action": "opened"
}).encode()

signature = "sha256=" + hmac.new(
    secret.encode(),
    body,
    hashlib.sha256
).hexdigest()

request = urllib.request.Request(
    "http://127.0.0.1:8000/webhook",
    data=body,
    headers={
        "X-Hub-Signature-256": signature,
        "X-GitHub-Event": "pull_request",
        "Content-Type": "application/json"
    },
    method="POST"
)

try:
    urllib.request.urlopen(request)

except urllib.error.HTTPError as error:
    print("HTTP Status:", error.code)
    print("Response:", error.read().decode())