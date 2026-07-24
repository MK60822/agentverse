import sys
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from agent import UniversalBureaucracyAgent, main as console_main
from config import get_settings
from memory import Memory
from models import (
    ChatRequest,
    ChatResponse,
    EligibilityRequest,
    EligibilityResponse,
    FormRequest,
    FormResponse,
    PdfRequest,
    PdfResponse,
    RagRequest,
    RagResponse,
    SearchRequest,
    SearchResponse,
    UploadResponse,
)
from tools.eligibility_tool import EligibilityTool
from tools.form_tool import FormTool
from tools.ocr_tool import OCRTool
from tools.pdf_tool import PDFGeneratorTool
from tools.rag_tool import RAGTool
from tools.search_tool import GovernmentSearchTool
from utils.helpers import slugify
from utils.logger import get_logger


settings = get_settings()
logger = get_logger("FastAPI")
app = FastAPI(title=settings.app_name, version="1.0.0", description="Universal Bureaucracy Agent API")
agent = UniversalBureaucracyAgent()
memory = Memory()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    try:
        return agent.handle_message(request)
    except Exception as exc:
        logger.exception("Chat failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/upload", response_model=UploadResponse)
async def upload(file: UploadFile = File(...)) -> UploadResponse:
    safe_name = slugify(file.filename or "upload")
    saved_path = Path(settings.upload_dir) / safe_name
    try:
        content = await file.read()
        saved_path.write_bytes(content)
        extracted_text = None
        error = None
        try:
            extracted_text = OCRTool().extract_text(saved_path)
        except Exception as exc:
            logger.warning("OCR failed for %s: %s", safe_name, exc)
            error = str(exc)
        return UploadResponse(
            filename=safe_name,
            saved_path=str(saved_path),
            extracted_text=extracted_text,
            error=error,
        )
    except Exception as exc:
        logger.exception("Upload failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/eligibility", response_model=EligibilityResponse)
def eligibility(request: EligibilityRequest) -> EligibilityResponse:
    try:
        return EligibilityTool().check(
            procedure=request.procedure,
            country=request.country,
            age=request.age,
            profile=request.profile,
            documents=request.documents,
        )
    except Exception as exc:
        logger.exception("Eligibility check failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/generate-pdf", response_model=PdfResponse)
def generate_pdf(request: PdfRequest) -> PdfResponse:
    try:
        return PDFGeneratorTool().generate(
            title=request.title,
            content=request.content,
            filename=request.filename,
        )
    except Exception as exc:
        logger.exception("PDF generation failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/search", response_model=SearchResponse)
def search(request: SearchRequest) -> SearchResponse:
    return GovernmentSearchTool().search(request.query, request.max_results)


@app.post("/rag", response_model=RagResponse)
def rag(request: RagRequest) -> RagResponse:
    try:
        rag_tool = RAGTool()
        rag_tool.ingest(collection_name=request.collection_name)
        result = rag_tool.answer(
            question=request.question,
            collection_name=request.collection_name,
            top_k=request.top_k,
        )
        return RagResponse(**result)
    except Exception as exc:
        logger.exception("RAG failed")
        return RagResponse(
            answer="I could not retrieve an answer from local documents.",
            error=str(exc),
        )


@app.post("/form", response_model=FormResponse)
def form(request: FormRequest) -> FormResponse:
    try:
        return FormTool().generate(procedure=request.procedure, profile=request.profile)
    except Exception as exc:
        logger.exception("Form generation failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/history")
def history(user_id: str = "demo-user") -> dict[str, object]:
    return {"user_id": user_id, "sessions": memory.get_history(user_id)}


if __name__ == "__main__":
    if len(sys.argv) > 1:
        console_main()
    else:
        import uvicorn

        uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
