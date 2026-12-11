import io
from pathlib import Path
from data_prep.loader import load_eval, load_folder, read_bytes
from data_prep.multimodal import describe_image, table_to_markdown
from pipeline.embeddings import HashingEmbedder, get_embedder
from pipeline.tuner import tune_sweep

ROOT = Path(__file__).resolve().parent.parent


def test_table_to_markdown():
    md = table_to_markdown([["Plan", "Price"], ["Basic", "10"], ["Pro", None]])
    assert md.splitlines()[0] == "| Plan | Price |" and "| Pro |  |" in md


def test_pdf_text_and_table_extraction():
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib import colors
    except ImportError:
        return  # reportlab not installed
    buf = io.BytesIO()
    tb = Table([["Quarter", "Revenue"], ["Q1", "100"], ["Q2", "150"]])
    tb.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 1, colors.black)]))
    SimpleDocTemplate(buf, pagesize=letter).build([Paragraph("Quarterly report overview.", getSampleStyleSheet()["Normal"]), tb])
    text = read_bytes("report.pdf", buf.getvalue())
    assert "Quarterly report" in text and "| Quarter | Revenue |" in text and "| Q2 | 150 |" in text


def test_image_without_key_gives_placeholder():
    assert "GROQ_API_KEY" in describe_image(b"x")
    assert "Image chart.png" in read_bytes("chart.png", b"x")


def test_embedder_fallback_and_similarity():
    e = get_embedder()
    assert isinstance(e, HashingEmbedder)
    v = e.embed("annual leave policy")
    assert abs(sum(x * x for x in v) - 1) < 1e-6


def test_tuner_sweep():
    r = tune_sweep(load_folder(ROOT / "data" / "docs"), load_eval(ROOT / "data" / "eval_questions.json")[:4], sizes=(200, 350), ks=(2, 4))
    assert len(r["table"]) == 4 and r["best"]["quality_score"] >= max(x["quality_score"] for x in r["table"]) - 1e-9
