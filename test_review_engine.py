from reviewer import review_code


def test_todo_detection():
    files = [{
        "filename": "test.py",
        "patch": "@@ -1,0 +1,1 @@\n+# TODO: finish this"
    }]

    result = review_code(files)

    assert result["total_issues"] == 1
    assert result["findings"][0]["severity"] == "Low"


def test_fixme_detection():
    files = [{
        "filename": "test.py",
        "patch": "@@ -1,0 +1,1 @@\n+# FIXME: fix this"
    }]

    result = review_code(files)

    assert result["total_issues"] == 1
    assert result["findings"][0]["severity"] == "Medium"


def test_eval_detection():
    files = [{
        "filename": "test.py",
        "patch": '@@ -1,0 +1,1 @@\n+result = eval("2+2")'
    }]

    result = review_code(files)

    assert result["total_issues"] == 1
    assert result["findings"][0]["severity"] == "High"


def test_division_by_zero():
    files = [{
        "filename": "test.py",
        "patch": "@@ -1,0 +1,1 @@\n+result = 10 / 0"
    }]

    result = review_code(files)

    assert result["total_issues"] == 1
    assert result["findings"][0]["severity"] == "High"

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


def test_hardcoded_password_detection():
    changed_files = [
        {
            "filename": "test.py",
            "patch": '@@ -0,0 +1 @@\n+password = "example_password"'
        }
    ]

    result = review_code(changed_files)

    assert result["total_issues"] == 1
    assert result["findings"][0]["severity"] == "Critical"
    assert result["findings"][0]["issue"] == "Possible hardcoded secret detected"
    assert "example_password" not in str(result["findings"])
    assert result["findings"][0]["code"] == "[REDACTED: possible hardcoded secret]"

def test_api_key_detection():
    changed_files = [
        {
            "filename": "test.py",
            "patch": '@@ -0,0 +1 @@\n+api_key = "example_key_123"'
        }
    ]

    result = review_code(changed_files)

    assert result["total_issues"] == 1
    assert result["findings"][0]["severity"] == "Critical"

def test_access_token_detection():
    changed_files = [
        {
            "filename": "test.py",
            "patch": '@@ -0,0 +1 @@\n+access_token = "example_token_123"'
        }
    ]

    result = review_code(changed_files)

    assert result["total_issues"] == 1
    assert result["findings"][0]["severity"] == "Critical"

def test_eval_in_comment_not_detected():
    changed_files = [{
        "filename": "test.py",
        "patch": '@@ -0,0 +1 @@\n+# eval("2+2")'
    }]

    result = review_code(changed_files)

    assert result["total_issues"] == 0

def test_line_number_accuracy():
    changed_files = [{
        "filename": "test.py",
        "patch": (
            "@@ -1,2 +1,3 @@\n"
            " existing_line = 10\n"
            "+# TODO: complete this\n"
            "+# FIXME: repair this\n"
        )
    }]

    result = review_code(changed_files)

    assert result["findings"][0]["line_number"] == 2
    assert result["findings"][1]["line_number"] == 3

def test_severity_summary():
    changed_files = [{
        "filename": "test.py",
        "patch": (
            "@@ -0,0 +1,3 @@\n"
            "+# TODO: finish this\n"
            "+# FIXME: repair this\n"
            '+result = eval("2+2")\n'
        )
    }]

    result = review_code(changed_files)

    assert result["severity_counts"]["Low"] == 1
    assert result["severity_counts"]["Medium"] == 1
    assert result["severity_counts"]["High"] == 1
    assert result["total_issues"] == 3
    assert result["overall_status"] == "changes_requested"

def test_empty_patch():
    changed_files = [{
        "filename": "empty.py",
        "patch": ""
    }]

    result = review_code(changed_files)

    assert result["total_issues"] == 0
    assert result["findings"] == []


def test_none_patch():
    changed_files = [{
        "filename": "empty.py",
        "patch": None
    }]

    result = review_code(changed_files)

    assert result["total_issues"] == 0
    assert result["findings"] == []