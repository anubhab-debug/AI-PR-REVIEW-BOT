from ai_reviewer import ai_review_code

files = [
    {
        "filename": "test.py",
        "patch": '''@@ -0,0 +1,2 @@
+query = "SELECT * FROM users WHERE name = " + username
+cursor.execute(query)'''
    }
]

result = ai_review_code(files)

print("\nAI REVIEW RESULT:")
print(result)