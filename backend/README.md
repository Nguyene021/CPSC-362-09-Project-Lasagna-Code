
# Pawgress Backend — Gemini AI Integration

## Overview

This backend uses Python, FastAPI, and the Google Gemini
API to support AI-powered task management in Pawgress.

## Features

### 1. Photo Evidence Verification
Endpoint: POST /api/ai/verify

Accepts:
- task_name: string
- task_description: string
- image: JPEG, PNG, or WEBP (maximum 5 MB)

Returns:
{
  "verified": true,
  "reason": "The image supports task completion."
}

Gemini evaluates whether submitted photo evidence
supports completion of the specified task.

### 2. Custom Task Difficulty Scoring
Endpoint: POST /api/ai/score-task

Example request:
{
  "name": "Clean bedroom",
  "description": "Vacuum and organize the bedroom.",
  "time_limit_minutes": 60
}

Example response:
{
  "point_value": 30,
  "reason": "The task requires moderate effort."
}

The current scoring rubric assigns 1-50 points.
This range is provisional and requires team approval.

## Local Setup

1. Create a Python virtual environment:

   py -m venv backend\.venv

2. Activate the environment (Windows CMD):

   backend\.venv\Scripts\activate.bat

3. Install dependencies:

   python -m pip install -r backend\requirements.txt

4. Create backend/.env using backend/.env.example.

5. Add your own Gemini API key to backend/.env.

6. Start the server from the repository root:

   python -m uvicorn backend.main:app --reload

7. Open the interactive API documentation:

   http://127.0.0.1:8000/docs

## Automated Tests

Run from the repository root:

   python -m pytest backend\tests -v

Current result: 7 tests passing.

Tests use mocked Gemini responses and do not
make real Gemini API requests.

## Security

- Never commit .env or API keys.
- Gemini API calls are made from the Python backend.
- Uploaded images are validated before processing.
- The backend validates the format of AI responses.
- AI output alone must not authorize currency rewards.

## Integration Notes

These endpoints currently return AI evaluations only.

Additional integration is required for:
- User authentication and authorization
- Fetching trusted tasks from MongoDB
- Checking task ownership and expiration
- Preventing duplicate completion rewards
- Updating task status and user currency
- Rate limiting and production error handling
- Connecting the React frontend

The main API endpoints are implemented in main.py.
Gemini functionality is implemented in gemini_service.py.
