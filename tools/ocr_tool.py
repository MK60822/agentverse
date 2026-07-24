from pathlib import Path

from utils.logger import get_logger


class OCRTool:
    """Extracts text from uploaded PDFs, text files, and images."""

    def __init__(self) -> None:
        self.logger = get_logger(self.__class__.__name__)

    def extract_text(self, file_path: str | Path) -> str:
        path = Path(file_path)
        self.logger.info("Running OCR extraction for %s", path.name)
        if not path.exists():
            raise FileNotFoundError(f"Uploaded file not found: {path}")

        suffix = path.suffix.lower()
        if suffix in {".txt", ".md", ".csv"}:
            return path.read_text(encoding="utf-8", errors="ignore")
        if suffix == ".pdf":
            return self._extract_pdf(path)
        if suffix in {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tiff"}:
            return self._extract_image(path)
        raise ValueError(f"Unsupported OCR file type: {suffix}")

    def _extract_pdf(self, path: Path) -> str:
        try:
            from pypdf import PdfReader
        except Exception as exc:
            raise RuntimeError("PDF extraction requires pypdf. Install requirements.txt.") from exc

        reader = PdfReader(str(path))
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n".join(page.strip() for page in pages if page.strip())
        if not text:
            raise RuntimeError("No extractable text found in PDF. Try uploading a clearer document.")
        return text

    def _extract_image(self, path: Path) -> str:
        try:
            import easyocr
        except Exception as exc:
            raise RuntimeError("Image OCR requires EasyOCR. Install requirements.txt.") from exc

        reader = easyocr.Reader(["en"], gpu=False)
        results = reader.readtext(str(path), detail=0)
        text = "\n".join(results).strip()
        if not text:
            raise RuntimeError("OCR completed but no text was detected.")
        return text
