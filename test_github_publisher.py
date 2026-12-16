from types import SimpleNamespace
from unittest.mock import MagicMock

from github_publisher import publish_review_comments


BOT_MARKER = "<!-- ai-pr-review-bot -->"

sample_result = {
    "findings": [
        {
            "file": "practice.py",
            "line_number": 5,
            "severity": "High",
            "issue": "Use of eval()",
            "risk_score": 75,
            "code": "eval(user_input)"
        }
    ]
}


def test_publish_first_review():
    pull = MagicMock()
    pull.head.sha = "commit_123"
    pull.get_reviews.return_value = []

    result = publish_review_comments(pull, sample_result)

    assert result["published"] is True
    assert result["comments_published"] == 1
    pull.create_review.assert_called_once()


def test_skip_duplicate_review():
    pull = MagicMock()
    pull.head.sha = "commit_123"

    previous_review = SimpleNamespace(
        commit_id="commit_123",
        body=f"{BOT_MARKER}\nPrevious review"
    )

    pull.get_reviews.return_value = [previous_review]

    result = publish_review_comments(pull, sample_result)

    assert result["published"] is False
    assert result["duplicate"] is True
    pull.create_review.assert_not_called()


def test_publish_new_commit():
    pull = MagicMock()
    pull.head.sha = "commit_456"

    previous_review = SimpleNamespace(
        commit_id="commit_123",
        body=f"{BOT_MARKER}\nPrevious review"
    )

    pull.get_reviews.return_value = [previous_review]

    result = publish_review_comments(pull, sample_result)

    assert result["published"] is True
    pull.create_review.assert_called_once()


def test_no_findings():
    pull = MagicMock()

    result = publish_review_comments(pull, {"findings": []})

    assert result["published"] is False
    assert "No issues found" in result["message"]
    pull.create_review.assert_not_called()

def test_review_from_other_bot_does_not_block():
    pull = MagicMock()
    pull.head.sha = "commit_123"

    previous_review = SimpleNamespace(
        commit_id="commit_123",
        body="Automated review by another bot"
    )

    pull.get_reviews.return_value = [previous_review]

    result = publish_review_comments(pull, sample_result)

    assert result["published"] is True
    pull.create_review.assert_called_once()