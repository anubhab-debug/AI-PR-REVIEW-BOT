from ai_reviewer import ai_review_code
from unittest.mock import patch, MagicMock

def test_ai_review():

    files = [
        {
            "filename": "login.py",
            "patch": """@@ -1,2 +1,3 @@
+def login(username, password):
+    query = "SELECT * FROM users WHERE username = '" + username + "'"
+    return query
"""
        }
    ]

    print("Starting AI code review...", flush=True)

    result = ai_review_code(files)

    assert len(result) == 1
    assert result[0]["issue"] == "SQL Injection"
    assert result[0]["severity"] == "HIGH"
    assert result[0]["filename"] == "login.py"

    print("\nAI REVIEW RESULT:")
    print(result[0])


def test_multiple_findings():

    files = [
        {
            "filename": "security.py",
            "patch": """@@ -0,0 +1,6 @@
+def check_user(username):
+    query = "SELECT * FROM users WHERE name = '" + username + "'"
+    password = "example-hardcoded-password"
+    result = eval("2 + 2")
+    return query, password, result
"""
        }
    ]

    result = ai_review_code(files)

    print("\nMULTIPLE FINDINGS RESULT:")
    for finding in result:
        print(finding)

    assert len(result) >= 2


def test_hardcoded_secret_detection():

    files = [
        {
            "filename": "config.py",
            "patch": """@@ -0,0 +1,2 @@
+password = "example-hardcoded-password"
+print("Application started")
"""
        }
    ]

    result = ai_review_code(files)

    print("\nHARDCODED SECRET TEST:")
    for finding in result:
        print(finding)

    secret_findings = [
        finding for finding in result
        if any(
            word in str(finding).lower()
            for word in ["secret", "password", "credential"]
        )
    ]

    assert len(secret_findings) >= 1

def test_unsafe_eval_detection():

    files = [
        {
            "filename": "calculator.py",
            "patch": """@@ -0,0 +1,2 @@
+def calculate(user_input):
+    return eval(user_input)
"""
        }
    ]

    result = ai_review_code(files)

    print("\nUNSAFE EVAL TEST:")
    for finding in result:
        print(finding)

    eval_findings = [
        finding for finding in result
        if "eval" in str(finding).lower()
    ]

    assert len(eval_findings) >= 1

def test_clean_code():

    files = [
        {
            "filename": "calculator.py",
            "patch": """@@ -0,0 +1,3 @@
+def add(a, b):
+    result = a + b
+    return result
"""
        }
    ]

    result = ai_review_code(files)

    print("\nCLEAN CODE TEST:")
    print(result)

    assert len(result) == 0


if __name__ == "__main__":
    test_ai_review()
    test_multiple_findings()
    test_hardcoded_secret_detection()
    test_clean_code()
def test_invalid_ai_response():

    files = [
        {
            "filename": "example.py",
            "patch": """@@ -0,0 +1,2 @@
+def add(a, b):
+    return a + b
"""
        }
    ]

    mock_response = MagicMock()
    mock_response.message.content = "INVALID JSON"

    with patch(
        "ai_reviewer.ollama.chat",
        return_value=mock_response
    ):
        result = ai_review_code(files)

    assert isinstance(result, list)

