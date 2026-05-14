from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from agents.jd_analyzer import analyze_jd
from agents.match_engine import calculate_match
from agents.resume_parser import parse_resume
from agents.gap_analyzer import analyze_resume_gaps

router = APIRouter()


class AnalyzeRequest(BaseModel):
    resume_path: str = Field(..., min_length=1)
    job_description: str = Field(..., min_length=1)


@router.post("/analyze")
async def analyze_application(payload: AnalyzeRequest):
    try:
        resume_data = parse_resume(payload.resume_path)

        jd_data = analyze_jd(
            payload.job_description
        )

        match_result = calculate_match(
            resume_data,
            jd_data
        )

        gap_analysis = analyze_resume_gaps(
    resume_data,
    jd_data,
    match_result
)

    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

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
            detail="Unable to analyze application.",
        ) from exc

    return {
        "resume_data": resume_data,
        "jd_data": jd_data,
        "match_result": match_result,
        "gap_analysis": gap_analysis,
    }