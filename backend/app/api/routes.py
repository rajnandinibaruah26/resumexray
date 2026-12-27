import json
from typing import Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.config import settings
from app.graph.workflow import run_pipeline, stream_pipeline
from app.models.schemas import AnalysisResponse

router = APIRouter(prefix="/api/v1", tags=["resume-analyzer"])
ALLOWED_EXTENSIONS = (".pdf", ".docx", ".txt", ".md")


async def _read_upload(resume_file: Optional[UploadFile], resume_text: Optional[str]):
    if resume_file is not None:
        fname = resume_file.filename or "resume.pdf"
        if not fname.lower().endswith(ALLOWED_EXTENSIONS):
            raise HTTPException(status_code=400, detail="Use PDF, DOCX, TXT, or MD.")
        raw = await resume_file.read()
        if len(raw) > settings.max_upload_mb * 1024 * 1024:
            raise HTTPException(status_code=413, detail=f"File exceeds {settings.max_upload_mb} MB.")
        return fname, raw, ""
    if resume_text and resume_text.strip():
        return "pasted-resume.txt", None, resume_text.strip()
    raise HTTPException(status_code=400, detail="Provide resume_file or resume_text.")


@router.get("/health")
def health_check():
    return {"status": "ok", "service": "resumexray-api"}


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_resume(
    job_description: str = Form(...),
    resume_file: Optional[UploadFile] = File(default=None),
    resume_text: Optional[str] = Form(default=None),
):
    fname, file_bytes, text = await _read_upload(resume_file, resume_text)
    return run_pipeline(filename=fname, job_description=job_description, file_bytes=file_bytes, resume_text=text)


@router.post("/analyze/stream")
async def analyze_resume_stream(
    job_description: str = Form(...),
    resume_file: Optional[UploadFile] = File(default=None),
    resume_text: Optional[str] = Form(default=None),
):
    fname, file_bytes, text = await _read_upload(resume_file, resume_text)

    def event_generator():
        for chunk in stream_pipeline(filename=fname, job_description=job_description, file_bytes=file_bytes, resume_text=text):
            yield f"data: {json.dumps(chunk)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")