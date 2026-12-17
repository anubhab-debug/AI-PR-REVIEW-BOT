
import json
import logging
import os
import httpx
import ollama

from reviewer import review_code

logger = logging.getLogger(__name__)

MODEL_NAME = "qwen2.5-coder:3b"

SEVERITY_SCORES = {
    "CRITICAL": 100,
    "HIGH": 75,
    "MEDIUM": 50,
    "LOW": 25,
}

ollama_client = ollama.Client(
    host=os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434"),
    timeout=httpx.Timeout(120.0),
)


def extract_added_lines(patch):
    """Extract added lines and their new line numbers from a GitHub patch."""

    added_lines = []
    current_line = None

    if not patch:
        return added_lines

    for line in patch.splitlines():

        if line.startswith("@@"):
            try:
                new_part = line.split("+")[1].split(" ")[0]
                current_line = int(new_part.split(",")[0])
            except (IndexError, ValueError):
                current_line = None

            continue

        if line.startswith("+++"):
            continue

        if line.startswith("---"):
            continue

        if line.startswith("+"):
            if current_line is not None:
                added_lines.append({
                    "line_number": current_line,
                    "code": line[1:],
                })

                current_line += 1

        elif line.startswith("-"):
            continue

        else:
            if current_line is not None:
                current_line += 1

    return added_lines


def build_prompt(added_code):

    return f"""
You are an expert Python security code reviewer.

Analyze ONLY the added code below.

Find genuine security vulnerabilities and bugs.

Return ONLY valid JSON in this exact structure:

{{
    "findings": [
        {{
            "severity": "HIGH",
            "issue": "SQL Injection",
            "affected_code": "exact vulnerable code",
            "explanation": "Explain clearly why this code is vulnerable.",
            "suggested_fix": "Provide a safe corrected approach."
        }}
    ]
}}

STRICT RULES:
1. Always include all five fields.
2. Never leave any field empty.
3. affected_code must be copied from the supplied code.
4. Do not invent vulnerabilities.
5. If no genuine issue exists, return {{"findings": []}}.
6. Return valid JSON only. No Markdown.

ADDED CODE:
{added_code}
"""



def validate_finding(finding):

    if not isinstance(finding, dict):
        return None

    severity = finding.get("severity")
    issue = finding.get("issue")
    affected_code = finding.get("affected_code")

    if not isinstance(severity, str):
        return None

    severity = severity.strip().upper()

    if severity not in SEVERITY_SCORES:
        return None

    if not isinstance(issue, str) or not issue.strip():
        return None

    if not isinstance(affected_code, str) or not affected_code.strip():
        return None

    explanation = finding.get("explanation")
    suggested_fix = finding.get("suggested_fix")

    # Clearly identify missing AI-generated details.
    if not isinstance(explanation, str) or not explanation.strip():
        explanation = (
            "The AI identified this potential issue but did not "
            "provide an explanation. Manual verification is required."
        )

    if not isinstance(suggested_fix, str) or not suggested_fix.strip():
        suggested_fix = (
            "No AI-generated fix was provided. Review the affected "
            "code and apply an appropriate secure correction."
        )

    return {
        "severity": severity,
        "issue": issue.strip(),
        "affected_code": affected_code.strip(),
        "explanation": explanation.strip(),
        "suggested_fix": suggested_fix.strip(),
        "risk_score": SEVERITY_SCORES[severity],
    }


def ai_review_code(changed_files):
    """Combine rule-based and Ollama-powered code review."""

    findings = []

    # STEP 1: Rule-based review
    try:
        rule_result = review_code(changed_files)

        if isinstance(rule_result, dict):
            rule_findings = rule_result.get("findings", [])
        elif isinstance(rule_result, list):
            rule_findings = rule_result
        else:
            rule_findings = []

        if isinstance(rule_findings, list):
            findings.extend(rule_findings)

    except Exception:
        logger.exception("Rule-based review failed")

    # STEP 2: AI-powered review
    for changed_file in changed_files:

        filename = changed_file.get("filename", "unknown")
        patch = changed_file.get("patch", "")

        added_lines = extract_added_lines(patch)

        if not added_lines:
            continue

        added_code = "\n".join(
            item["code"] for item in added_lines
        )

        prompt = build_prompt(added_code)

        try:
            response = ollama_client.chat(
                model=MODEL_NAME,
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                format="json",
                options={
                    "temperature": 0,
                },
            )

            raw_response = response.message.content.strip()

            logger.warning("Raw AI response: %s", raw_response)

            ai_result = json.loads(raw_response)

            if not isinstance(ai_result, dict):
                logger.warning("Invalid AI response format for %s", filename)
                continue

            ai_findings = ai_result.get("findings", [])

            if not isinstance(ai_findings, list):
                logger.warning("AI findings must be a list for %s", filename)
                continue

            for finding in ai_findings:

                validated = validate_finding(finding)

                if validated is None:
                    logger.warning(
                        "Discarded invalid AI finding in %s",
                        filename,
                    )
                    continue

                # Match affected code to an added line.
                matched_line = None

                for item in added_lines:
                    if (
                        validated["affected_code"] in item["code"]
                        or item["code"] in validated["affected_code"]
                    ):
                        matched_line = item["line_number"]
                        break

                if matched_line is None:
                    logger.warning(
                        "Could not match AI finding to added code in %s",
                        filename,
                    )
                    continue

                validated["filename"] = filename
                validated["file"] = filename
                validated["line_number"] = matched_line

                # Avoid duplicate findings.
                duplicate = any(
                    existing.get("filename", existing.get("file")) == filename
                    and existing.get("issue") == validated["issue"]
                    and existing.get("line_number") == matched_line
                    for existing in findings
                )

                if not duplicate:
                    findings.append(validated)

        except json.JSONDecodeError:
            logger.exception("Ollama returned invalid JSON for %s", filename)

        except Exception:
            logger.exception("AI review failed for %s", filename)

    return findings
