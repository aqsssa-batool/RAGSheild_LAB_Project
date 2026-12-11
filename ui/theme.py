"""RAGShield Lab visual theme: lavender backdrop, dark navy-violet app shell, white content panel, lime call-to-action buttons
(inspired by the 'Agent.ai' dashboard design)."""
from __future__ import annotations
import base64, html
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"
LOGO_SVG = ASSETS / "logo.svg"
LOGO_PNG = ASSETS / "logo.png"
FAVICON = ASSETS / "favicon.png"
PALETTE = ["#7d6db8", "#c5e63c", "#4a90d9", "#19b6a6", "#ef6a6a", "#f0a04b"]

CSS = r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Poppins:wght@500;600;700;800&display=swap');
:root {
  --shell:#211c35; --shell-2:#2b2544; --shell-3:#352e52; --shell-line:rgba(255,255,255,.09);
  --lime:#d8f56e; --lime-hover:#e6ff82; --purple:#7d6db8; --purple-deep:#6a5aa6; --lavender:#c8b6ff;
  --panel:#fbfbfe; --ink:#1f1b33; --ink-2:#3a3553; --muted:#7a7498; --line:#ebe8f5; --soft:#f1eefb; --field:#f6f5fb;
}
html, body, [class*="css"], .stApp { font-family:'Inter','Segoe UI',sans-serif; }

/* ---------- page: lavender gradient backdrop + dark app shell ---------- */
.stApp { background:linear-gradient(180deg,#cdb4ea 0%,#b698de 45%,#9b7ac6 100%); background-attachment:fixed; }
header[data-testid="stHeader"] { background:transparent; }
[data-testid="stToolbar"], [data-testid="stToolbar"] * { color:#ffffff !important; }
[data-testid="stAppViewContainer"] { background:transparent; }
.block-container {
  max-width:1360px; margin:3.4rem auto 2rem; padding:1.7rem 1.9rem 1.6rem;
  background:linear-gradient(180deg,#231e38 0%,#1e1a31 100%); border:1px solid rgba(255,255,255,.07); border-radius:30px;
  box-shadow:0 34px 80px rgba(48,25,100,.42), inset 0 1px 0 rgba(255,255,255,.06); position:relative; z-index:1;
}
h1,h2,h3,h4 { font-family:'Poppins','Inter',sans-serif; color:var(--ink) !important; letter-spacing:-.02em; font-weight:700; }
p, li, label, .stMarkdown { color:var(--ink-2); }
[data-testid="stCaptionContainer"], .stCaption { color:var(--muted) !important; }
a { color:#6a58c2 !important; font-weight:600; }

/* ---------- hero (sits on the dark shell) ---------- */
.rs-hero { display:flex; align-items:center; gap:24px; padding:6px 6px 4px; margin-bottom:10px; }
.rs-hero .rs-sub { color:#aaa3cc !important; }
.rs-hero img { width:96px; height:96px; object-fit:contain; flex:none; filter:drop-shadow(0 8px 18px rgba(0,0,0,.35)); }
.rs-hero p.rs-title { font-family:'Poppins','Inter',sans-serif; font-size:3.8rem !important; line-height:1.04 !important; font-weight:800; letter-spacing:-.04em; margin:0 !important; padding:0 !important; color:#ffffff !important; }
.rs-hero p.rs-title span { background:linear-gradient(90deg,#d2c4ff,#8f7fe0); -webkit-background-clip:text; background-clip:text; color:transparent; }
.rs-sub { color:#aaa3cc; font-size:1.05rem; font-weight:500; margin-top:8px; letter-spacing:.01em; }
.rs-pills { display:flex; flex-wrap:wrap; gap:8px; margin:6px 0 20px 0; }
.rs-pill { font-size:.77rem; padding:6px 13px; border-radius:999px; color:#c9c2e8; font-weight:500; border:1px solid var(--shell-line); background:var(--shell-2); }
.rs-pill b { color:var(--lime); font-weight:700; }
.rs-pill.live b { color:#8ff0b8; }

/* ---------- tabs = dark navigation, content = white panel ---------- */
div[data-baseweb="tab-list"], div[role="tablist"] { gap:6px; flex-wrap:wrap; border-bottom:0 !important; padding-bottom:2px; }
div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] { display:none !important; }
button[data-baseweb="tab"], [data-testid="stTab"] { color:#b4add3 !important; padding:11px 17px !important; height:auto !important; border-radius:13px !important; font-weight:600; background:transparent; }
button[data-baseweb="tab"] p, [data-testid="stTab"] p { color:inherit !important; }
button[data-baseweb="tab"]:hover, [data-testid="stTab"]:hover { background:var(--shell-2) !important; color:#ffffff !important; }
button[data-baseweb="tab"][aria-selected="true"], [data-testid="stTab"][aria-selected="true"] {
  background:var(--shell-3) !important; color:#ffffff !important; box-shadow:inset 0 -3px 0 var(--lime); }
div[data-baseweb="tab-panel"], [role="tabpanel"] {
  background:var(--panel); border-radius:24px; padding:28px 30px 32px !important; margin-top:12px; color:var(--ink);
  box-shadow:0 10px 30px rgba(10,6,30,.28);
}

/* ---------- buttons: purple pills, lime for the main action ---------- */
.stButton>button, .stDownloadButton>button { border-radius:12px; border:0; background:var(--purple); color:#ffffff; font-weight:600; transition:all .16s; box-shadow:0 4px 12px rgba(94,76,160,.22); }
.stButton>button p, .stDownloadButton>button p { color:inherit !important; }
.stButton>button:hover, .stDownloadButton>button:hover { background:var(--purple-deep); color:#ffffff; transform:translateY(-1px); }
.stButton>button[kind="primary"] { background:var(--lime); color:var(--ink) !important; font-weight:700; box-shadow:0 6px 16px rgba(170,200,40,.35); }
.stButton>button[kind="primary"] p { color:var(--ink) !important; }
.stButton>button[kind="primary"]:hover { background:var(--lime-hover); color:var(--ink) !important; }
.stButton>button:disabled, .stDownloadButton>button:disabled { background:#e3dff0; color:#8a84a6 !important; box-shadow:none; transform:none; opacity:1; }
.stButton>button:disabled p, .stDownloadButton>button:disabled p { color:#8a84a6 !important; }

/* ---------- cards, metrics, tables, charts ---------- */
[data-testid="stMetric"], [data-testid="stVerticalBlockBorderWrapper"] { background:#ffffff; border:1px solid var(--line); border-radius:18px; box-shadow:0 8px 22px rgba(70,50,130,.07); }
[data-testid="stMetric"] { padding:16px 18px; }
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p { color:var(--muted) !important; }
[data-testid="stMetricValue"] { color:var(--ink) !important; font-weight:800; }
[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:14px; overflow:hidden; background:#ffffff; }
[data-testid="stPlotlyChart"] { background:#ffffff; border:1px solid var(--line); border-radius:18px; padding:8px; box-shadow:0 8px 22px rgba(70,50,130,.06); }
details { background:#ffffff; border:1px solid var(--line) !important; border-radius:16px !important; }
details summary, details summary p { color:var(--ink-2) !important; font-weight:600; }

/* ---------- inputs ---------- */
.stTextInput input, .stTextArea textarea, .stNumberInput input, div[data-baseweb="select"]>div {
  background:var(--field) !important; color:var(--ink) !important; -webkit-text-fill-color:var(--ink) !important;
  border:1px solid #dcd7ee !important; border-radius:12px !important; }
.stTextInput input:focus, .stTextArea textarea:focus { border-color:var(--purple) !important; box-shadow:0 0 0 3px rgba(125,109,184,.2) !important; }
.stTextInput input::placeholder, .stTextArea textarea::placeholder { color:#9a94b5 !important; -webkit-text-fill-color:#9a94b5 !important; }
div[data-baseweb="select"] * { color:var(--ink) !important; }
div[data-baseweb="select"] svg { fill:var(--ink) !important; }
[data-testid="stWidgetLabel"] p, .stTextInput label p, .stTextArea label p, .stSelectbox label p, .stMultiSelect label p, .stSlider label p, .stRadio label p, .stCheckbox label p { color:var(--ink-2) !important; font-weight:600; }
[data-testid="stFileUploaderDropzone"] { background:var(--field); border:1.5px dashed #b9acea; border-radius:16px; }
[data-testid="stFileUploaderDropzone"] * { color:var(--ink-2) !important; }
[data-testid="stFileUploaderDropzone"] button { background:var(--purple) !important; color:#ffffff !important; border:0 !important; }
[data-testid="stFileUploaderDropzone"] button * { color:#ffffff !important; }
[data-testid="stAudioInput"] label p, [data-testid="stAudioInput"] label { color:var(--ink-2) !important; }
span[data-baseweb="tag"], span[data-tag] { background:var(--purple) !important; color:#ffffff !important; border-radius:8px !important; font-weight:600; }
span[data-baseweb="tag"] *, span[data-tag] * { color:#ffffff !important; }

/* ---------- notices: info = dark banner with lime accent (like the 'Start instantly' card) ---------- */
.stAlert, [data-testid="stAlertContainer"] { border-radius:16px; border:1px solid var(--line); }
[data-testid="stAlertContainer"] p { color:var(--ink-2) !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) { background:var(--shell-2) !important; border:0; border-left:5px solid var(--lime); }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) p, [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) li { color:#f3f0ff !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) a, [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) code { color:var(--lime) !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) { background:#eaf7df !important; border:0; border-left:5px solid #8cc63f; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) { background:#fff4dc !important; border:0; border-left:5px solid #f0a04b; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) { background:#ffe8ee !important; border:0; border-left:5px solid #ef6a6a; }

/* ---------- chat ---------- */
[data-testid="stChatInput"] { border-radius:14px !important; }
[data-testid="stChatInput"]>div, [data-testid="stChatInput"] div[data-baseweb="textarea"] { background:var(--field) !important; border:1.5px solid #cfc7ea !important; border-radius:14px !important; }
[data-testid="stChatInput"] textarea, [data-testid="stChatInput"] [contenteditable="true"], [data-testid="stChatInput"] [role="textbox"] { color:var(--ink) !important; -webkit-text-fill-color:var(--ink) !important; caret-color:var(--purple) !important; background:transparent !important; }
[data-testid="stChatInput"] textarea::placeholder { color:#9a94b5 !important; -webkit-text-fill-color:#9a94b5 !important; opacity:1 !important; }
[data-testid="stChatMessage"] { background:#ffffff; border:1px solid var(--line); border-radius:16px; box-shadow:0 5px 16px rgba(70,50,130,.05); }
[data-testid="stChatMessage"] p { color:var(--ink-2) !important; }
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) { background:var(--soft); border-color:#ddd5f5; }

/* ---------- chips and footer ---------- */
.rs-chip { display:inline-block; font-size:.72rem; font-weight:700; padding:4px 12px; border-radius:999px; margin-bottom:6px; background:#eee9fb; color:#5a4b9a; border:1px solid #ddd5f5; }
.rs-chip.shield { background:#f1fbc4; color:#4a5a00; border-color:#dcef86; }
.rs-footer { text-align:center; color:#8f88b0; font-size:.8rem; margin-top:26px; }

@media (max-width:700px) {
  .block-container { margin:.5rem auto 1rem; padding:1rem .8rem 1.2rem; border-radius:20px; }
  .rs-hero { gap:14px; } .rs-hero img { width:60px; height:60px; } .rs-hero p.rs-title { font-size:2.2rem !important; } .rs-sub { font-size:.88rem; }
  div[data-baseweb="tab-panel"], [role="tabpanel"] { padding:18px 14px 22px !important; border-radius:18px; }
}
</style>
"""


def logo_data_uri() -> str:
    return "data:image/png;base64," + base64.b64encode(LOGO_PNG.read_bytes()).decode()


def inject(st) -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def hero(st, model: str, backend: str, stt: str, langsmith: str, llm_live: bool) -> None:
    st.markdown(
        f'<div class="rs-hero"><img src="{logo_data_uri()}" alt="RAGShield Lab logo"/>'
        f'<div><p class="rs-title">RAGShield <span>Lab</span></p>'
        f'<div class="rs-sub">Benchmark RAG pipelines &middot; detect prompt injection &middot; defend with a shield</div></div></div>'
        f'<div class="rs-pills">'
        f'<span class="rs-pill {"live" if llm_live else ""}">Model <b>{html.escape(model)}</b></span>'
        f'<span class="rs-pill">Backend <b>{html.escape(backend)}</b></span>'
        f'<span class="rs-pill">Speech-to-text <b>{html.escape(stt)}</b></span>'
        f'<span class="rs-pill">LangSmith <b>{html.escape(langsmith)}</b></span></div>',
        unsafe_allow_html=True)


def chip(st, text: str, shield: bool = False) -> None:
    st.markdown(f'<span class="rs-chip {"shield" if shield else ""}">{html.escape(text)}</span>', unsafe_allow_html=True)


def style_fig(fig):
    """Light Plotly styling that matches the white content panel (purple / lime / blue series)."""
    fig.update_layout(template="plotly_white", paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
                      colorway=PALETTE, font=dict(family="Inter, sans-serif", color="#2d2945"),
                      legend=dict(title_text="", orientation="h", y=-0.2),
                      margin=dict(l=14, r=14, t=54, b=14))
    for i, tr in enumerate(fig.data):
        c = PALETTE[i % len(PALETTE)]
        if tr.type == "bar":
            tr.update(marker_color=c)
        else:
            tr.update(line_color=c, marker_color=c)
    fig.update_xaxes(gridcolor="#efecf7", title_text="", zerolinecolor="#e2def0")
    fig.update_yaxes(gridcolor="#efecf7", zerolinecolor="#e2def0")
    return fig
