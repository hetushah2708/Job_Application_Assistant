from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from agents.bullet_rewriter import rewrite_bullet


router = APIRouter()


class RewriteBulletRequest(BaseModel):
    bullet: str = Field(..., min_length=1)
    job_keywords: list[str] = Field(default_factory=list)


@router.post("/rewrite-bullet")
async def rewrite_resume_bullet(payload: RewriteBulletRequest):
    try:
        rewritten = rewrite_bullet(payload.bullet, payload.job_keywords)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to rewrite resume bullet.",
        ) from exc

    return {
        "original": payload.bullet,
        "rewritten": rewritten,
    }
