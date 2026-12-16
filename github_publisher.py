
import logging

logger = logging.getLogger(__name__)

BOT_MARKER = "<!-- ai-pr-review-bot -->"


def publish_review_comments(pull, review_result):
    """
    Publishes review findings as comments on a GitHub PR.
    Prevents duplicate reviews for the same commit.
    """

    if isinstance(review_result, list):
        findings = review_result
    elif isinstance(review_result, dict):
        findings = review_result.get("findings", [])
    else:
        findings = []

    if not findings:
        logger.info("No findings to publish for PR #%s", pull.number)
        return {
            "published": False,
            "message": "No issues found. Nothing to comment on."
        }

    try:
        current_commit = pull.head.sha
        existing_reviews = pull.get_reviews()

        # Prevent duplicate reviews
        for review in existing_reviews:
            if (
                review.commit_id == current_commit
                and BOT_MARKER in (review.body or "")
            ):
                logger.info(
                    "Duplicate review skipped for PR #%s",
                    pull.number
                )
                return {
                    "published": False,
                    "duplicate": True,
                    "message": "This commit has already been reviewed."
                }

        comments = []

        for finding in findings:

            severity = finding.get("severity", "UNKNOWN")
            issue = finding.get("issue", "Code issue")
            risk_score = finding.get("risk_score", "N/A")
            code = finding.get(
                "code",
                finding.get("affected_code", "Not available")
            )
            explanation = finding.get(
                "explanation",
                "No explanation provided."
            )
            suggested_fix = finding.get(
                "suggested_fix",
                "No suggested fix provided."
            )

            comment_body = (
                f"## {severity} Severity\n\n"
                f"**Issue:** {issue}\n\n"
                f"**Risk score:** {risk_score}/100\n\n"
                f"**Affected code:**\n"
                f"```python\n{code}\n```\n\n"
                f"**Explanation:**\n{explanation}\n\n"
                f"**Suggested fix:**\n{suggested_fix}\n\n"
                f"{BOT_MARKER}"
            )

            file_path = finding.get(
                "file",
                finding.get("filename")
            )

            line_number = finding.get("line_number")

            if not file_path or not isinstance(line_number, int):
                logger.warning(
                    "Skipping finding with missing file or line number"
                )
                continue

            comments.append({
                "path": file_path,
                "line": line_number,
                "side": "RIGHT",
                "body": comment_body
            })

        if not comments:
            return {
                "published": False,
                "message": "No valid inline comments to publish."
            }

        pull.create_review(
            body=(
                f"{BOT_MARKER}\n"
                "Automated code review by AI PR Review Bot."
            ),
            event="COMMENT",
            comments=comments
        )

        logger.info(
            "Published %s comments on PR #%s",
            len(comments),
            pull.number
        )

        return {
            "published": True,
            "comments_published": len(comments)
        }

    except Exception:
        logger.exception(
            "Failed to publish review on PR #%s",
            pull.number
        )
        return {
            "published": False,
            "error": "Failed to publish GitHub review."
        }
