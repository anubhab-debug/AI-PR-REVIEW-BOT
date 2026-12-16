
import json
import ollama
import httpx
import os

from reviewer import review_code


# Configure Ollama client
ollama_client = ollama.Client(
    host=os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434"),
    timeout=httpx.Timeout(120.0)
)


def ai_review_code(changed_files):
    """
    Hybrid AI code reviewer.

    1. Runs rule-based security checks.
    2. Runs AI analysis using Ollama.
    3. Combines findings.
    4. Maps AI findings to added lines.
    5. Avoids duplicate findings.
    """

    findings = []

    # STEP 1: Rule-based review
    try:
        rule_result = review_code(changed_files)

        if isinstance(rule_result, dict):
            findings.extend(rule_result.get("findings", []))

        elif isinstance(rule_result, list):
            findings.extend(rule_result)

    except Exception as e:
        print(f"Rule-based review error: {e}", flush=True)

    # STEP 2: AI review
    for file in changed_files:

        filename = file.get("filename", "Unknown file")
        patch = file.get("patch") or ""

        if not patch:
            continue

        added_lines = []
        current_line = None

        # STEP 3: Extract newly added lines
        for line in patch.splitlines():

            if line.startswith("@@"):
                header = line.split(" ")[2]
                current_line = int(header.split(",")[0][1:])

            elif line.startswith("+") and not line.startswith("+++"):
                added_lines.append({
                    "line_number": current_line,
                    "code": line[1:]
                })
                current_line += 1

            elif line.startswith("-") and not line.startswith("---"):
                continue

            elif current_line is not None:
                current_line += 1

        added_code = "\n".join(
            item["code"] for item in added_lines
        )

        if not added_code.strip():
            continue

        print(f"AI reviewing {filename}...", flush=True)

        # STEP 4: Build AI prompt
        prompt = f"""
You are an expert Python security code reviewer.

Analyze ONLY the newly added Python code below.

CODE:
{added_code}

Identify REAL and demonstrable security vulnerabilities.

Check for:
1. SQL Injection.
2. Hardcoded secrets.
3. Unsafe eval() and exec().
4. Insecure input handling.
5. Other clear security vulnerabilities.

IMPORTANT:
- Function parameters are NOT automatically untrusted.
- Do not invent vulnerabilities.
- Report only demonstrable issues.
- Do not report theoretical problems.
- Do not generate findings merely to fill the response.

SEVERITY:
- HIGH: Serious security vulnerability.
- MEDIUM: Meaningful security weakness.
- LOW: Minor but demonstrable security issue.

Return ONLY valid JSON:

{{
    "findings": [
        {{
            "severity": "HIGH",
            "issue": "SQL Injection",
            "affected_code": "problematic code",
            "explanation": "Why this is vulnerable",
            "suggested_fix": "How to fix it"
        }}
    ]
}}

If no genuine vulnerability exists:

{{"findings": []}}
"""

        # STEP 5: Send code to Ollama
        try:
            response = ollama_client.chat(
                model="qwen2.5-coder:3b",
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                format="json",
                options={"temperature": 0},
            )

            raw_response = response.message.content.strip()

            print("RAW AI RESPONSE:", raw_response, flush=True)

            ai_result = json.loads(raw_response)

            if not isinstance(ai_result, dict):
                continue

            ai_findings = ai_result.get("findings", [])

            if not isinstance(ai_findings, list):
                continue

            # STEP 6: Map AI findings to changed lines
            for finding in ai_findings:

                if not isinstance(finding, dict):
                    continue

                affected_code = finding.get("affected_code", "")

                if not isinstance(affected_code, str):
                    continue

                affected_code = affected_code.strip()

                matching_lines = [
                    item for item in added_lines
                    if affected_code and affected_code in item["code"]
                ]

                # Ignore findings that cannot be mapped
                if not matching_lines:
                    print(
                        f"Could not map AI finding in {filename}",
                        flush=True
                    )
                    continue

                finding["filename"] = filename
                finding["file"] = filename
                finding["line_number"] = matching_lines[0]["line_number"]

                if finding not in findings:
                    findings.append(finding)

        except json.JSONDecodeError as e:
            print(
                f"AI JSON error for {filename}: {e}",
                flush=True
            )

        except Exception as e:
            print(
                f"AI review error for {filename}: {e}",
                flush=True
            )

    # STEP 7: Return combined findings
    return findings
