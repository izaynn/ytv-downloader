import streamlit as st
import os
import threading
from yt_dlp import YoutubeDL

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="YT Downloader",
    page_icon="🎬",
    layout="centered",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=DM+Mono:wght@400;500&display=swap');

/* ── Root palette ── */
:root {
    --bg:       #0d0d0d;
    --surface:  #161616;
    --border:   #2a2a2a;
    --accent:   #e8ff47;
    --accent2:  #ff4747;
    --text:     #f0f0f0;
    --muted:    #666;
    --radius:   4px;
}

/* ── Global reset ── */
html, body, [data-testid="stAppViewContainer"] {
    background: var(--bg) !important;
    color: var(--text) !important;
    font-family: 'DM Mono', monospace !important;
}

[data-testid="stSidebar"] { display: none; }
[data-testid="stHeader"]  { background: transparent !important; }

/* ── Hero title ── */
.hero {
    text-align: center;
    padding: 2.5rem 0 1.5rem;
}
.hero h1 {
    font-family: 'Bebas Neue', sans-serif !important;
    font-size: clamp(3rem, 8vw, 6rem) !important;
    letter-spacing: 0.08em;
    color: var(--accent) !important;
    line-height: 1;
    margin: 0;
}
.hero p {
    color: var(--muted);
    font-size: 0.78rem;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    margin-top: 0.4rem;
}

/* ── Card ── */
.card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 1.8rem 2rem;
    margin-bottom: 1.2rem;
}
.card-label {
    font-size: 0.65rem;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 0.6rem;
}

/* ── Streamlit widget overrides ── */
[data-testid="stTextInput"] input,
[data-testid="stTextInput"] textarea {
    background: #0d0d0d !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius) !important;
    color: var(--text) !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.88rem !important;
}
[data-testid="stTextInput"] input:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px rgba(232,255,71,0.15) !important;
}

[data-testid="stSelectbox"] > div > div {
    background: #0d0d0d !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius) !important;
    color: var(--text) !important;
    font-family: 'DM Mono', monospace !important;
}

/* ── Primary button ── */
[data-testid="stButton"] > button[kind="primary"],
[data-testid="stButton"] > button {
    background: var(--accent) !important;
    color: #0d0d0d !important;
    border: none !important;
    border-radius: var(--radius) !important;
    font-family: 'Bebas Neue', sans-serif !important;
    font-size: 1.1rem !important;
    letter-spacing: 0.12em !important;
    padding: 0.6rem 2rem !important;
    width: 100% !important;
    transition: opacity 0.15s, transform 0.15s !important;
}
[data-testid="stButton"] > button:hover {
    opacity: 0.88 !important;
    transform: translateY(-1px) !important;
}
[data-testid="stButton"] > button:disabled {
    background: var(--border) !important;
    color: var(--muted) !important;
}

/* ── Progress / status ── */
[data-testid="stProgress"] > div > div {
    background: var(--accent) !important;
    border-radius: 2px !important;
}
[data-testid="stProgress"] {
    background: var(--border) !important;
    border-radius: 2px !important;
}

.stSuccess, [data-testid="stSuccess"] {
    background: rgba(232,255,71,0.08) !important;
    border-left: 3px solid var(--accent) !important;
    border-radius: var(--radius) !important;
    color: var(--accent) !important;
}
.stError, [data-testid="stError"] {
    background: rgba(255,71,71,0.08) !important;
    border-left: 3px solid var(--accent2) !important;
    border-radius: var(--radius) !important;
    color: var(--accent2) !important;
}
.stInfo, [data-testid="stInfo"] {
    background: rgba(255,255,255,0.04) !important;
    border-left: 3px solid var(--border) !important;
    border-radius: var(--radius) !important;
    color: var(--muted) !important;
}

/* ── Radio buttons (quality selector) ── */
[data-testid="stRadio"] label {
    font-family: 'DM Mono', monospace !important;
    font-size: 0.85rem !important;
    color: var(--text) !important;
}
[data-testid="stRadio"] [data-testid="stMarkdownContainer"] p {
    font-family: 'DM Mono', monospace !important;
}

/* ── Divider ── */
hr { border-color: var(--border) !important; }

/* ── Log box ── */
.log-box {
    background: #0a0a0a;
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 1rem 1.2rem;
    font-size: 0.75rem;
    color: var(--muted);
    max-height: 180px;
    overflow-y: auto;
    line-height: 1.7;
}
.log-box .ok  { color: var(--accent); }
.log-box .err { color: var(--accent2); }
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
for key, default in {
    "log_lines": [],
    "progress": 0.0,
    "downloading": False,
    "status": None,   # "success" | "error" | None
    "status_msg": "",
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ── Progress hook (runs in download thread) ───────────────────────────────────
def make_progress_hook():
    def hook(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            downloaded = d.get("downloaded_bytes", 0)
            if total:
                st.session_state.progress = min(downloaded / total, 1.0)
            speed = d.get("_speed_str", "")
            eta   = d.get("_eta_str", "")
            pct   = d.get("_percent_str", "").strip()
            st.session_state.log_lines.append(
                f"<span class='ok'>↓</span> {pct} — {speed} — ETA {eta}"
            )
        elif d["status"] == "finished":
            st.session_state.log_lines.append(
                "<span class='ok'>✔ Merging streams…</span>"
            )
    return hook

# ── Core download function ────────────────────────────────────────────────────
def run_download(url: str, quality: str, output_path: str):
    st.session_state.downloading = True
    st.session_state.log_lines   = []
    st.session_state.progress    = 0.0
    st.session_state.status      = None

    if quality == "1080p":
        fmt = "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]"
    elif quality == "720p":
        fmt = "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]"
    elif quality == "480p":
        fmt = "bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[height<=480][ext=mp4]"
    else:
        fmt = "bestvideo+bestaudio/best"

    os.makedirs(output_path, exist_ok=True)

    ydl_opts = {
        "format": fmt,
        "outtmpl": os.path.join(output_path, "%(title)s.%(ext)s"),
        "merge_output_format": "mp4",
        "progress_hooks": [make_progress_hook()],
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with YoutubeDL(ydl_opts) as ydl: # type: ignore
            ydl.download([url])
        st.session_state.progress   = 1.0
        st.session_state.status     = "success"
        st.session_state.status_msg = f"Saved to: {os.path.abspath(output_path)}"
        st.session_state.log_lines.append("<span class='ok'>✔ Download complete!</span>")
    except Exception as exc:
        st.session_state.status     = "error"
        st.session_state.status_msg = str(exc)
        st.session_state.log_lines.append(f"<span class='err'>✖ {exc}</span>")
    finally:
        st.session_state.downloading = False

# ── UI ────────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <h1>YT DOWNLOADER</h1>
  <p>yt-dlp powered · mp4 output · no fuss</p>
</div>
""", unsafe_allow_html=True)

# URL input
st.markdown('<div class="card"><div class="card-label">Video URL</div>', unsafe_allow_html=True)
url = st.text_input("", placeholder="https://www.youtube.com/watch?v=...", label_visibility="collapsed")
st.markdown('</div>', unsafe_allow_html=True)

# Quality + path
col1, col2 = st.columns([1, 2])
with col1:
    st.markdown('<div class="card"><div class="card-label">Quality</div>', unsafe_allow_html=True)
    quality = st.radio("", ["1080p", "720p", "480p", "Best available"], label_visibility="collapsed")
    st.markdown('</div>', unsafe_allow_html=True)
with col2:
    st.markdown('<div class="card"><div class="card-label">Save Location</div>', unsafe_allow_html=True)
    output_path = st.text_input(" ", value="./downloads", label_visibility="collapsed")
    st.markdown('</div>', unsafe_allow_html=True)

# Download button
btn_disabled = st.session_state.downloading or not url.strip()
if st.button("⬇  DOWNLOAD", disabled=btn_disabled, use_container_width=True):
    q = quality if quality != "Best available" else "best"
    thread = threading.Thread(target=run_download, args=(url.strip(), q, output_path.strip()), daemon=True)
    thread.start()
    st.rerun()

# Progress bar (only while downloading or just finished)
if st.session_state.downloading or st.session_state.progress > 0:
    st.progress(st.session_state.progress)

# Status messages
if st.session_state.status == "success":
    st.success(f"✔ Download complete! {st.session_state.status_msg}")
elif st.session_state.status == "error":
    st.error(f"✖ Error: {st.session_state.status_msg}")
elif st.session_state.downloading:
    st.info("Downloading… keep this tab open.")

# Log
if st.session_state.log_lines:
    log_html = "<br>".join(st.session_state.log_lines[-30:])  # last 30 lines
    st.markdown(f'<div class="log-box">{log_html}</div>', unsafe_allow_html=True)

# Auto-refresh while downloading
if st.session_state.downloading:
    import time
    time.sleep(0.8)
    st.rerun()