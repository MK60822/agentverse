from pathlib import Path
from typing import Any
import textwrap

from config import get_settings
from models import PdfResponse
from utils.helpers import safe_output_path
from utils.logger import get_logger


class PDFGeneratorTool:
    """Generates citizen-facing PDF reports."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.logger = get_logger(self.__class__.__name__)

    def generate(self, title: str, content: dict[str, Any], filename: str | None = None) -> PdfResponse:
        self.logger.info("Generating PDF: %s", title)
        output_path = safe_output_path(
            self.settings.output_dir,
            filename or title,
            ".pdf",
        )
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
        except Exception as exc:
            self.logger.warning("ReportLab unavailable; using built-in PDF fallback: %s", exc)
            self._generate_basic_pdf(output_path, title, content)
            return PdfResponse(path=str(output_path), filename=Path(output_path).name, title=title)

        styles = getSampleStyleSheet()
        doc = SimpleDocTemplate(str(output_path), pagesize=A4, title=title)
        story = [Paragraph(title, styles["Title"]), Spacer(1, 16)]

        for key, value in content.items():
            story.append(Paragraph(str(key).replace("_", " ").title(), styles["Heading2"]))
            if isinstance(value, list):
                for item in value:
                    story.append(Paragraph(f"- {item}", styles["BodyText"]))
            elif isinstance(value, dict):
                for sub_key, sub_value in value.items():
                    story.append(Paragraph(f"{sub_key}: {sub_value}", styles["BodyText"]))
            else:
                story.append(Paragraph(str(value), styles["BodyText"]))
            story.append(Spacer(1, 10))

        doc.build(story)
        return PdfResponse(path=str(output_path), filename=Path(output_path).name, title=title)

    def _generate_basic_pdf(self, output_path: Path, title: str, content: dict[str, Any]) -> None:
        lines = [title, ""]
        for key, value in content.items():
            lines.append(str(key).replace("_", " ").title())
            if isinstance(value, list):
                lines.extend(f"- {item}" for item in value)
            elif isinstance(value, dict):
                lines.extend(f"{sub_key}: {sub_value}" for sub_key, sub_value in value.items())
            else:
                lines.append(str(value))
            lines.append("")

        wrapped_lines: list[str] = []
        for line in lines:
            wrapped = textwrap.wrap(line, width=88) or [""]
            wrapped_lines.extend(wrapped)

        y_start = 780
        leading = 16
        text_commands = ["BT", "/F1 11 Tf", f"50 {y_start} Td"]
        for index, line in enumerate(wrapped_lines[:44]):
            if index:
                text_commands.append(f"0 -{leading} Td")
            text_commands.append(f"({self._escape_pdf_text(line)}) Tj")
        text_commands.append("ET")
        stream = "\n".join(text_commands).encode("latin-1", errors="replace")

        objects = [
            b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
        ]

        pdf = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for number, obj in enumerate(objects, start=1):
            offsets.append(len(pdf))
            pdf.extend(f"{number} 0 obj\n".encode("ascii"))
            pdf.extend(obj)
            pdf.extend(b"\nendobj\n")

        xref_offset = len(pdf)
        pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
        pdf.extend(b"0000000000 65535 f \n")
        for offset in offsets[1:]:
            pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
        pdf.extend(
            (
                f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
                f"startxref\n{xref_offset}\n%%EOF\n"
            ).encode("ascii")
        )
        output_path.write_bytes(pdf)

    def _escape_pdf_text(self, value: str) -> str:
        return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
