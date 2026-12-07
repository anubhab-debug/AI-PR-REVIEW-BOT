
from fastapi import FastAPI

# Create the FastAPI application
app = FastAPI(
    title="AI PR Review Bot",
    description="An AI-powered GitHub Pull Request Reviewer",
    version="1.0.0"
)

# First endpoint
@app.get("/")  #decorator 
def home():
    return {
        "message": "Welcome to AI PR Review Bot!",
        "status": "Running"
    }

# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "project": "AI PR Review Bot"
    }

# Test POST endpoint
@app.post("/review")
def review_code(data: dict):
    return {
        "message": "Code received successfully",
        "received_data": data
    }