"""Easy Alerts' own banner on a TV: a small page that draws it with Easy Alerts' card code (the same drawing as on a
screen: the style's look, design and animation), opened by PiPup as a see-through web popup.

The TV has no login: each page has its own unguessable link (a token), which works for BANNER_TTL. The page loads
only public files: Easy Alerts' card (served to every dashboard without a login), Home Assistant's icons and fonts.
It reports back once it has drawn the banner, so the activity says whether the TV got that far."""

from __future__ import annotations

import html
import json
import secrets
import time
from typing import Any

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .const import BANNER_TTL, BANNER_URL, DOMAIN, EASY_ALERTS_CARD, VERSION

PAGES_KEPT = 300


class Pages:
    def __init__(self) -> None:
        self.pages: dict[str, dict[str, Any]] = {}

    def add(self, banner: dict[str, Any], style_def: dict[str, Any], pid: str, name: str) -> str:
        now = time.time()
        for t in [t for t, p in self.pages.items() if p["exp"] < now]:
            self.pages.pop(t, None)
        while len(self.pages) >= PAGES_KEPT:
            self.pages.pop(next(iter(self.pages)))
        tok = secrets.token_urlsafe(18)
        self.pages[tok] = {"banner": banner, "def": style_def, "pid": pid, "name": name, "exp": now + BANNER_TTL, "seen": 0}
        return tok

    def get(self, tok: str) -> dict[str, Any] | None:
        p = self.pages.get(tok)
        return p if p and p["exp"] >= time.time() else None


def page_html(p: dict[str, Any]) -> str:
    data = json.dumps({"banner": p["banner"], "def": p["def"]}).replace("</", "<\\/")
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(p["name"])}</title>
<style>
  @font-face {{ font-family: Roboto; font-weight: 400; src: url(/static/fonts/roboto/Roboto-Regular.woff2) format("woff2"); }}
  @font-face {{ font-family: Roboto; font-weight: 500; src: url(/static/fonts/roboto/Roboto-Medium.woff2) format("woff2"); }}
  @font-face {{ font-family: Roboto; font-weight: 700; src: url(/static/fonts/roboto/Roboto-Bold.woff2) format("woff2"); }}
  html, body {{ background: transparent !important; margin: 0; padding: 0; overflow: hidden; }}
  body {{ font-family: Roboto, "Noto Sans", sans-serif; color: #fff; -webkit-font-smoothing: antialiased;
    --primary-text-color: #fff; --secondary-text-color: #cfd8dc; --card-background-color: #1c2333; --primary-color: #03a9f4; }}
  #slot {{ display: flex; align-items: center; justify-content: center; width: 100vw; height: 100vh; box-sizing: border-box; padding: 6px; }}
  #slot .eac-ov-toast, #slot .ead {{ max-width: 100%; width: 100%; pointer-events: none; }}
  #fallback {{ display: none; background: rgba(20,22,28,.92); border: 2px solid #2196f3; border-radius: 12px; padding: 12px 16px; font-size: 22px; }}
</style></head><body><div id="slot"></div><div id="fallback"></div>
<script>
// Home Assistant's own icons (the frontend's icon files: public), as <ha-icon> draws them on a screen
(() => {{
  let meta = null; const parts = {{}};
  const getMeta = () => meta ||= fetch("/static/mdi/iconMetadata.json").then((r) => r.json());
  async function path(name) {{
    const m = await getMeta();
    let file = m.parts[0].file;
    for (const p of m.parts) if (p.start && name >= p.start) file = p.file;
    parts[file] ||= fetch(`/static/mdi/${{file}}.json`).then((r) => r.json());
    return (await parts[file])[name] || "";
  }}
  customElements.define("ha-icon", class extends HTMLElement {{
    static get observedAttributes() {{ return ["icon"]; }}
    connectedCallback() {{ this.draw(); }} attributeChangedCallback() {{ this.draw(); }}
    set icon(v) {{ this.setAttribute("icon", v); }} get icon() {{ return this.getAttribute("icon"); }}
    async draw() {{
      const i = String(this.getAttribute("icon") || ""); const name = i.replace(/^mdi:/, "");
      this.style.display = "inline-flex"; this.style.width = this.style.height = "var(--mdc-icon-size, 24px)";
      const d = name ? await path(name).catch(() => "") : "";
      this.innerHTML = d ? `<svg viewBox="0 0 24 24" width="100%" height="100%"><path fill="currentColor" d="${{d}}"/></svg>` : "";
    }}
  }});
}})();
// Easy Alerts' card takes its base class from Home Assistant's frontend, which isn't on this page: a stand-in (the
// banner is drawn without it; the card itself is never shown here)
if (!customElements.get("ha-card")) {{
  class Base extends HTMLElement {{}}
  Base.prototype.html = (strings, ...values) => ({{ strings, values }});
  customElements.define("ha-card", class extends Base {{}});
}}
const DATA = {data};
const report = (ok, why) => fetch(location.pathname, {{ method: "POST", headers: {{ "Content-Type": "application/json" }},
  body: JSON.stringify({{ ok, why: String(why || "").slice(0, 300) }}) }}).catch(() => {{}});
function fallback(err) {{
  const f = document.getElementById("fallback"); const b = DATA.banner;
  f.textContent = [b.badge, b.message, b.title].filter(Boolean).join(" · "); f.style.display = "block";
  report(false, err);
}}
(async () => {{
  try {{
    await import("{EASY_ALERTS_CARD}?v={VERSION}");
    const sh = globalThis.__easyAlertShared;
    if (!sh?.bannerElement) throw new Error("Easy Alerts' card has no bannerElement");
    await sh.loadDesigns?.().catch(() => {{}});
    const css = document.createElement("style"); css.textContent = sh.bannerCss(); document.head.appendChild(css);
    const d = {{ ...(Object.keys(DATA.def || {{}}).length ? sh.styleBanner(DATA.def) : {{}}), ...DATA.banner }};
    document.getElementById("slot").replaceChildren(sh.bannerElement(d, null));
    // what was really drawn: a modern design (an .ead banner) or a classic one (when the designs didn't load)
    const modern = !!document.querySelector("#slot .ead");
    report(true, modern ? `modern design ${{d.design}}` : d.design ? `classic look: the design ${{d.design}} didn't load on this TV` : `classic look ${{d.theme || "info"}}`);
  }} catch (e) {{ fallback(e?.message || e); }}
}})();
window.addEventListener("error", (e) => report(false, e.message));
</script></body></html>"""


class BannerView(HomeAssistantView):
    """GET /api/easy_alerts_tv/banner/<token>: the page. POST: the page drew it (or couldn't)."""

    url = BANNER_URL + "/{token}"
    name = f"api:{DOMAIN}:banner"
    requires_auth = False

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass

    def _pages(self) -> Pages | None:
        b = self.hass.data.get(DOMAIN)
        return getattr(b, "pages", None)

    async def get(self, request: web.Request, token: str) -> web.Response:
        pages = self._pages()
        p = pages.get(token) if pages else None
        if p is None:
            return web.Response(status=404, text="This banner's link has expired.")
        return web.Response(text=page_html(p), content_type="text/html", headers={"Cache-Control": "no-store"})

    async def post(self, request: web.Request, token: str) -> web.Response:
        pages = self._pages()
        p = pages.get(token) if pages else None
        if p is None:
            return web.Response(status=404)
        try:
            body = await request.json()
        except ValueError:
            body = {}
        if not p["seen"]:
            p["seen"] = time.time()
            b = self.hass.data.get(DOMAIN)
            ok = bool(body.get("ok"))
            b.note("drawn" if ok else "error", alert=p["name"],
                   why=("the TV drew the banner: " if ok else "the TV couldn't draw the banner: ") + str(body.get("why") or "")[:200])
        return web.Response(status=204)
