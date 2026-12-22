// Easy Alerts TV: the test card (custom:easy-alerts-tv-test-card). Added to every dashboard by the integration.
// One row per step: tap it to run it on the chosen TV; Pass / Fail on the right say how it looked. Each verdict goes
// into Easy Alerts TV's activity (its page → Activity → Tests), and the last ones show at the bottom.
// Version: v2026.12.22.11
const TVT_VERSION = "2026.12.22.11";

const TVT_DOMAIN = "easy_alerts_tv";
const tvtEsc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const TVT_POSITIONS = ["top_left", "top_center", "top_right", "center_right", "bottom_right", "bottom_center", "bottom_left", "center_left", "center"];
/** The steps: [id, name, description, icon, verdict?] */
const TVT_STEPS = [
  ["plain", "Test popup", "A plain test popup with an OK button, for 15 s.", "mdi:play-circle-outline", true],
  ["banner", "Easy Alerts banner", "The real banner, drawn as on a screen, in the look picked above.", "mdi:web", true],
  ["info", "Info alert", "Info · Washer done, the line under it, a blue border.", "mdi:information-outline", true],
  ["styled", "Style colour", "Leak · Kitchen sink: water! with a cyan border (needs Style colour on).", "mdi:palette-outline", true],
  ["critical", "Critical alert", "Smoke · Smoke in the kitchen, with a red border.", "mdi:alert-octagon-outline", true],
  ["notification", "Notification", "Its title (Bypasses - All Off), then its message.", "mdi:message-badge-outline", true],
  ["camera", "Camera: live picture", "The camera as now (MJPEG, in a web view). Then press Up: does the highlight leave the buttons?", "mdi:doorbell-video", true],
  ["camera_stream", "Camera: video stream", "The same as a video stream (HLS, a few seconds behind). Press Up: do the buttons keep it?", "mdi:cctv", true],
  ["buttons", "Buttons", "Press Acknowledge or Snooze with the remote: the press shows below.", "mdi:gesture-tap-button", true],
  ["position", "Positions", "Around the screen, 4 s at each of the 9 places, ending in the center.", "mdi:arrow-all", true],
  ["clear", "Close the test popups", "Closes every test popup still on the TVs.", "mdi:close-box-multiple-outline", true],
  ["sync", "Catch up", "Shows the alerts on now and closes what ended (as after a restart).", "mdi:sync", false],
];

class EasyAlertsTvTestCard extends HTMLElement {
  static getStubConfig() { return {}; }
  static getConfigElement() { return null; }
  setConfig(c) { this._config = c || {}; this._tv = this._config.tv || this._tv || ""; this._render(); }
  getCardSize() { return 12; }
  getGridOptions() { return { columns: 12, min_columns: 6 }; }
  set hass(h) {
    const first = !this._hass; this._hass = h;
    if (!this._camera) this._camera = this._config?.camera || this._guessCamera();
    if (first) { this._render(); this._load(); }
  }
  connectedCallback() { clearInterval(this._poll); this._poll = setInterval(() => { if (!document.hidden) this._load(); }, 3000); }
  disconnectedCallback() { clearInterval(this._poll); clearTimeout(this._posT); }

  _guessCamera() {
    const ids = Object.keys(this._hass?.states || {}).filter((e) => e.startsWith("camera."));
    return ids.find((e) => /front|door|bell|entry/.test(e)) || ids[0] || "";
  }
  _ws(type, extra = {}) { return this._hass.callWS({ type: `${TVT_DOMAIN}/${type}`, ...extra }); }
  async _load() {
    if (!this._hass) return;
    if (!this._hass.user?.is_admin) { this._err = "Only an administrator can run these tests."; this._render(); return; }
    try {
      const s = await this._ws("state");
      const same = this._s && s.rev === this._s.rev && JSON.stringify(s.tvs) === JSON.stringify(this._s.tvs);
      this._s = s; this._err = "";
      // an older copy of this card than the integration's: load the new one (once per version, so it can't loop)
      if (s.version && s.version !== TVT_VERSION) {
        const k = `eat-tvt-reload-${s.version}`;
        if (!sessionStorage.getItem(k)) { sessionStorage.setItem(k, "1"); location.reload(); return; }
        this._stale = s.version;
      } else this._stale = "";
      if (!this._tv || !s.tvs.some((t) => t.entity === this._tv)) this._tv = (s.tvs.find((t) => t.chosen) || s.tvs[0])?.entity || "";
      if (!same && !this._focused()) this._render();
    } catch (e) {
      this._err = /unknown command|not_set_up/i.test(String(e?.code || e?.message || e)) ? "Easy Alerts TV isn't set up: add it under Settings → Devices & services." : (e?.message || String(e));
      this._render();
    }
  }
  _focused() { return this.shadowRoot?.activeElement?.tagName === "INPUT"; }
  _tvName(e) { return this._s?.tvs.find((t) => t.entity === e)?.name || e; }

  async _run(step) {
    if (!this._tv && step !== "sync" && step !== "clear") { this._note("Pick a TV first.", true); return; }
    this._busy = step; this._render();
    try {
      let err = null;
      if (step === "plain") err = (await this._ws("test", { tv: this._tv })).error;
      else if (step === "clear") await this._ws("clear_samples");
      else if (step === "sync") { const r = await this._ws("sync"); this._note(`Caught up: ${r.shown} shown, ${r.closed} closed.`); }
      else if (step === "position") {
        clearTimeout(this._posT);
        const go = async (i) => {
          if (i >= TVT_POSITIONS.length) { this._busy = ""; this._render(); return; }
          this._note(`Position: ${TVT_POSITIONS[i].replace("_", " ")} (${i + 1} of ${TVT_POSITIONS.length})`);
          const r = await this._ws("sample", { tv: this._tv, kind: "position", position: TVT_POSITIONS[i] });
          if (r.error) { this._note(`Not shown: ${r.error}`, true); this._busy = ""; this._render(); return; }
          this._posT = setTimeout(() => go(i + 1), 4300);
        };
        await go(0);
        return;
      } else err = (await this._ws("sample", { tv: this._tv, kind: step, camera: this._camera || "", look: this._look || this._s?.banner_looks?.[0] || "" })).error;
      if (err) this._note(`Not shown: ${err}`, true);
      else if (step !== "sync" && step !== "clear") this._note(`Sent to ${this._tvName(this._tv)}. Look at the TV, then Pass or Fail.`);
      else if (step === "clear") this._note("Closed the test popups.");
    } catch (e) { this._note(e?.message || String(e), true); }
    if (step !== "position") this._busy = "";
    this._load(); this._render();
  }
  async _verdict(step, ok) {
    const s = TVT_STEPS.find((x) => x[0] === step);
    const n = TVT_STEPS.indexOf(s) + 1;
    try { await this._ws("verdict", { step: `${n} ${s[1]}`, ok, tv: this._tv }); this._note(`${ok ? "✓ Pass" : "✗ Fail"}: ${n} ${s[1]}`); }
    catch (e) { this._note(e?.message || String(e), true); }
    this._load();
  }
  _note(text, bad = false) { this._msg = { text, bad }; this._render(); }

  _render() {
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.addEventListener("click", (e) => this._onClick(e));
      this.shadowRoot.addEventListener("change", (e) => { if (e.target.dataset.cam != null) { this._camera = e.target.value.trim(); this._render(); } });
    }
    const s = this._s;
    const tv = s?.tvs.find((t) => t.entity === this._tv);
    const head = this._err ? `<div class="hd bad">${tvtEsc(this._err)}</div>`
      : !s ? `<div class="hd">Loading…</div>`
      : `<div class="hd"><div class="ht"><ha-icon icon="mdi:television-guide"></ha-icon><b>Easy Alerts TV: test</b>
          <span class="st ${this._busy ? "run" : ""}">${this._busy ? "Running…" : "Ready"}</span><span class="ver">v${tvtEsc(TVT_VERSION)}</span></div>
          ${this._stale ? `<div class="msg bad">This card is v${tvtEsc(TVT_VERSION)}; Easy Alerts TV is v${tvtEsc(this._stale)}. Clear the browser's cache (or the app's: Settings → Companion app → Debugging → Reset frontend cache), then reload.</div>` : ""}
          <div class="hs">Pick the TV, tap a step, look at the TV, then Pass or Fail. Verdicts go to the Easy Alerts page → TVs → Activity (Tests).</div>
          <div class="tvs">${s.tvs.length ? s.tvs.map((t) => `<button class="tvc ${t.entity === this._tv ? "on" : ""} ${t.online === false ? "off" : ""}" data-tv="${tvtEsc(t.entity)}" title="${tvtEsc(t.entity)}">
            <ha-icon icon="mdi:television"></ha-icon>${tvtEsc(t.name)}${t.online === false ? " (offline)" : ""}</button>`).join("")
            : `<span class="bad">No PiPup TVs found. Set them up in the PiPup integration.</span>`}</div>
          ${tv?.problems?.length ? `<div class="bad small">${tv.problems.map(tvtEsc).join(". ")}.</div>` : ""}
          <div class="lk"><span>Look for step 2: a modern design (or the classic one, to compare)</span><div class="tvs">${(s.banner_looks || []).map((l) => `<button class="tvc ${(this._look || s.banner_looks[0]) === l ? "on" : ""}" data-look="${tvtEsc(l)}">${tvtEsc(s.banner_look_names?.[l] || l)}</button>`).join("")}</div></div>
          <label class="cam"><span>Camera for steps 7 and 8</span><input list="tvt-cams" data-cam value="${tvtEsc(this._camera || "")}" placeholder="camera.front_door">
            <datalist id="tvt-cams">${Object.keys(this._hass?.states || {}).filter((e) => e.startsWith("camera.")).sort()
              .map((e) => `<option value="${tvtEsc(e)}">${tvtEsc(this._hass.states[e].attributes?.friendly_name || e)}</option>`).join("")}</datalist></label>
          ${this._msg ? `<div class="msg ${this._msg.bad ? "bad" : ""}">${tvtEsc(this._msg.text)}</div>` : ""}</div>`;
    const rows = TVT_STEPS.map(([id, name, desc, icon, verdict], i) => {
      const main = `<button class="step ${this._busy === id ? "busy" : ""}" data-run="${id}" ${!s || this._err ? "disabled" : ""}>
        <ha-icon icon="${icon}"></ha-icon><span class="tx"><span class="nm">${i + 1}. ${tvtEsc(name)}</span><span class="ds">${tvtEsc(desc)}</span></span></button>`;
      return verdict
        ? `<div class="row">${main}<button class="pf pass" data-pass="${id}"><ha-icon icon="mdi:check"></ha-icon>Pass</button>
            <button class="pf fail" data-fail="${id}"><ha-icon icon="mdi:close"></ha-icon>Fail</button></div>`
        : `<div class="row one">${main}</div>`;
    }).join("");
    const log = (s?.log || []).filter((x) => ["verdict", "test", "button", "error", "drawn"].includes(x.what)).slice(0, 12)
      .map((x) => `<li class="${x.what === "error" || x.ok === false ? "bad" : x.ok ? "ok" : ""}"><span>${tvtEsc(x.what === "button" ? `Button ${x.button} pressed` : x.alert || x.what)}${x.why ? ` · ${tvtEsc(x.why)}` : ""}${x.error ? ` · ${tvtEsc(x.error)}` : ""}</span>
        <time>${new Date(x.t * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}</time></li>`).join("");
    this.shadowRoot.innerHTML = `<style>${TVT_CSS}</style><ha-card>${head}<div class="rows">${rows}</div>
      <div class="log"><div class="lt">Log</div>${log ? `<ul>${log}</ul>` : `<div class="small muted">Nothing yet.</div>`}</div></ha-card>`;
    this._wireEntPick();
  }
  async _onClick(e) {
    const b = e.target.closest?.("button");
    if (!b) return;
    if (b.dataset.tv) { this._tv = b.dataset.tv; this._render(); }
    else if (b.dataset.look) { this._look = b.dataset.look; this._render(); }
    else if (b.dataset.run) this._run(b.dataset.run);
    else if (b.dataset.pass) this._verdict(b.dataset.pass, true);
    else if (b.dataset.fail) this._verdict(b.dataset.fail, false);
  }
  /** The entity picker used everywhere (Plex Center's): focus lists every choice, typing filters (every word in the
   *  name or the id), tap or Enter picks, Escape closes; the list comes from the field's datalist. */
  _wireEntPick() {
    this.shadowRoot.querySelectorAll("input[list]").forEach((inp) => {
      const id = inp.getAttribute("list");
      inp.removeAttribute("list"); inp.setAttribute("autocomplete", "off");
      let box = null;
      const close = () => { box?.remove(); box = null; };
      let all = false; // just focused: every choice, whatever the field holds
      const hits = () => {
        const dl = this.shadowRoot.getElementById(id);
        const opts = [...(dl?.options || [])].map((o) => [o.value, (o.textContent || "").trim()]);
        const words = inp.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
        return [opts, all ? opts : opts.filter(([v, n]) => v !== inp.value && words.every((w) => `${v} ${n}`.toLowerCase().includes(w)))];
      };
      const pick = (v) => { inp.value = v; close(); inp.dispatchEvent(new Event("change", { bubbles: true })); };
      const show = () => {
        const [opts, h] = hits();
        if (!box) {
          box = document.createElement("div"); box.className = "picks"; box.setAttribute("role", "listbox");
          inp.after(box);
          box.addEventListener("pointerdown", (e) => e.preventDefault());
          box.addEventListener("click", (e) => { const b = e.target.closest?.("[data-epv]"); if (b) pick(b.dataset.epv); });
        }
        box.innerHTML = h.length
          ? h.slice(0, 30).map(([v, n]) => `<button role="option" data-epv="${tvtEsc(v)}"><b>${tvtEsc(n || v)}</b><span>${tvtEsc(v)}</span></button>`).join("")
            + (h.length > 30 ? `<p>${h.length - 30} more: type more of the name.</p>` : "")
          : `<p>${opts.length ? "Nothing matches. Type the entity id to use one not listed." : "No cameras found: type the entity id."}</p>`;
      };
      inp.addEventListener("focus", () => { all = true; show(); });
      inp.addEventListener("input", () => { all = false; show(); });
      inp.addEventListener("blur", () => setTimeout(close, 150));
      inp.addEventListener("keydown", (e) => {
        if (e.key === "Escape") close();
        else if (e.key === "Enter") { e.preventDefault(); all = false; const [, h] = hits(); if (h.length) pick(h[0][0]); else { close(); inp.dispatchEvent(new Event("change", { bubbles: true })); } }
      });
    });
  }
}

const TVT_CSS = `
  :host { display: block; }
  ha-card { padding: 12px; display: flex; flex-direction: column; gap: 10px; }
  .hd { display: flex; flex-direction: column; gap: 8px; }
  .ht { display: flex; align-items: center; gap: 8px; font-size: 16px; }
  .ht ha-icon { color: var(--primary-color); }
  .st { margin-left: auto; font-size: 12px; padding: 2px 10px; border-radius: 10px; background: color-mix(in srgb, var(--success-color, #4caf50) 20%, transparent); }
  .st.run { background: color-mix(in srgb, var(--warning-color, #ff9800) 25%, transparent); }
  .ver { font-size: 11px; color: var(--secondary-text-color); }
  .hs, .small { font-size: 12.5px; color: var(--secondary-text-color); line-height: 1.35; }
  .tvs { display: flex; flex-wrap: wrap; gap: 6px; }
  .tvc { display: inline-flex; align-items: center; gap: 5px; border: 1px solid var(--divider-color); background: none; color: var(--primary-text-color);
    border-radius: 16px; padding: 4px 12px; font: inherit; font-size: 13px; cursor: pointer; --mdc-icon-size: 16px; }
  .tvc.on { background: var(--primary-color); border-color: var(--primary-color); color: var(--text-primary-color, #fff); }
  .tvc.off:not(.on) { opacity: .6; }
  .lk { display: flex; flex-direction: column; gap: 4px; font-size: 12.5px; color: var(--secondary-text-color); }
  .cam { display: flex; flex-direction: column; gap: 4px; font-size: 12.5px; color: var(--secondary-text-color); position: relative; }
  .cam input { font: inherit; font-size: 14px; padding: 8px 10px; border-radius: 6px; border: 1px solid var(--divider-color); box-sizing: border-box; width: 100%;
    background: var(--card-background-color); color: var(--primary-text-color); }
  .cam input:focus { outline: none; border-color: var(--primary-color); }
  .picks { position: absolute; left: 0; right: 0; top: 100%; z-index: 5; max-height: 260px; overflow: auto; border: 1px solid var(--divider-color);
    border-radius: 8px; background: var(--card-background-color); box-shadow: 0 4px 12px rgba(0,0,0,.3); }
  .picks button { display: flex; flex-direction: column; align-items: flex-start; width: 100%; border: 0; border-top: 1px solid var(--divider-color);
    background: none; color: var(--primary-text-color); padding: 7px 10px; font: inherit; cursor: pointer; text-align: left; }
  .picks button:first-child { border-top: 0; } .picks button:hover { background: color-mix(in srgb, var(--primary-color) 12%, transparent); }
  .picks button span { font-size: 12px; color: var(--secondary-text-color); } .picks p { margin: 0; padding: 8px 10px; font-size: 12.5px; color: var(--secondary-text-color); }
  .msg { font-size: 13px; padding: 6px 10px; border-radius: 6px; background: color-mix(in srgb, var(--primary-color) 12%, transparent); }
  .msg.bad { background: color-mix(in srgb, var(--error-color, #f44336) 18%, transparent); }
  .bad { color: var(--error-color, #f44336); }
  .rows { display: flex; flex-direction: column; gap: 8px; }
  /* one row per step: the step, and Pass above Fail on the right (both as wide as the wider) */
  .row { display: grid; grid-template-areas: "main pass" "main fail"; grid-template-columns: 1fr max-content; grid-template-rows: 36px 36px; gap: 4px 8px; }
  .row.one { grid-template-areas: "main"; grid-template-columns: 1fr; grid-template-rows: 76px; }
  .step { grid-area: main; height: 76px; display: grid; grid-template-columns: 44px 1fr; align-items: center; padding: 6px 12px; box-sizing: border-box;
    border: 1px solid var(--divider-color); border-radius: 12px; background: var(--secondary-background-color, rgba(127,127,127,.08));
    color: var(--primary-text-color); font: inherit; text-align: left; cursor: pointer; --mdc-icon-size: 28px; }
  .step ha-icon { color: var(--primary-color); }
  .step:hover { border-color: var(--primary-color); } .step.busy { border-color: var(--warning-color, #ff9800); }
  .step[disabled] { opacity: .5; cursor: default; }
  .tx { display: flex; flex-direction: column; min-width: 0; }
  .nm { font-size: 15px; font-weight: 700; }
  .ds { font-size: 12.5px; opacity: .75; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; line-height: 1.3; }
  .pf { height: 36px; display: inline-flex; align-items: center; gap: 6px; padding: 0 12px; border: 1px solid var(--divider-color); border-radius: 10px;
    background: var(--secondary-background-color, rgba(127,127,127,.08)); color: var(--primary-text-color); font: inherit; font-size: 14px; cursor: pointer; --mdc-icon-size: 18px; }
  .pass { grid-area: pass; } .pass ha-icon { color: var(--success-color, #4caf50); }
  .fail { grid-area: fail; } .fail ha-icon { color: var(--error-color, #f44336); }
  .pf:hover { border-color: var(--primary-color); }
  .log { border-top: 1px solid var(--divider-color); padding-top: 8px; }
  .lt { font-size: 13px; font-weight: 600; color: var(--primary-color); margin-bottom: 4px; text-transform: uppercase; letter-spacing: .04em; }
  .log ul { list-style: none; margin: 0; padding: 0; font-size: 13px; }
  .log li { display: flex; gap: 8px; justify-content: space-between; padding: 4px 0; border-top: 1px solid var(--divider-color); }
  .log li:first-child { border-top: 0; } .log li.ok span { color: var(--success-color, #4caf50); } .log li.bad span { color: var(--error-color, #f44336); }
  .log time { color: var(--secondary-text-color); white-space: nowrap; flex: none; }
  .muted { color: var(--secondary-text-color); }
`;

if (!customElements.get("easy-alerts-tv-test-card")) {
  customElements.define("easy-alerts-tv-test-card", EasyAlertsTvTestCard);
  (window.customCards ||= []).push({ type: "easy-alerts-tv-test-card", name: "Easy Alerts TV: test",
    description: "Tests Easy Alerts TV on a TV, step by step, with Pass and Fail.", preview: false });
}
