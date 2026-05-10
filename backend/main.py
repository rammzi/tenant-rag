import os
import re
import time
import shutil
import hashlib
from collections import defaultdict
from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, field_validator
from rag_chain import query
from document_loader import load_documents, chunk_documents
from vector_store import create_vector_store

# ---- Configuration ----
MAX_QUESTION_LENGTH = 500
MAX_FILE_SIZE_MB = 10
ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
RATE_LIMIT_REQUESTS = 20
RATE_LIMIT_WINDOW = 60  # seconds

# ---- Rate Limiter ----
request_log = defaultdict(list)


def check_rate_limit(client_ip: str):
    now = time.time()
    request_log[client_ip] = [
        t for t in request_log[client_ip] if now - t < RATE_LIMIT_WINDOW
    ]
    if len(request_log[client_ip]) >= RATE_LIMIT_REQUESTS:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. Maximum {RATE_LIMIT_REQUESTS} requests per {RATE_LIMIT_WINDOW} seconds.",
        )
    request_log[client_ip].append(now)


# ---- Input Validation ----
class QueryRequest(BaseModel):
    question: str

    @field_validator("question")
    @classmethod
    def validate_question(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("Question cannot be empty")
        if len(v) > MAX_QUESTION_LENGTH:
            raise ValueError(f"Question exceeds maximum length of {MAX_QUESTION_LENGTH} characters")
        if len(v) < 3:
            raise ValueError("Question is too short")
        return v


class QueryResponse(BaseModel):
    answer: str
    sources: list


def sanitize_filename(filename: str) -> str:
    """Remove path traversal characters and sanitize filename."""
    filename = os.path.basename(filename)
    filename = re.sub(r'[^\w\s\-\.]', '', filename)
    filename = filename.strip()
    if not filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    return filename


def validate_pdf(file_path: str) -> bool:
    """Check if file is actually a PDF by reading magic bytes."""
    try:
        with open(file_path, "rb") as f:
            header = f.read(5)
            return header == b"%PDF-"
    except Exception:
        return False


# ---- App Setup ----
app = FastAPI(
    title="TenantRAG API",
    description="AI-powered Dubai rental law assistant",
    version="1.0.0",
    docs_url="/docs" if os.getenv("ENV", "development") == "development" else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1"],
)


# ---- Endpoints ----
@app.get("/")
def health_check():
    return {"status": "running", "service": "TenantRAG API"}


@app.post("/query", response_model=QueryResponse)
def ask_question(request: QueryRequest, req: Request):
    client_ip = req.client.host if req.client else "unknown"
    check_rate_limit(client_ip)

    try:
        result = query(request.question)
        return QueryResponse(
            answer=result["answer"],
            sources=result["sources"],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail="An error occurred while processing your question. Please try again.")


@app.post("/upload")
async def upload_document(file: UploadFile = File(...), req: Request = None):
    if req and req.client:
        check_rate_limit(req.client.host)

    # Validate file extension
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    # Sanitize filename
    safe_filename = sanitize_filename(file.filename)

    # Check file size
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)

    if file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail=f"File size exceeds maximum of {MAX_FILE_SIZE_MB}MB",
        )

    if file_size == 0:
        raise HTTPException(status_code=400, detail="File is empty")

    docs_dir = "../docs"
    file_path = os.path.join(docs_dir, safe_filename)

    # Prevent overwriting existing legal documents
    if os.path.exists(file_path):
        name, ext = os.path.splitext(safe_filename)
        file_hash = hashlib.md5(str(time.time()).encode()).hexdigest()[:8]
        safe_filename = f"{name}_{file_hash}{ext}"
        file_path = os.path.join(docs_dir, safe_filename)

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Validate it's actually a PDF
        if not validate_pdf(file_path):
            os.remove(file_path)
            raise HTTPException(
                status_code=400,
                detail="File is not a valid PDF document",
            )

        documents = load_documents(docs_dir)
        chunks = chunk_documents(documents)
        create_vector_store(chunks)

        return {
            "message": f"Document '{safe_filename}' uploaded and indexed successfully",
            "chunks_created": len(chunks),
        }
    except HTTPException:
        raise
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing the document. Please try again.",
        )