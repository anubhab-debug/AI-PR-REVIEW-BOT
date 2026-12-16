import os
from dotenv import load_dotenv
from github import Github, Auth

# Load environment variables
load_dotenv()

# Get GitHub token
token = os.getenv("GITHUB_TOKEN")

if not token:
    raise ValueError("GitHub token not found in .env file")

# Connect to GitHub
auth = Auth.Token(token)
github = Github(auth=auth)

# Get your GitHub account
user = github.get_user()

print("GitHub connection successful!")
print("Username:", user.login)

# Access your project repository
repo = github.get_repo(f"{user.login}/ai-pr-review-bot")

print("Repository:", repo.full_name)
print("Description:", repo.description)
print("Private:", repo.private)

github.close()