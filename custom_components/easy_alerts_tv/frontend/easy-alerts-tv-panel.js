// Easy Alerts TV: its page (the sidebar item, or Settings → Devices & services → Easy Alerts TV). Status, TVs, Alerts,
// Activity. Plain JS, no build step, the same look as Easy Alerts & Popups' page. Admins only.
// Version: v2026.12.22.7

const DOMAIN = "easy_alerts_tv";
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
/** A settings row: the title and a one-line description on the left, the control beside them. */
const SROW = (title, desc, ctl) => `<div class="srow"><div class="sinfo"><div class="stitle">${title}</div>${desc ? `<div class="sdesc">${desc}</div>` : ""}</div><div class="sctl">${ctl}</div></div>`;
/** An on / off switch over a checkbox. */
const SWITCH = (attrs, on, label) => `<label class="tgl" title="${esc(label)}"><input type="checkbox" ${attrs} ${on ? "checked" : ""} aria-label="${esc(label)}"><span></span></label>`;
const PRIO_DOT = { critical: "var(--error-color, #f44336)", warning: "var(--warning-color, #ff9800)", info: "var(--info-color, #2196f3)", low: "var(--disabled-color, #9e9e9e)" };
/** A property chip on a list row. tone: "off" (greyed), "bad", "ok", or a priority. */
const CHIP = (icon, text, tone = "") => `<span class="pchip ${tone}">${PRIO_DOT[tone] ? `<i class="pdot" style="background:${PRIO_DOT[tone]}"></i>` : icon ? `<ha-icon icon="${icon}"></ha-icon>` : ""}${esc(text)}</span>`;
/** A chip that does something when tapped. */
const CHIPB = (act, v, icon, text, tone = "", title = "") => `<button class="pchip link ${tone}" data-act="${act}" data-v="${esc(v)}"${title ? ` title="${esc(title)}"` : ""}>${icon ? `<ha-icon icon="${icon}"></ha-icon>` : ""}${esc(text)}</button>`;
/** An icon button (24 px icons, 12 px apart in .iacts). */
const IB = (act, v, icon, title, cls = "") => `<button class="ibtn ${cls}" data-act="${act}"${v != null ? ` data-v="${esc(v)}"` : ""} title="${esc(title)}" aria-label="${esc(title)}"><ha-icon icon="${icon}"></ha-icon></button>`;
const ago = (t) => {
  if (!t) return "";
  const s = Math.max(0, Math.round(Date.now() / 1000 - t));
  if (s < 60) return `${s} s ago`;
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  return new Date(t * 1000).toLocaleString();
};
const POS_LABEL = { "": "The TV's own default (set in PiPup)", top_left: "Top left", top_center: "Top center", top_right: "Top right",
  center_left: "Center left", center: "Center", center_right: "Center right", bottom_left: "Bottom left", bottom_center: "Bottom center", bottom_right: "Bottom right" };
const PRIO_LABEL = { low: "Low (every alert)", info: "Info and up", warning: "Warning and up", critical: "Critical only" };
const CAM_LABEL = { mjpeg: "Live picture (MJPEG, no sound; works on most TVs)", stream: "Video stream (HLS, a few seconds behind)", snapshot: "A still picture" };
const KIND = { shown: ["mdi:television-play", "Shown"], closed: ["mdi:television-off", "Closed"], skipped: ["mdi:debug-step-over", "Skipped"],
  error: ["mdi:alert-circle-outline", "Error"], button: ["mdi:gesture-tap-button", "Button"], test: ["mdi:play-circle-outline", "Test"],
  synced: ["mdi:sync", "Caught up"], drawn: ["mdi:check-decagram-outline", "Drawn on the TV"], verdict: ["mdi:clipboard-check-outline", "Test"] };

class EasyAlertsTvPanel extends HTMLElement {
  constructor() {
    super();
    this._tab = new URLSearchParams(location.search).get("tab") || "status";
    this._shut = new Set();
    this._filter = "all";
    this._s = null;
  }
  set hass(h) { const first = !this._hass; this._hass = h; if (first) this._init(); }
  get hass() { return this._hass; }
  set narrow(v) { this._narrow = !!v; if (this._root) this._render(); }
  set panel(_) {}

  connectedCallback() {
    clearInterval(this._poll);
    this._poll = setInterval(() => { if (!document.hidden && !this._busy && !this._typing()) this._load(true); }, 5000);
  }
  disconnectedCallback() { clearInterval(this._poll); }
  _typing() { const a = this._root?.activeElement; return !!a && /^(INPUT|SELECT|TEXTAREA)$/.test(a.tagName) && a.type !== "checkbox"; }

  async _init() {
    if (!this._root) {
      this._root = this.attachShadow({ mode: "open" });
      this._root.innerHTML = `<style>${STYLE}</style><div id="main"></div><div id="toast" class="toast"></div>`;
      this._main = this._root.getElementById("main");
      this._root.addEventListener("click", (e) => this._onClick(e));
      this._root.addEventListener("change", (e) => this._onChange(e));
    }
    this._render();
    await this._load();
  }
  _ws(type, extra = {}) { return this._hass.callWS({ type: `${DOMAIN}/${type}`, ...extra }); }
  async _load(quiet = false) {
    try {
      const s = await this._ws("state");
      if (quiet && this._s && s.rev === this._s.rev && JSON.stringify(s.tvs) === JSON.stringify(this._s.tvs)) return;
      this._s = s; this._err = "";
    } catch (e) { this._err = e?.message || String(e); }
    this._render();
  }
  _toast(text, bad = false) {
    const t = this._root.getElementById("toast");
    t.textContent = text; t.className = `toast on ${bad ? "bad" : ""}`;
    clearTimeout(this._tt); this._tt = setTimeout(() => { t.className = "toast"; }, 2600);
  }
  async _run(fn, ok) {
    this._busy = true;
    try { const r = await fn(); if (ok) this._toast(typeof ok === "function" ? ok(r) : ok); return r; }
    catch (e) { this._toast(e?.message || String(e), true); return null; }
    finally { this._busy = false; this._render(); }
  }
  async _save(patch) {
    const r = await this._run(() => this._ws("save", { options: { ...patch } }), "Saved");
    if (r) this._s = r;
    this._render();
  }

  // ── Drawing ──────────────────────────────────────────────────────────────────────────────────────────────────
  _render() {
    if (!this._main) return;
    const s = this._s, n = s ? s.problems.length : 0;
    const tabs = [["status", "Status"], ["tvs", "TVs"], ["alerts", "Alerts"], ["activity", "Activity"]];
    const keep = this._root.activeElement?.dataset?.opt;
    this._main.innerHTML = `
      <div class="top">
        <div class="lead">${this._narrow ? IB("menu", null, "mdi:menu", "Menu", "menu") : ""}<div class="title">Easy Alerts TV</div></div>
        <div class="tabs">${tabs.map(([k, l]) => `<button class="tab ${this._tab === k ? "on" : ""} ${k === "status" && n ? "needs" : ""}" data-act="tab" data-v="${k}">${l}${k === "status" && n ? `<span class="tabn">${n}</span>` : ""}</button>`).join("")}</div>
        <div></div>
      </div>
      <div class="body">${this._err ? `<div class="hc pad err">${esc(this._err)}</div>` : !s ? `<div class="muted pad">Loading…</div>`
        : this._tab === "tvs" ? this._renderTvs() : this._tab === "alerts" ? this._renderAlerts()
        : this._tab === "activity" ? this._renderActivity() : this._renderStatus()}
        <div class="foot"><a href="https://github.com/Ltek/easy-alerts-tv" target="_blank" rel="noopener">⭐ Star on GitHub</a>
          <a href="https://github.com/Ltek/easy-alerts-tv/issues" target="_blank" rel="noopener">🐛 Report an issue</a>${s ? `<span>v${esc(s.version)}</span>` : ""}</div>
      </div>`;
    if (keep) this._root.querySelector(`[data-opt="${keep}"]`)?.focus();
    // the title rows stay under the top bar, however tall it is (two rows on a phone)
    const top = this._root.querySelector(".top");
    if (top) this.style.setProperty("--eat-top", `${top.offsetHeight}px`);
  }
  _box(key, title, count, body) {
    const open = !this._shut.has(key);
    return `<section class="box ${open ? "open" : ""}"><h3 class="box-h" data-act="fold" data-v="${key}">${title}${count != null ? ` <span class="box-n">${esc(count)}</span>` : ""}</h3>${open ? `<div class="box-b">${body}</div>` : ""}</section>`;
  }
  _card(title, intro, acts, body) {
    return `<div class="hc fold"><div class="fold-head"><div class="fold-title">${title}</div>${acts ? `<div class="tacts iacts">${acts}</div>` : ""}</div>
      ${intro ? `<div class="fold-intro">${intro}</div>` : ""}${body}</div>`;
  }
  _tvName(e) { return this._s.tvs.find((t) => t.entity === e)?.name || e; }

  _renderStatus() {
    const s = this._s, c = s.checks;
    const probs = s.problems.length
      ? `<div class="list">${s.problems.map((p) => `<div class="item"><ha-icon class="ico bad" icon="mdi:alert-circle-outline"></ha-icon><div class="grow"><div class="name">${esc(p.what)}</div>${p.how ? `<div class="muted">${esc(p.how)}</div>` : ""}</div>
          ${p.tv ? CHIPB("tab", "tvs", "mdi:television", "TVs") : ""}</div>`).join("")}</div>`
      : `<div class="okline">${CHIP("mdi:check-circle-outline", "Everything is set up", "ok")}</div>`;
    const need = `<div class="list">
      <div class="item"><ha-icon class="ico" icon="mdi:message-alert-outline"></ha-icon><div class="grow"><div class="name">Easy Alerts & Popups</div>
        <div class="muted">Sends each alert's start and end. Needs ${esc(c.easy_alerts_min)} or later.</div></div>
        ${!c.easy_alerts ? CHIP("", "Not set up", "bad") : c.easy_alerts_new_enough ? CHIP("mdi:check", c.easy_alerts_version ? `v${c.easy_alerts_version}` : "Found", "ok") : CHIP("", `v${c.easy_alerts_version || "?"}: update it`, "bad")}</div>
      <div class="item"><ha-icon class="ico" icon="mdi:television-guide"></ha-icon><div class="grow"><div class="name">PiPup (mhoogenbosch/ha-pipup)</div>
        <div class="muted">Puts the popups on the TVs. ${s.tvs.length} TV${s.tvs.length === 1 ? "" : "s"} found, ${s.options.tvs.length} chosen.</div></div>
        ${c.pipup ? CHIP("mdi:check", "Found", "ok") : CHIP("", "Not set up", "bad")}</div></div>`;
    const now = s.shown.length
      ? `<div class="list">${s.shown.map((x) => `<div class="item"><ha-icon class="ico" icon="${x.alert === "test" ? "mdi:play-circle-outline" : "mdi:television-play"}"></ha-icon>
          <div class="grow"><div class="name">${esc(x.name || x.alert)}</div><div class="muted">${esc(x.title)}${x.entity ? ` · ${esc(x.entity)}` : ""} · ${ago(x.t)}</div>
          <div class="pchips">${x.tvs.map((t) => CHIP("mdi:television", this._tvName(t))).join("")}</div></div>
          <div class="iacts">${IB("close", x.popup_id, "mdi:close", "Close it on the TVs")}</div></div>`).join("")}</div>`
      : `<div class="muted pad">Nothing on the TVs now.</div>`;
    return this._card("Status", "When an alert from Easy Alerts & Popups starts, the TVs you chose show it as a PiPup popup, over whatever is playing. It closes when the alert ends, or is acknowledged or snoozed on any screen or TV.",
      IB("refresh", null, "mdi:refresh", "Refresh") + IB("sync", null, "mdi:sync", "Catch up now: show what's on, close what ended")
        + (s.shown.length ? IB("close-all", null, "mdi:close-box-multiple-outline", "Close every popup on the TVs", "del") : ""),
      this._box("problems", "Problems", s.problems.length || null, probs) + this._box("needs", "Needs", null, need)
        + this._box("now", "On the TVs now", s.shown.length, now));
  }

  _renderTvs() {
    const s = this._s;
    const rows = s.tvs.map((t) => {
      const chips = [];
      if (!t.exists) chips.push(CHIP("mdi:link-off", "Not in PiPup anymore", "bad"));
      else {
        chips.push(t.online === false ? CHIP("mdi:lan-disconnect", "Offline", "bad") : t.online ? CHIP("mdi:lan-connect", "Online", "ok") : CHIP("mdi:lan-pending", "Not known", "off"));
        if (t.screen) chips.push(CHIP(t.screen === "on" ? "mdi:monitor" : "mdi:monitor-off", t.screen === "on" ? "Screen on" : "Screen off", t.screen === "on" ? "" : "off"));
        if (t.permission_problem) chips.push(CHIP("mdi:shield-alert-outline", "Permission problem", "bad"));
        if (t.update) chips.push(CHIP("mdi:update", `App ${t.app_latest} available`));
      }
      return `<div class="item ${t.chosen ? "" : "dim"}"><ha-icon class="ico" icon="mdi:television"></ha-icon>
        <div class="grow"><div class="name">${esc(t.name)}</div><div class="muted">${esc(t.entity)}${t.app ? ` · PiPup app ${esc(t.app)}` : ""}</div>
          <div class="pchips">${chips.join("")}</div>${t.problems.length ? `<div class="muted bad">${t.problems.map(esc).join(". ")}.</div>` : ""}</div>
        <div class="iacts">${t.exists ? IB("test", t.entity, "mdi:play-outline", `Show a test popup on ${t.name}`) : ""}
          ${SWITCH(`data-tv="${esc(t.entity)}"`, t.chosen, `Send alerts to ${t.name}`)}</div></div>`;
    }).join("");
    return this._card("TVs", "The TVs set up in the PiPup integration. Turn on the ones that get alerts. ▶ shows a test popup for 15 seconds, with the look set on the Alerts tab.",
      IB("refresh", null, "mdi:refresh", "Refresh"),
      rows ? `<div class="list">${rows}</div>`
        : `<div class="empty">No PiPup TVs found. Install the PiPup app on a TV and add it in the PiPup integration (mhoogenbosch/ha-pipup), then come back here.</div>`);
  }

  _renderAlerts() {
    const o = this._s.options, s = this._s;
    const sel = (key, opts, labels) => `<select data-opt="${key}">${opts.map((v) => `<option value="${esc(v)}" ${o[key] === v ? "selected" : ""}>${esc(labels[v] ?? v)}</option>`).join("")}</select>`;
    const num = (key, min, max, unit) => `<span class="numw"><input type="number" data-opt="${key}" min="${min}" max="${max}" value="${esc(o[key])}"><span class="unit">${unit}</span></span>`;
    const sw = (key, label) => SWITCH(`data-opt="${key}"`, !!o[key], label);
    const tg = s.targets.length
      ? `<div class="pchips">${s.targets.map((t) => CHIPB("target", t, o.targets.includes(t) ? "mdi:check" : "", t, o.targets.includes(t) ? "" : "off", o.targets.includes(t) ? "Tap to leave it out" : "Tap to pick it")).join("")}</div>
         <div class="sdesc">${o.targets.length ? `Only these targets' alerts.` : "None picked: every alert."}</div>`
      : `<div class="sdesc">No targets in Easy Alerts & Popups: every alert goes.</div>`;
    const which = SROW("Targets", "Only the alerts of the Easy Alerts targets picked here.", tg)
      + SROW("Lowest priority", "Alerts below it don't go to the TVs.", sel("min_priority", ["low", "info", "warning", "critical"], PRIO_LABEL))
      + SROW("Notifications", "Alerts that watch notifications: the notification's title, then its message.", sw("notifications", "Notifications"));
    const web = o.look === "banner";
    const look = SROW("Look", web ? "Easy Alerts' own banner, drawn by a small web page in a see-through PiPup popup: the style's colours, design and animation, as on a screen. The buttons under it get the modern banners' look (dark, rounded, in the alert's colour). An alert with a camera still goes as a PiPup camera popup."
        : "PiPup's own popup: the words, with a border in the priority's (or the style's) colour.",
        sel("look", ["pipup", "banner"], { pipup: "PiPup's popup (text and a coloured border)", banner: "Easy Alerts' banner (the style's own look, modern or classic)" }))
      + (web ? SROW("Banner size", "The web popup's size on the TV, in PiPup's pixels. Make it taller if the banner is cut off.",
          `<span class="numw">${num("banner_width", 200, 1920, "wide")}${num("banner_height", 60, 1080, "high")}</span>`) : this._preview())
      + SROW("Label", "The alert's label (such as Leak) before its message.", sw("label", "Label"))
      + (web ? "" : SROW("Style colour", "The border in the alert's style colour, when the style has one. Otherwise the priority's colour.", sw("colors", "Style colour")))
      + SROW("Camera", "An alert that opens a popup with a camera (such as the doorbell) shows that camera, live.", sw("camera", "Camera"))
      + (o.camera ? SROW("Camera picture", "How the TV gets it.", sel("camera_mode", s.camera_modes, CAM_LABEL)) : "")
      + SROW("Position", "Where on the screen.", sel("position", ["", ...s.positions], POS_LABEL))
      + SROW("How long", "0 keeps it until the alert ends, is acknowledged or snoozed.", num("duration", 0, 3600, "s"));
    const tv = SROW("Skip TVs whose screen is off", "Uses the TV's Screen sensor. Off: a TV in standby still gets it, and shows nothing.", sw("skip_off", "Skip TVs whose screen is off"))
      + SROW("Buttons", "Acknowledge and Snooze, pressed with the remote. They act on every screen and TV.", sw("buttons", "Buttons"))
      + (o.buttons ? SROW("Snooze for", "How long Snooze lasts.", num("snooze_minutes", 5, 1440, "min")) : "");
    const page = SROW("Show in the sidebar", "Off: open this page from Settings → Devices & services → Easy Alerts TV.", sw("sidebar", "Show in the sidebar"));
    return this._card("Alerts", "Which alerts go to the TVs, and how they look there. Changes are saved at once.", "",
      this._box("which", "Which alerts", null, which) + this._box("look", "How they look", null, look)
        + this._box("tv", "On the TV", null, tv) + this._box("page", "This page", null, page));
  }
  /** A sketch of a TV popup with these settings (an info alert, then a critical one). */
  _preview() {
    const o = this._s.options;
    const one = (prio, label, msg, sec, cam) => {
      const col = { critical: "#f44336", warning: "#ff9800", info: "#2196f3" }[prio];
      return `<div class="tvp" style="border-color:${col}">${cam ? `<div class="tvcam"><ha-icon icon="mdi:cctv"></ha-icon>Live camera</div>` : ""}
        <div class="tvt">${o.label ? `${esc(label)} · ` : ""}${esc(msg)}</div>${sec ? `<div class="tvm">${esc(sec)}</div>` : ""}
        ${o.buttons ? `<div class="tvb"><span class="on">Acknowledge</span><span>Snooze ${o.snooze_minutes % 60 === 0 ? `${o.snooze_minutes / 60} h` : `${o.snooze_minutes} min`}</span></div>` : ""}</div>`;
    };
    const pos = o.position || "bottom_right";
    return `<div class="tvwrap"><div class="tvscreen p-${esc(pos)}">${one("info", "Info", "Washer done", "The laundry is ready", false)}${one("critical", "Doorbell", "Someone is at the front door", "", o.camera)}</div>
      <div class="sdesc">A sketch: the TV draws it with PiPup's own look and the sizes set in PiPup.</div></div>`;
  }

  _renderActivity() {
    const s = this._s;
    const f = this._filter;
    const rows = s.log.filter((x) => f === "all" || x.what === f).map((x) => {
      const [icon, word0] = KIND[x.what] || ["mdi:information-outline", x.what];
      const word = x.what === "verdict" ? "Verdict" : word0;
      const line = [x.title, x.entity, x.button ? `button ${x.button}` : "", x.why, x.error].filter(Boolean).map(esc).join(" · ");
      return `<div class="item"><ha-icon class="ico ${x.what === "error" ? "bad" : ""}" icon="${icon}"></ha-icon>
        <div class="grow"><div class="name">${esc(word)}${x.alert ? `: ${esc(x.alert)}` : ""}</div>${line ? `<div class="muted ${x.what === "error" ? "bad" : ""}">${line}</div>` : ""}
        ${(x.tvs || []).length ? `<div class="pchips">${x.tvs.map((t) => CHIP("mdi:television", this._tvName(t))).join("")}</div>` : ""}</div>
        <div class="when muted">${ago(x.t)}</div></div>`;
    }).join("");
    const seg = [["all", "All"], ["shown", "Shown"], ["skipped", "Skipped"], ["error", "Errors"], ["verdict", "Tests"]]
      .map(([k, l]) => `<button class="${f === k ? "on" : ""}" data-act="filter" data-v="${k}">${l}</button>`).join("");
    return this._card("Activity", "The last 200 things done: popups shown and closed, alerts skipped and why, button presses and errors. Kept across restarts.",
      IB("refresh", null, "mdi:refresh", "Refresh") + (s.log.length ? IB("clear-log", null, "mdi:delete-sweep-outline", "Clear the activity", "del") : ""),
      `<div class="segrow"><div class="seg">${seg}</div></div>` + (rows ? `<div class="list">${rows}</div>` : `<div class="empty">Nothing yet.</div>`));
  }

  // ── Actions ──────────────────────────────────────────────────────────────────────────────────────────────────
  async _onClick(e) {
    const b = e.target.closest?.("[data-act]");
    if (!b) return;
    const act = b.dataset.act, v = b.dataset.v;
    if (act === "tab") { this._tab = v; history.replaceState(null, "", `${location.pathname}?tab=${v}`); this._render(); window.scrollTo?.(0, 0); }
    else if (act === "menu") this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true }));
    else if (act === "fold") { this._shut.has(v) ? this._shut.delete(v) : this._shut.add(v); this._render(); }
    else if (act === "filter") { this._filter = v; this._render(); }
    else if (act === "refresh") { await this._load(); this._toast("Refreshed"); }
    else if (act === "sync") { const r = await this._run(() => this._ws("sync"), (r) => `Caught up: ${r.shown} shown, ${r.closed} closed`); if (r?.state) this._s = r.state; this._render(); }
    else if (act === "close") { const r = await this._run(() => this._ws("close", { popup_id: v }), "Closed on the TVs"); if (r?.state) this._s = r.state; this._render(); }
    else if (act === "close-all") {
      if (!confirm("Close every popup Easy Alerts TV put on the TVs?")) return;
      const r = await this._run(() => this._ws("close"), (r) => `Closed ${r.closed}`); if (r?.state) this._s = r.state; this._render();
    } else if (act === "clear-log") {
      if (!confirm("Clear the activity?")) return;
      const r = await this._run(() => this._ws("clear_log"), "Cleared"); if (r) this._s = r; this._render();
    } else if (act === "test") {
      const r = await this._run(() => this._ws("test", { tv: v }));
      if (r) { if (r.state) this._s = r.state; this._toast(r.error ? `Not shown: ${r.error}` : `Test popup sent to ${this._tvName(v)}`, !!r.error); this._render(); }
    } else if (act === "target") {
      const t = new Set(this._s.options.targets);
      t.has(v) ? t.delete(v) : t.add(v);
      await this._save({ targets: [...t] });
    }
  }
  async _onChange(e) {
    const el = e.target;
    if (el.dataset.tv) {
      const t = new Set(this._s.options.tvs);
      el.checked ? t.add(el.dataset.tv) : t.delete(el.dataset.tv);
      await this._save({ tvs: [...t] });
      return;
    }
    const k = el.dataset.opt;
    if (!k) return;
    let val = el.type === "checkbox" ? el.checked : el.value;
    if (el.type === "number") {
      val = Math.round(Number(el.value));
      const min = Number(el.min), max = Number(el.max);
      if (!Number.isFinite(val) || val < min || val > max) { this._toast(`Use ${min} to ${max}.`, true); el.value = this._s.options[k]; return; }
    }
    await this._save({ [k]: val });
  }
}

const STYLE = `
  :host { display: block; min-height: 100vh; background: var(--primary-background-color); color: var(--primary-text-color);
    font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif); font-size: 14px; }
  .top { display: grid; grid-template-columns: minmax(max-content, 1fr) minmax(0, max-content) minmax(0, 1fr); align-items: center; gap: 16px;
    padding: 0 16px; min-height: 56px; position: sticky; top: 0; z-index: 5; box-sizing: border-box;
    background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff); }
  .lead { display: flex; align-items: center; gap: 8px; min-width: 0; }
  .title { font-size: 20px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .tabs { display: flex; gap: 4px; justify-self: center; min-width: 0; max-width: 100%; overflow-x: auto; scrollbar-width: none; padding: 4px 2px; }
  .tabs::-webkit-scrollbar { display: none; }
  .tab { flex: none; background: none; border: 0; color: inherit; opacity: .75; padding: 8px 12px; font: inherit; font-size: 14px; cursor: pointer;
    border-bottom: 2px solid transparent; }
  .tab.on { opacity: 1; border-bottom-color: currentColor; }
  .tab.needs { opacity: 1; box-shadow: inset 0 0 0 2px var(--accent-color, #ff9800); border-radius: 8px; }
  .tab .tabn { display: inline-block; min-width: 18px; margin-left: 6px; padding: 0 5px; border-radius: 9px; font-size: 12px; line-height: 18px;
    text-align: center; background: var(--accent-color, #ff9800); color: var(--text-accent-color, var(--text-primary-color, #fff)); }
  .ibtn.menu { color: inherit; }
  .body { max-width: 1100px; margin: 0 auto; padding: 16px; }
  .hc { background: var(--ha-card-background, var(--card-background-color)); border-radius: var(--ha-card-border-radius, 12px);
    box-shadow: var(--ha-card-box-shadow, none); border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color)); margin: 0 0 16px; }
  .hc.fold { padding: 8px 0 4px; }
  .fold-head { display: flex; align-items: center; gap: 8px 12px; flex-wrap: wrap; position: sticky; top: var(--eat-top, 56px); z-index: 3;
    background: var(--ha-card-background, var(--card-background-color)); border-radius: var(--ha-card-border-radius, 12px) var(--ha-card-border-radius, 12px) 0 0; }
  .fold-title { flex: 1 1 auto; min-width: 0; font-size: var(--ha-card-header-font-size, 24px); font-weight: 400; margin: 12px 16px 8px;
    color: var(--ha-card-header-color, var(--primary-text-color)); }
  .tacts { margin: 4px 16px 0 auto; }
  .fold-intro { font-size: 14px; line-height: 1.5; margin: 0 16px 12px; }
  .box { border: 1px solid var(--divider-color); border-radius: 10px; margin: 0 16px 12px; }
  .box.open { border-color: var(--primary-color); }
  .box-h { display: flex; align-items: center; gap: 8px; margin: 0; padding: 10px 12px; cursor: pointer; user-select: none; font-size: 13px;
    font-weight: 600; letter-spacing: .04em; text-transform: uppercase; color: var(--primary-color); }
  .box-h::before { content: ""; width: 7px; height: 7px; flex: none; margin: 0 6px 0 4px; border-right: 2px solid var(--primary-color);
    border-bottom: 2px solid var(--primary-color); transform: rotate(-45deg); transition: transform .2s; }
  .box.open > .box-h::before { transform: rotate(45deg); }
  .box-n { text-transform: none; letter-spacing: 0; font-weight: 400; color: var(--secondary-text-color); }
  .box-b > .list { margin: 0 12px 12px; }
  .box-b > .okline, .box-b > .muted.pad, .box-b > .tvwrap { margin: 0 12px 12px; }
  .srow { display: grid; grid-template-columns: minmax(180px, 34%) minmax(0, 1fr); gap: 6px 24px; align-items: center; padding: 12px; border-top: 1px solid var(--divider-color); }
  .box-b > .srow:first-child, .box-b > .tvwrap + .srow { border-top: 0; }
  .stitle { font-size: 14px; } .sdesc { font-size: 13px; color: var(--secondary-text-color); margin-top: 2px; line-height: 1.35; }
  .sctl { min-width: 0; }
  select, input[type=number] { font: inherit; font-size: 14px; color: var(--primary-text-color); background: var(--card-background-color, #fff);
    border: 1px solid var(--divider-color, #ccc); border-radius: 6px; padding: 8px 10px; box-sizing: border-box; max-width: 100%; }
  select { width: 100%; } input[type=number] { width: 110px; }
  select:focus, input:focus { outline: none; border-color: var(--primary-color); }
  .numw { display: inline-flex; align-items: center; gap: 8px; } .unit { color: var(--secondary-text-color); font-size: 13px; }
  .list { display: flex; flex-direction: column; border: 1px solid var(--divider-color); border-radius: 10px; overflow: hidden; }
  .hc.fold > .list { margin: 0 16px 16px; }
  .item { display: flex; align-items: center; gap: 12px; padding: 12px; border-top: 1px solid var(--divider-color); }
  .item:first-child { border-top: 0; }
  .item.dim .name { color: var(--secondary-text-color); }
  .item .name { font-size: 16px; } .item .muted { font-size: 13px; }
  .ico { --mdc-icon-size: 22px; color: var(--secondary-text-color); flex: none; }
  .grow { flex: 1; min-width: 0; overflow-wrap: anywhere; }
  .when { flex: none; white-space: nowrap; }
  .muted { color: var(--secondary-text-color); } .pad { padding: 12px 0; }
  .bad { color: var(--error-color, #f44336) !important; }
  .hc.err { padding: 16px; color: var(--error-color, #f44336); }
  .empty { text-align: center; padding: 32px 16px 40px; color: var(--secondary-text-color); }
  .iacts { display: inline-flex; align-items: center; gap: 12px; flex: none; }
  .ibtn { background: none; border: 0; padding: 4px; line-height: 0; border-radius: 6px; cursor: pointer; color: var(--secondary-text-color, #aaa); }
  .ibtn ha-icon { --mdc-icon-size: 24px; }
  .ibtn:hover { color: var(--primary-text-color); background: color-mix(in srgb, var(--primary-color, #03a9f4) 12%, transparent); }
  .ibtn.del:hover { color: var(--error-color, #f44336); }
  .top .ibtn, .top .ibtn:hover { color: inherit; }
  .pchips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
  .pchip { display: inline-flex; align-items: center; gap: 5px; padding: 3px 10px; border-radius: 14px; font-size: 13px; line-height: 1.3;
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 16%, transparent); color: var(--primary-text-color); }
  .pchip ha-icon { --mdc-icon-size: 15px; color: var(--primary-color, #03a9f4); }
  .pchip.off { background: color-mix(in srgb, var(--secondary-text-color, #888) 14%, transparent); color: var(--secondary-text-color); }
  .pchip.off ha-icon { color: var(--secondary-text-color); }
  .pchip.ok { background: color-mix(in srgb, var(--success-color, #4caf50) 18%, transparent); } .pchip.ok ha-icon { color: var(--success-color, #4caf50); }
  .pchip.bad { background: color-mix(in srgb, var(--error-color, #f44336) 18%, transparent); } .pchip.bad ha-icon { color: var(--error-color, #f44336); }
  .pchip .pdot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; }
  button.pchip.link { border: 0; font: inherit; font-size: 13px; cursor: pointer; }
  button.pchip.link:hover { filter: brightness(1.15); }
  .segrow { margin: 0 16px 12px; }
  .seg { display: inline-flex; border: 1px solid var(--divider-color); border-radius: 18px; overflow: hidden; flex-wrap: wrap; }
  .seg button { border: 0; background: none; padding: 7px 16px; font: inherit; font-size: 14px; color: var(--primary-text-color); cursor: pointer; }
  .seg button.on { background: var(--primary-color, #03a9f4); color: var(--text-primary-color, #fff); }
  .tgl { position: relative; display: inline-block; width: 36px; height: 20px; flex: none; cursor: pointer; }
  .tgl input { position: absolute; opacity: 0; width: 100%; height: 100%; margin: 0; cursor: pointer; }
  .tgl span { position: absolute; inset: 3px 0; border-radius: 7px; background: color-mix(in srgb, var(--switch-unchecked-track-color, var(--disabled-color, #9e9e9e)) 50%, transparent); transition: background .15s; }
  .tgl span::after { content: ""; position: absolute; top: -3px; left: 0; width: 20px; height: 20px; border-radius: 50%;
    background: var(--switch-unchecked-button-color, #fafafa); box-shadow: 0 1px 3px rgba(0,0,0,.4); transition: transform .15s, background .15s; }
  .tgl input:checked + span { background: color-mix(in srgb, var(--switch-checked-track-color, var(--primary-color)) 55%, transparent); }
  .tgl input:checked + span::after { transform: translateX(16px); background: var(--switch-checked-button-color, var(--primary-color)); }
  .tgl input:focus-visible + span { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  /* the TV sketch */
  .tvwrap { padding-top: 4px; }
  .tvscreen { position: relative; aspect-ratio: 16 / 9; max-width: 520px; border-radius: 10px; padding: 14px; box-sizing: border-box;
    background: linear-gradient(135deg, #1b2735, #0b0f16 60%, #20160f); display: flex; flex-direction: column; gap: 8px; }
  .tvscreen.p-top_left, .tvscreen.p-center_left, .tvscreen.p-bottom_left { align-items: flex-start; }
  .tvscreen.p-top_center, .tvscreen.p-center, .tvscreen.p-bottom_center { align-items: center; }
  .tvscreen.p-top_right, .tvscreen.p-center_right, .tvscreen.p-bottom_right { align-items: flex-end; }
  .tvscreen.p-top_left, .tvscreen.p-top_center, .tvscreen.p-top_right { justify-content: flex-start; }
  .tvscreen.p-center_left, .tvscreen.p-center, .tvscreen.p-center_right { justify-content: center; }
  .tvscreen.p-bottom_left, .tvscreen.p-bottom_center, .tvscreen.p-bottom_right { justify-content: flex-end; }
  .tvp { width: 46%; min-width: 150px; background: rgba(20, 22, 28, .92); color: #fff; border: 2px solid; border-radius: 8px; padding: 6px 8px; box-sizing: border-box; font-size: 11px; }
  .tvt { font-weight: 600; } .tvm { opacity: .8; margin-top: 2px; }
  .tvcam { display: flex; align-items: center; justify-content: center; gap: 4px; height: 52px; margin-bottom: 4px; border-radius: 4px; background: #33404f; color: #cfd8dc; --mdc-icon-size: 16px; }
  .tvb { display: flex; gap: 4px; margin-top: 5px; } .tvb span { padding: 2px 6px; border-radius: 4px; background: rgba(255,255,255,.12); }
  .tvb span.on { outline: 1px solid #fff; }
  .foot { display: flex; gap: 16px; flex-wrap: wrap; justify-content: center; padding: 8px 0 24px; color: var(--secondary-text-color); font-size: 13px; }
  .foot a { color: var(--primary-color); text-decoration: none; }
  .toast { position: fixed; left: 50%; bottom: 24px; transform: translate(-50%, 20px); opacity: 0; pointer-events: none; transition: all .2s;
    background: var(--primary-text-color, #222); color: var(--primary-background-color, #fff); padding: 10px 18px; border-radius: 8px; font-size: 14px; z-index: 20; max-width: 90vw; }
  .toast.on { opacity: 1; transform: translate(-50%, 0); } .toast.bad { background: var(--error-color, #f44336); color: #fff; }
  @media (max-width: 700px) {
    .top { grid-template-columns: 1fr; gap: 0; padding: 0 8px; } .tabs { justify-self: start; }
    .body { padding: 8px; } .srow { grid-template-columns: 1fr; }
    .box { margin: 0 8px 10px; } .hc.fold > .list, .segrow { margin-left: 8px; margin-right: 8px; } .fold-intro { margin: 0 12px 12px; }
    .when { display: none; } .tvp { width: 70%; }
  }
`;

if (!customElements.get("easy-alerts-tv-panel")) customElements.define("easy-alerts-tv-panel", EasyAlertsTvPanel);
