"""Finds a photo: local file in assets/ -> URL in assets/photos.json -> Wikipedia/Wikimedia Commons (online)."""
import json
import requests
import streamlit as st
import base64
from header import A, E

UA = {"User-Agent": "MPLADS-Intelligence/1.0 (academic project)"}


@st.cache_data(ttl=86400, show_spinner=False)
def wiki_portrait(title):
    """Lead image of a Wikipedia article (used for the three leaders)."""
    try:
        r = requests.get("https://en.wikipedia.org/api/rest_v1/page/summary/" + title, headers=UA, timeout=10).json()
        return (r.get("originalimage") or r.get("thumbnail") or {}).get("source"), "Wikipedia: " + title.replace("_", " ")
    except Exception:
        return None, ""


@st.cache_data(ttl=86400, show_spinner=False)
def commons_search(query):
    """First JPEG result on Wikimedia Commons for a search phrase."""
    try:
        r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, timeout=10, params={
            "action": "query", "generator": "search", "gsrsearch": query + " filetype:bitmap",
            "gsrnamespace": 6, "gsrlimit": 8, "prop": "imageinfo", "iiprop": "url|mime", "iiurlwidth": 900, "format": "json"})
        pages = sorted(r.json().get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
        for p in pages:
            i = p.get("imageinfo", [{}])[0]
            if i.get("mime") == "image/jpeg" and i.get("thumburl"):
                return i["thumburl"], "Wikimedia Commons: " + p["title"][5:]
    except Exception:
        pass
    return None, ""


def show(container, key, label, wiki=None, query=None):
    """Show one photo in `container` (st or a column). Never crashes; says clearly when a photo is missing."""
    local = next(iter(A.glob(key + ".*")), None)
    if local and local.suffix != ".json":
        container.image(str(local), caption=label)
        return
    if E is not None and key in getattr(E, "IMG", {}):
        container.image(base64.b64decode(E.IMG[key]), caption=label)
        return
    try:
        url = json.loads((A / "photos.json").read_text()).get(key) or None
    except Exception:
        url = None
    src = f"Image: {label}"
    if not url:
        url, src = wiki_portrait(wiki) if wiki else commons_search(query)
    if url:
        container.image(url, caption=f"{label}  |  {src}")
    else:
        container.warning(f"{label}: photo could not be loaded. Upload assets/{key}.jpg")

