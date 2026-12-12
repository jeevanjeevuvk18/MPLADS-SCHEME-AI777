import base64
from pathlib import Path
try:
    import embedded_assets as E
except ImportError:  # file not uploaded: fall back to assets/ folder only
    E = None
import streamlit as st

A = Path(__file__).parent / "assets"

def uri(data, mime):
    return f"data:{mime};base64,{base64.b64encode(data).decode()}"

def karnataka_map():
    """Karnataka silhouette traced from the reference map: yellow over red (state-flag colours)."""
    f = A / "karnataka_map.svg"
    if f.exists():
        return uri(f.read_bytes(), "image/svg+xml")
    return uri(E.MAP_SVG.encode(), "image/svg+xml") if E else None

def render_header():
    def img(name, mime):
        f = A / name
        if f.exists():
            return uri(f.read_bytes(), mime)
        if E is None:
            return None
        return f"data:{mime};base64,{E.LOGO if mime == 'image/png' else E.HERO}"
    logo = img("karnataka_logo.png", "image/png")
    hero = img("vidhana_soudha.jpg", "image/jpeg")
    m = karnataka_map()
    right = f'<img src="{m}" alt="Karnataka map">' if m else ""
    grad = "linear-gradient(120deg,rgba(16,45,37,.93),rgba(23,61,50,.78))"
    bg = f"{grad},url({hero}) center/cover" if hero else grad
    page_bg = (".stApp{background:linear-gradient(rgba(247,245,238,.93),rgba(247,245,238,.93)),"
               f"url({hero}) fixed center/cover}}") if hero else ""
    css = ("<style>.mh{display:flex;align-items:center;justify-content:space-between;gap:12px;"
           "padding:16px;border-radius:14px;border-bottom:4px solid #D6B56D;background:" + bg + "}"
           + page_bg +
           ".mh img{height:clamp(56px,10vw,110px)}.mh .t{text-align:center;flex:1;color:#F7F5EE}"
           ".mh .n{font:700 clamp(20px,3.6vw,42px) Georgia,serif;color:#D6B56D}"
           ".mh .l{background:#fff;border-radius:50%;padding:4px}"
           ".mv{width:100%;border-radius:14px;margin-top:12px}</style>")
    lg = f'<img class="l" src="{logo}" alt="Karnataka emblem">' if logo else "<small>Add assets/karnataka_logo.png</small>"
    hv = f'<img class="mv" src="{hero}" alt="Vidhana Soudha">' if hero else ""
    html = (f'<div class="mh">{lg}'
            '<div class="t"><div class="n">MPLADS INTELLIGENCE</div>'
            '<div>Karnataka AI-Powered Development &amp; Project Monitoring System</div>'
            '<small>Academic project. Not an official government website.</small></div>'
            f'{right}</div>{hv}')
    st.markdown(css + html, unsafe_allow_html=True)
