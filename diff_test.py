import os
from dotenv import load_dotenv
from github import Github, Auth

load_dotenv()

token = os.getenv("GITHUB_TOKEN")

auth = Auth.Token(token)
github = Github(auth=auth)

repo = github.get_repo("anubhab-debug/AI-PR-REVIEW-BOT")

# Get your latest open Pull Request
pull_requests = repo.get_pulls(state="open")

for pr in pull_requests:
    print("\nPR Number:", pr.number)
    print("Title:", pr.title)

    print("\n--- CODE DIFF ---\n")

    files = pr.get_files()

    for file in files:
        print("File:", file.filename)
        print("Status:", file.status)
        print("Changes:", file.changes)
        print("\nPatch:")
        print(file.patch)

github.close()