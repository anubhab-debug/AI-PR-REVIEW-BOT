
import os
import hmac
import hashlib
import json
import logging

from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from dotenv import load_dotenv
from github import Github
from ai_reviewer import ai_review_code
from github_publisher import publish_review_comments


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


# Load environment variables
load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GITHUB_WEBHOOK_SECRET = os.getenv("GITHUB_WEBHOOK_SECRET")


# Create FastAPI application
app = FastAPI(
    title="AI PR Review Bot",
    description="An AI-powered GitHub Pull Request Reviewer",
    version="1.0.0"
)


# 1. Home endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to AI PR Review Bot!",
        "status": "Running"
    }


# 2. Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "project": "AI PR Review Bot"
    }


# 3. Test POST endpoint
@app.post("/review")
def review_code(data: dict):
    return {
        "message": "Code received successfully",
        "received_data": data
    }


# 4. Background task: Process GitHub Pull Request
def process_pull_request(repo_name: str, pr_number: int):

    try:
        logger.info(
            "Background review started for %s PR #%s",
            repo_name,
            pr_number
        )

        # Connect to GitHub
        github = Github(GITHUB_TOKEN)
        repo = github.get_repo(repo_name)
        pull = repo.get_pull(pr_number)

        # Fetch changed files
        changed_files = []

        for file in pull.get_files():
            changed_files.append({
                "filename": file.filename,
                "status": file.status,
                "additions": file.additions,
                "deletions": file.deletions,
                "patch": file.patch
            })

        # Run AI review once
        logger.info("Starting hybrid AI code review...")

        review_result = ai_review_code(changed_files)

        logger.info(
            "Hybrid review completed. Findings: %s",
            len(review_result)
        )

        # Publish GitHub review comments
        publish_result = publish_review_comments(
            pull,
            review_result
        )

        logger.info(
            "Background review finished. Result: %s",
            publish_result
        )

    except Exception:
        logger.exception(
            "Background processing failed for PR #%s",
            pr_number
        )


# 5. GitHub Webhook endpoint
@app.post("/webhook")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks
):

    # Read GitHub request
    body = await request.body()

    signature = request.headers.get("X-Hub-Signature-256")
    event = request.headers.get("X-GitHub-Event")

    logger.info("Received GitHub webhook event: %s", event)

    # Check webhook secret
    if not GITHUB_WEBHOOK_SECRET:
        logger.error("GitHub webhook secret not configured")
        raise HTTPException(
            status_code=500,
            detail="GitHub webhook secret not configured"
        )

    # Verify GitHub signature
    expected_signature = "sha256=" + hmac.new(
        GITHUB_WEBHOOK_SECRET.encode(),
        body,
        hashlib.sha256
    ).hexdigest()

    if not signature or not hmac.compare_digest(
        signature, expected_signature
    ):
        logger.warning("Webhook rejected: Invalid signature")
        raise HTTPException(
            status_code=403,
            detail="Invalid GitHub signature"
        )

    # Accept only Pull Request events
    if event != "pull_request":
        return {"message": "Event ignored"}

    # Parse JSON safely
    try:
        payload = json.loads(body)

    except json.JSONDecodeError:
        logger.warning("Webhook rejected: Invalid JSON payload")
        raise HTTPException(
            status_code=400,
            detail="Invalid JSON payload"
        )

    action = payload.get("action")
    if not isinstance(action, str):
        logger.warning("Webhook rejected: Invalid action")
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook action"
        )

    # Process relevant PR actions
    if action not in ["opened", "synchronize", "reopened"]:
        return {"message": "Pull Request action ignored"}

    # Get repository and PR information
    try:
        repo_name = payload["repository"]["full_name"]
        pr_number = payload["pull_request"]["number"]

    except (KeyError, TypeError):
        logger.warning("Webhook rejected: Missing PR information")
        raise HTTPException(
            status_code=400,
            detail="Missing repository or pull request information"
        )

    # Check GitHub token
    if not GITHUB_TOKEN:
        logger.error("GitHub token not configured")
        raise HTTPException(
            status_code=500,
            detail="GitHub token not configured"
        )

    # Schedule PR review in background
    background_tasks.add_task(
        process_pull_request,
        repo_name,
        pr_number
    )

    logger.info(
        "Webhook accepted. Background review scheduled for %s PR #%s",
        repo_name,
        pr_number
    )

    return {
        "message": "Pull Request received successfully",
        "repository": repo_name,
        "action": action,
        "pull_request_number": pr_number,
        "review_status": "scheduled"
    }
