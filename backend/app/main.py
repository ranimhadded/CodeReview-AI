
import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.schemas.review import ReviewRequest, ReviewResponse
from app.services.review_service import review_code


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


app = FastAPI(
    title="CodeReview AI",
    description="An AI-powered code review assistant.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {
        "message": "Welcome to CodeReview AI API",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "CodeReview AI Backend"
    }


@app.post("/api/review", response_model=ReviewResponse)
async def create_review(request: ReviewRequest):
    try:
        return await review_code(request)

    except Exception:
        logger.exception("Code review failed")

        raise HTTPException(
            status_code=502,
            detail="The code review service is temporarily unavailable."
        )
