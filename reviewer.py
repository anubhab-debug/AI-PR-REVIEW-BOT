import re


def review_code(changed_files):
    """
    Rule-based code reviewer.
    Checks newly added lines in changed files.
    """

    findings = []

    for file in changed_files:
        filename = file.get("filename", "Unknown file")
        patch = file.get("patch") or ""

        new_line_number = None

        for line in patch.splitlines():

            if line.startswith("@@"):
                match = re.search(r"\+(\d+)", line)

                if match:
                    new_line_number = int(match.group(1))

                continue

            if new_line_number is None:
                continue

            if line.startswith("+") and not line.startswith("+++"):
                code_line = line[1:]


                def add_finding(issue, severity,risk_score, code_override = None):
                    findings.append({
                        "file": filename,
                        "line_number": new_line_number,
                        "issue": issue,
                        "severity": severity,
                        "risk_score":risk_score,
                        "code": code_override if code_override is not None else code_line.strip() 
                    })

                if "TODO" in code_line.upper():
                    add_finding("Unfinished task", "Low",25)

                if "FIXME" in code_line.upper():
                    add_finding("Code needs fixing", "Medium",50)

                if(
                    re.search(r"\beval\s*\(", code_line)and not code_line.lstrip().startswith("#")):
                    add_finding(
                        "Potentially unsafe eval() usage",
                        "High",
                        75
                    )

                if re.search(r"/\s*0(?:\D|$)", code_line):
                    add_finding(
                        "Possible division by zero",
                        "High",
                        100
                    )

                if "CRITICAL" in code_line.upper():
                    add_finding(
                            "Critical security issue flagged",
                            "Critical",
                            100
                        )
                secret_patterns = [
                         r'(?i)(password|passwd)\s*[:=]\s*["\'][^"\']+["\']',
                         r'(?i)(api_key|apikey)\s*[:=]\s*["\'][^"\']+["\']',
                         r'(?i)(access_token|auth_token)\s*[:=]\s*["\'][^"\']+["\']'
                ]

                for pattern in secret_patterns:
                     if re.search(pattern, code_line):
                          add_finding(
                             "Possible hardcoded secret detected",
                             "Critical",
                              100,
                              code_override ="[REDACTED: possible hardcoded secret]"
                         )
                          break
                new_line_number += 1

            elif line.startswith("-") and not line.startswith("---"):
                continue

            elif line.startswith(" "):
                new_line_number += 1

    # Calculate severity counts
    severity_counts = {
        "Critical":0,
        "High": 0,
        "Medium": 0,
        "Low": 0
    }

    for finding in findings:
        severity = finding["severity"]
        severity_counts[severity] += 1

    # Calculate overall status
    if severity_counts["Critical"] > 0 or severity_counts["High"] > 0:
         overall_status = "changes_requested"
    elif severity_counts["Medium"] > 0:
         overall_status = "needs_attention"
    else:
         overall_status = "passed"

    return {
        "review_status": "completed",
        "overall_status": overall_status,
        "files_reviewed": len(changed_files),
        "total_issues": len(findings),
        "severity_counts": severity_counts,
        "risk_score_note": "Risk scores are heuristic estimates, not statistical probabilities.",
        "findings": findings
    }


def test_critical_severity():
    changed_files = [
        {
            "filename": "test.py",
            "patch": "@@ -0,0 +1 @@\n+CRITICAL: serious security issue"
        }
    ]

    result = review_code(changed_files)

    assert result["severity_counts"]["Critical"] == 1
    assert result["overall_status"] == "changes_requested"