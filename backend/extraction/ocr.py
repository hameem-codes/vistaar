"""Local offline OCR abstraction for scanned PDF pages (Task 09D-1)."""

from __future__ import annotations

from dataclasses import dataclass, field
import shutil
from typing import Literal, Protocol


@dataclass
class OCRLineBox:
    text: str
    bbox: list[float]  # [x1, y1, x2, y2] in image pixel coordinates
    confidence: float | None = None


@dataclass
class OCRPageResult:
    text: str
    confidence: float | None
    engine: str
    language: str
    status: Literal["ok", "unavailable", "error"]
    error: str | None = None
    lines: list[OCRLineBox] = field(default_factory=list)
    image_width: int | None = None
    image_height: int | None = None
    raw_confidence: float | None = None


def reconstruct_table_rows(lines: list[OCRLineBox], y_tolerance: float = 12.0) -> list[list[str]]:
    """Group OCRLineBox items into rows by y-center and sort cells left-to-right."""
    if not lines:
        return []
    sorted_lines = sorted(lines, key=lambda l: (l.bbox[1] + l.bbox[3]) / 2.0)
    rows: list[list[OCRLineBox]] = []
    for item in sorted_lines:
        yc = (item.bbox[1] + item.bbox[3]) / 2.0
        if not rows:
            rows.append([item])
            continue
        prev_yc = (rows[-1][0].bbox[1] + rows[-1][0].bbox[3]) / 2.0
        if abs(yc - prev_yc) <= y_tolerance:
            rows[-1].append(item)
        else:
            rows.append([item])
    return [[c.text for c in sorted(r, key=lambda l: l.bbox[0])] for r in rows]


class OCREngine(Protocol):
    def is_available(self) -> bool:
        ...

    def ocr_page(self, png_bytes: bytes, *, lang: str = "eng") -> OCRPageResult:
        ...


class TesseractLocalEngine:
    """Local Tesseract OCR wrapper; never falls back to external/paid services."""

    engine_name = "tesseract"

    def is_available(self) -> bool:
        if shutil.which("tesseract") is None:
            return False
        try:
            import pytesseract  # noqa: F401
            return True
        except ImportError:
            return False

    def ocr_page(self, png_bytes: bytes, *, lang: str = "eng") -> OCRPageResult:
        if not self.is_available():
            return OCRPageResult(
                text="",
                confidence=None,
                engine=self.engine_name,
                language=lang,
                status="unavailable",
                error="Tesseract executable or pytesseract package is not installed.",
            )
        try:
            import io
            from PIL import Image
            import pytesseract

            img = Image.open(io.BytesIO(png_bytes))
            text = (pytesseract.image_to_string(img, lang=lang, timeout=15) or "").strip()
            return OCRPageResult(
                text=text,
                confidence=None,
                engine=self.engine_name,
                language=lang,
                status="ok",
            )
        except Exception as exc:
            return OCRPageResult(
                text="",
                confidence=None,
                engine=self.engine_name,
                language=lang,
                status="error",
                error=str(exc),
            )


class PaddleOCREngine:
    """Local CPU-only PaddleOCR PP-OCRv5 Mobile adapter with lazy reusable model instance."""

    engine_name = "paddleocr"

    def __init__(self, lang: str = "en") -> None:
        self.lang = lang
        self._ocr = None

    def is_available(self) -> bool:
        try:
            import paddleocr  # noqa: F401
            return True
        except ImportError:
            return False

    def _get_model(self):
        if self._ocr is None:
            from paddleocr import PaddleOCR

            self._ocr = PaddleOCR(
                lang=self.lang,
                device="cpu",
                enable_mkldnn=False,
                text_detection_model_name="PP-OCRv5_mobile_det",
                text_recognition_model_name="en_PP-OCRv5_mobile_rec",
                use_doc_orientation_classify=False,
                use_doc_unwarping=False,
                use_textline_orientation=False,
            )
        return self._ocr

    def ocr_page(self, png_bytes: bytes, *, lang: str = "en") -> OCRPageResult:
        if not self.is_available():
            return OCRPageResult(
                text="",
                confidence=None,
                engine=self.engine_name,
                language=lang,
                status="unavailable",
                error="paddleocr package is not installed.",
            )
        try:
            import cv2
            import numpy as np

            arr = np.frombuffer(png_bytes, dtype=np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if img is None:
                return OCRPageResult(
                    text="",
                    confidence=None,
                    engine=self.engine_name,
                    language=lang,
                    status="error",
                    error="Failed to decode PNG bytes.",
                )
            model = self._get_model()
            results = model.predict(img)
            texts: list[str] = []
            scores: list[float] = []
            line_boxes: list[OCRLineBox] = []
            for res in results or []:
                rec_texts = res.get("rec_texts") if isinstance(res, dict) else getattr(res, "rec_texts", None)
                rec_scores = res.get("rec_scores") if isinstance(res, dict) else getattr(res, "rec_scores", None)
                rec_boxes = res.get("rec_boxes") if isinstance(res, dict) else getattr(res, "rec_boxes", None)
                if rec_texts:
                    for idx, t in enumerate(rec_texts):
                        txt = str(t).strip()
                        if not txt:
                            continue
                        texts.append(txt)
                        sc = float(rec_scores[idx]) if (rec_scores is not None and idx < len(rec_scores)) else None
                        if sc is not None:
                            scores.append(sc)
                        if rec_boxes is not None and idx < len(rec_boxes):
                            box = [float(v) for v in rec_boxes[idx][:4]]
                            line_boxes.append(OCRLineBox(text=txt, bbox=box, confidence=sc))
            avg_conf = (sum(scores) / len(scores)) if scores else None
            capped_conf = min(avg_conf, 0.85) if avg_conf is not None else None
            return OCRPageResult(
                text="\n".join(texts).strip(),
                confidence=capped_conf,
                raw_confidence=avg_conf,
                engine=self.engine_name,
                language=lang,
                status="ok",
                lines=line_boxes,
                image_width=int(img.shape[1]),
                image_height=int(img.shape[0]),
            )
        except Exception as exc:
            return OCRPageResult(
                text="",
                confidence=None,
                engine=self.engine_name,
                language=lang,
                status="error",
                error=str(exc),
            )


def reconstruct_table_grid(
    lines: list[OCRLineBox],
    y_tolerance: float = 12.0,
    x_tolerance: float = 25.0,
) -> dict:
    """Conservatively reconstruct a 2D table grid with None for empty cells and ambiguity flag."""
    if not lines:
        return {"rows": [], "column_anchors": [], "is_ambiguous": False}

    # 1. Establish column x-anchors
    x_starts = sorted(l.bbox[0] for l in lines)
    anchors: list[float] = []
    for x in x_starts:
        if not anchors or abs(x - anchors[-1]) > x_tolerance:
            anchors.append(x)

    # 2. Group into rows by y-center
    sorted_lines = sorted(lines, key=lambda l: (l.bbox[1] + l.bbox[3]) / 2.0)
    raw_rows: list[list[OCRLineBox]] = []
    for item in sorted_lines:
        yc = (item.bbox[1] + item.bbox[3]) / 2.0
        if not raw_rows:
            raw_rows.append([item])
            continue
        prev_yc = (raw_rows[-1][0].bbox[1] + raw_rows[-1][0].bbox[3]) / 2.0
        if abs(yc - prev_yc) <= y_tolerance:
            raw_rows[-1].append(item)
        else:
            raw_rows.append([item])

    # 3. Assign cells to column slots, preserving None for empty cells
    grid: list[list[str | None]] = []
    is_ambiguous = False
    for r in raw_rows:
        row_cells: list[str | None] = [None] * len(anchors)
        for item in r:
            col_idx = min(range(len(anchors)), key=lambda i: abs(item.bbox[0] - anchors[i]))
            if row_cells[col_idx] is not None:
                is_ambiguous = True
                row_cells[col_idx] = f"{row_cells[col_idx]} {item.text}"
            else:
                row_cells[col_idx] = item.text
        grid.append(row_cells)

    return {"rows": grid, "column_anchors": anchors, "is_ambiguous": is_ambiguous}
