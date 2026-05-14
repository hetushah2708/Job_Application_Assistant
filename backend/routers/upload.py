from pathlib import Path
from shutil import copyfileobj

from fastapi import APIRouter, File, HTTPException, UploadFile, status

router = APIRouter()

UPLOAD_DIR = Path("uploads")
PDF_CONTENT_TYPES = {"application/pdf"}


@router.post("/upload-resume")
async def upload_resume(file: UploadFile = File(...)):
    if file.content_type not in PDF_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are allowed.",
        )

    filename = Path(file.filename or "").name

    if not filename or not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must have a .pdf extension.",
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    file_path = UPLOAD_DIR / filename

    try:
        with file_path.open("wb") as buffer:
            copyfileobj(file.file, buffer)
    except OSError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save uploaded resume.",
        ) from exc
    finally:
        await file.close()

    return {
        "filename": filename,
        "size": file_path.stat().st_size,
        "message": "Resume uploaded successfully",
    }