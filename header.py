import base64, json, math
from pathlib import Path
try:
    import embedded_assets as E
except ImportError:  # file not uploaded: fall back to assets/ folder only
    E = None
import streamlit as st

A = Path(__file__).parent / "assets"

def uri(data, mime):
    return f"data:{mime};base64,{base64.b64encode(data).decode()}"

# Simplified Karnataka outline (lon, lat), used only if assets/karnataka.geojson is absent.
OUTLINE = [(74.1,15.7),(74.3,16.2),(74.9,16.5),(75.3,17.0),(75.9,17.4),(76.4,17.9),(76.8,18.2),(77.4,18.45),
           (77.9,18.1),(77.6,17.5),(77.3,17.0),(77.5,16.5),(77.3,16.1),(77.6,15.7),(77.2,15.2),(77.0,14.8),
           (77.5,14.5),(77.8,14.1),(78.2,13.9),(78.5,13.6),(78.4,13.2),(78.0,12.8),(77.9,12.3),(77.6,11.9),
           (77.3,11.7),(76.7,11.6),(76.4,11.9),(76.0,11.9),(75.8,12.1),(75.55,12.4),(75.2,12.4),(74.85,12.8),
           (74.7,13.5),(74.65,14.0),(74.4,14.6),(74.1,14.9),(74.1,15.3)]

def karnataka_map():
    """Yellow-over-red silhouette drawn from a real boundary file (lon/lat)."""
    f = A / "karnataka.geojson"
    rings = [OUTLINE]
    if f.exists():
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
        if f.exists():
            return uri(f.read_bytes(), mime)
        if E is None:
            return None
        return f"data:{mime};base64,{E.LOGO if mime == 'image/png' else E.HERO}"
    logo = img("karnataka_logo.png", "image/png")
    hero = img("vidhana_soudha.jpg", "image/jpeg")
    m = karnataka_map()
    right = f'<img src="{m}" alt="Karnataka map">'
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
