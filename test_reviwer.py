from reviewer import review_code

test_files = [
    {
        "filename": "practice.py",
        "patch": """@@ -1,4 +1,5 @@
 def calculate_total(price, quantity):
-    total = price + quantity
+    total = price * quantity
     return total
+# TODO: Check this function
"""
    }
]

result = review_code(test_files)

print("\n===== LINE NUMBER TEST =====")

for finding in result["findings"]:
    print("File:", finding["file"])
    print("Line:", finding["line_number"])
    print("Issue:", finding["issue"])
    print("Severity:", finding["severity"])