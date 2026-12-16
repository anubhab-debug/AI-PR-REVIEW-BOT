import os
from dotenv import load_dotenv
from github import Github, Auth

load_dotenv()

token = os.getenv("GITHUB_TOKEN")

auth = Auth.Token(token)
github = Github(auth=auth)

repo = github.get_repo("anubhab-debug/AI-PR-REVIEW-BOT")

# Fetch open Pull Requests
pull_requests = repo.get_pulls(state="open")

print("Open Pull Requests:")

for pr in pull_requests:
    print("----------------------")
    print("PR Number:", pr.number)
    print("Title:", pr.title)
    print("Author:", pr.user.login)
    print("State:", pr.state)
    print("URL:", pr.html_url)

github.close()