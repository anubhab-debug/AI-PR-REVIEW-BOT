import os
import hmac
import hashlib

from dotenv import load_dotenv
from fastapi import FastAPI, Request, Header, HTTPException

load_dotenv()

app = FastAPI(title="AI PR Review Bot")
WEBHOOK_SECRET = os.getenv("GITHUB_WEBHOOK_SECRET")


@app.get("/")
def home():
    return {
        "message": "AI PR Review Bot backend is running!"
    }


@app.post("/webhook")
async def github_webhook(
    request: Request,
    x_github_event: str = Header(None),
    x_hub_signature_256: str = Header(None)
):
    if not WEBHOOK_SECRET:
        raise HTTPException(
            status_code=500,
            detail="Webhook secret not configured"
        )

    if not x_hub_signature_256:
        raise HTTPException(
            status_code=401,
            detail="Missing GitHub signature"
        )

    body = await request.body()

    expected_signature = "sha256=" + hmac.new(
        WEBHOOK_SECRET.encode(),
        body,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(
        expected_signature,
        x_hub_signature_256
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid signature"
        )

    payload = await request.json()

    print("\nGitHub event received:", x_github_event)

    if x_github_event == "pull_request":

        action = payload.get("action")

        print("Action:", action)

        if action in ["opened", "synchronize", "reopened"]:

            pr = payload.get("pull_request", {})

            print("PR Number:", pr.get("number"))
            print("PR Title:", pr.get("title"))
            print("PR Author:", pr.get("user", {}).get("login"))

            return {
                "message": "Pull Request event received",
                "action": action,
                "pr_number": pr.get("number")
            }

    return {
        "message": "Event received",
        "event": x_github_event
    }