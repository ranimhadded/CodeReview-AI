# CodeReview-AI

**AI-Powered Code Review Platform combining Large Language Models and Static Code Analysis.**

## Overview

CodeReview-AI is a full-stack application that automates Python code reviews by combining AI-powered analysis with static code analysis.

Users can submit Python code and receive a structured review containing potential bugs, code quality issues, and improvement suggestions.

## Features

- AI-powered code analysis using Groq.
- Static code analysis using SonarQube Cloud.
- Parallel execution of both analysis services.
- Automatic merging of findings from multiple sources.
- Duplicate finding detection.
- Structured review results.
- Backend unit testing with Pytest.

## Technologies

**Frontend**
- React
- TypeScript
- Vite

**Backend**
- Python
- FastAPI
- Pytest

**AI & Code Analysis**
- Groq API (`openai/gpt-oss-20b`)
- SonarQube Cloud

## Architecture

1. The user submits Python code through the React frontend.
2. The frontend sends a request to the FastAPI backend.
3. The backend launches Groq and SonarQube analyses in parallel.
4. Results are collected and merged.
5. Duplicate findings are handled.
6. The final review is returned to the frontend.

## Getting Started

### Prerequisites

- Python
- Node.js and npm
- Groq API key
- SonarQube Cloud account and project configuration

### Backend Setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Configure your environment variables using the provided `.env.example` file.

Start the backend:

```bash
uvicorn app.main:app --reload
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

## Testing

Run backend tests using:

```bash
pytest
```

## Project Purpose

This project explores the integration of Large Language Models and traditional static analysis tools to provide more comprehensive and actionable code reviews.
