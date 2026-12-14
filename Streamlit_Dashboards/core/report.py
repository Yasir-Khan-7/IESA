"""PDF reports, built in memory with reportlab.

Charts in a PDF are drawn with matplotlib, because Plotly needs a headless
browser to export images and a hosted app may not have one.
"""

from __future__ import annotations

import textwrap
from io import BytesIO
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

LOGO = Path(__file__).resolve().parent.parent / "images" / "iesa_green.png"
TEAL, INK, MUTED, ORANGE = HexColor("#0b8793"), HexColor("#12201f"), HexColor("#5b6b62"), HexColor("#dc3f34")
WIDTH, HEIGHT = A4
MARGIN = 48


def chart_png(df: pd.DataFrame, kind: str, x: str, y: str, title: str) -> BytesIO:
    """A bar or line chart as a PNG held in memory."""
    fig, ax = plt.subplots(figsize=(5.2, 3.2), dpi=150)
    xs = df[x].astype(str)
    if kind == "Line":
        ax.plot(xs, df[y], color="#17a398", linewidth=2, marker="o", markersize=4)
    else:
        ax.bar(xs, df[y], color="#17a398")
    ax.set_title(title, fontsize=10, color="#12201f", loc="left")
    ax.set_ylabel(y, fontsize=8)
    ax.tick_params(axis="both", labelsize=7)
    step = max(1, len(xs) // 8)
    ax.set_xticks(range(0, len(xs), step))
    ax.set_xticklabels(xs.iloc[::step], rotation=45, ha="right")
    ax.grid(axis="y", color="#e6eeec")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    buffer = BytesIO()
    fig.savefig(buffer, format="png")
    plt.close(fig)
    buffer.seek(0)
    return buffer


class Report:
    """A small page-by-page PDF writer with the IESA header and footer."""

    def __init__(self, title: str, subtitle: str = "") -> None:
        self.buffer = BytesIO()
        self.pdf = canvas.Canvas(self.buffer, pagesize=A4)
        self.title = title
        self.page = 0
        self._new_page(subtitle)

    def _new_page(self, subtitle: str = "") -> None:
        if self.page:
            self._footer()
            self.pdf.showPage()
        self.page += 1
        self.pdf.setStrokeColor(ORANGE)
        self.pdf.setLineWidth(3)
        self.pdf.line(0, HEIGHT - 6, WIDTH, HEIGHT - 6)
        if LOGO.exists():
            self.pdf.drawImage(ImageReader(str(LOGO)), WIDTH - MARGIN - 70, HEIGHT - 52, width=70, height=28,
                               preserveAspectRatio=True, mask="auto")
        self.pdf.setFillColor(INK)
        self.pdf.setFont("Helvetica-Bold", 18 if self.page == 1 else 12)
        self.pdf.drawString(MARGIN, HEIGHT - 48, self.title if self.page == 1 else f"{self.title} (continued)")
        self.y = HEIGHT - 70
        if subtitle:
            self.text(subtitle, color=MUTED)
        self.pdf.setStrokeColor(TEAL)
        self.pdf.setLineWidth(1)
        self.pdf.line(MARGIN, self.y, WIDTH - MARGIN, self.y)
        self.y -= 18

    def _footer(self) -> None:
        self.pdf.setFont("Helvetica", 8)
        self.pdf.setFillColor(MUTED)
        self.pdf.drawString(MARGIN, 28, "IESA · Intelligent Energy Scenario Analysis")
        self.pdf.drawRightString(WIDTH - MARGIN, 28, f"Page {self.page}")

    def _room(self, needed: float) -> None:
        if self.y - needed < 50:
            self._new_page()

    def heading(self, text: str) -> None:
        self._room(30)
        self.pdf.setFont("Helvetica-Bold", 12)
        self.pdf.setFillColor(TEAL)
        self.pdf.drawString(MARGIN, self.y, _plain(text))
        self.y -= 18

    def text(self, text: str, size: int = 10, color=INK, width: int = 96) -> None:
        self.pdf.setFont("Helvetica", size)
        for paragraph in str(text).split("\n"):
            for line in textwrap.wrap(_plain(paragraph), width) or [""]:
                self._room(size + 4)
                self.pdf.setFont("Helvetica", size)
                self.pdf.setFillColor(color)
                self.pdf.drawString(MARGIN, self.y, line)
                self.y -= size + 4
        self.y -= 4

    def image(self, png: BytesIO, width: float = 250, height: float = 154, column: int | None = None) -> None:
        """Draw an image. With `column` 0 or 1, two images sit side by side."""
        if column in (None, 0):
            self._room(height + 12)
        x = MARGIN if column in (None, 0) else MARGIN + width + 10
        self.pdf.drawImage(ImageReader(png), x, self.y - height, width=width, height=height, preserveAspectRatio=True)
        if column in (None, 1):
            self.y -= height + 12

    def finish(self) -> bytes:
        self._footer()
        self.pdf.save()
        return self.buffer.getvalue()


def _plain(text: str) -> str:
    """Helvetica cannot draw emoji or markdown marks, so strip them."""
    cleaned = str(text).replace("**", "").replace("`", "").replace("•", "-")
    return cleaned.encode("latin-1", "ignore").decode("latin-1").strip() if cleaned.strip() else ""
