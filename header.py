import base64, json, math
from pathlib import Path
import streamlit as st

A = Path(__file__).parent / "assets"

def uri(data, mime):
    return f"data:{mime};base64,{base64.b64encode(data).decode()}"

def karnataka_map():
    """Yellow-over-red silhouette drawn from a real boundary file (lon/lat)."""
    f = A / "karnataka.geojson"
    if not f.exists():
        return None
    rings = []
    for ft in json.loads(f.read_text(encoding="utf-8"))["features"]:
        g = ft["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        rings += [p[0] for p in polys]
    k = math.cos(math.radians(15))
    pts = [[(c[0] * k, -c[1]) for c in r] for r in rings]
    xs = [x for r in pts for x, _ in r]
    ys = [y for r in pts for _, y in r]
    s = 1000 / (max(ys) - min(ys))
    w = (max(xs) - min(xs)) * s
    d = "".join("M" + "L".join(f"{(x-min(xs))*s:.1f},{(y-min(ys))*s:.1f}" for x, y in r) + "Z" for r in pts)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} 1000">'
           f'<clipPath id="low"><rect y="500" width="{w:.0f}" height="500"/></clipPath>'
           f'<path d="{d}" fill="#FFCD00" stroke="#FFCD00"/>'
           f'<path d="{d}" fill="#D62828" stroke="#D62828" clip-path="url(#low)"/></svg>')
    return uri(svg.encode(), "image/svg+xml")

def render_header():
    def img(name, mime):
        f = A / name
        return uri(f.read_bytes(), mime) if f.exists() else None
    logo = img("karnataka_logo.png", "image/png")
    hero = img("vidhana_soudha.jpg", "image/jpeg")
    m = karnataka_map()
    right = f'<img src="{m}" alt="Karnataka map">' if m else "<small>Map file missing</small>"
    css = ("<style>.mh{display:flex;align-items:center;justify-content:space-between;gap:12px;"
           "padding:16px;border-radius:14px;border-bottom:4px solid #D6B56D;"
           "background:linear-gradient(120deg,#102D25,#173D32)}"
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
