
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

            if not isinstance(finding, dict):
                logger.warning("Skipping invalid finding")
                continue

            severity = str(finding.get("severity", "UNKNOWN")).upper()
            issue = finding.get("issue", "Code issue")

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

            file_path = finding.get(
                "file",
                finding.get("filename")
            )

            line_number = finding.get("line_number")

            # Validate severity
            if severity not in ["HIGH", "MEDIUM", "LOW"]:
                logger.warning("Skipping invalid severity")
                continue

            # Validate risk score
            risk_score = finding.get("risk_score")

            # AI findings may not contain risk_score.
            # Assign a default based on severity.
            if risk_score is None:
                risk_score = {
                    "HIGH": 75,
                    "MEDIUM": 50,
                    "LOW": 25
                }[severity]

            if (
                not isinstance(risk_score, int)
                or isinstance(risk_score, bool)
                or not 0 <= risk_score <= 100
            ):
                logger.warning("Skipping invalid risk score")
                continue

            # Validate file and line
            if (
                not isinstance(file_path, str)
                or not file_path.strip()
                or not isinstance(line_number, int)
                or isinstance(line_number, bool)
                or line_number < 1
            ):
                logger.warning("Skipping invalid file or line number")
                continue

            # Validate finding text
            if not all(
                isinstance(value, str) and value.strip()
                for value in [
                    issue,
                    code,
                    explanation,
                    suggested_fix
                ]
            ):
                logger.warning("Skipping incomplete finding")
                continue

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
