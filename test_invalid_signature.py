import urllib.request
import urllib.error

request = urllib.request.Request(
    "http://127.0.0.1:8000/webhook",
    data=b"{}",
    headers={
        "X-Hub-Signature-256": "sha256=invalid",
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