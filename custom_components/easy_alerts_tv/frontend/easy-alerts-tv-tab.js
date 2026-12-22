// Easy Alerts TV: its tab on the Easy Alerts & Popups page (TVs). Drawn with that page's own helpers and classes
// (ctx.h: SROW, SWITCH, CHIP, CHIPB, IB, esc, ago), so it looks the same as the other tabs. Admins only.
// Buttons use data-act="ao:<what>", fields data-ao="<option>".
// Version: v2026.12.22.11

const DOMAIN = "easy_alerts_tv";
const POS_LABEL = { "": "The TV's own default (set in PiPup)", top_left: "Top left", top_center: "Top center", top_right: "Top right",
  center_left: "Center left", center: "Center", center_right: "Center right", bottom_left: "Bottom left", bottom_center: "Bottom center", bottom_right: "Bottom right" };
const PRIO_LABEL = { low: "Low (every alert)", info: "Info and up", warning: "Warning and up", critical: "Critical only" };
const CAM_LABEL = { mjpeg: "Live picture (MJPEG, no sound; works on most TVs)", stream: "Video stream (HLS, a few seconds behind)", snapshot: "A still picture" };
const LOOK_LABEL = { pipup: "PiPup's popup (its words in the modern look)", banner: "Easy Alerts' banner (the style's own look, modern or classic)" };
const KIND = { shown: ["mdi:television-play", "Shown"], closed: ["mdi:television-off", "Closed"], skipped: ["mdi:debug-step-over", "Skipped"],
  error: ["mdi:alert-circle-outline", "Error"], button: ["mdi:gesture-tap-button", "Button"], test: ["mdi:play-circle-outline", "Test"],
  synced: ["mdi:sync", "Caught up"], drawn: ["mdi:check-decagram-outline", "Drawn on the TV"], verdict: ["mdi:clipboard-check-outline", "Verdict"] };

export const css = `
  .eat-tvwrap { margin: 4px 12px 0; }
  .eat-tvscreen { position: relative; aspect-ratio: 16 / 9; max-width: 520px; border-radius: 10px; padding: 14px; box-sizing: border-box;
    background: linear-gradient(135deg, #1b2735, #0b0f16 60%, #20160f); display: flex; flex-direction: column; gap: 8px; }
  .eat-tvscreen.p-top_left, .eat-tvscreen.p-center_left, .eat-tvscreen.p-bottom_left { align-items: flex-start; }
  .eat-tvscreen.p-top_center, .eat-tvscreen.p-center, .eat-tvscreen.p-bottom_center { align-items: center; }
  .eat-tvscreen.p-top_right, .eat-tvscreen.p-center_right, .eat-tvscreen.p-bottom_right { align-items: flex-end; }
  .eat-tvscreen.p-top_left, .eat-tvscreen.p-top_center, .eat-tvscreen.p-top_right { justify-content: flex-start; }
  .eat-tvscreen.p-center_left, .eat-tvscreen.p-center, .eat-tvscreen.p-center_right { justify-content: center; }
  .eat-tvscreen.p-bottom_left, .eat-tvscreen.p-bottom_center, .eat-tvscreen.p-bottom_right { justify-content: flex-end; }
  .eat-tvp { width: 46%; min-width: 150px; background: #1c2333; color: #e8eaed; border: 2px solid; border-radius: 14px; padding: 6px 8px; box-sizing: border-box; font-size: 11px; }
  .eat-tvt { font-weight: 600; } .eat-tvm { color: #aab3bf; margin-top: 2px; }
  .eat-tvcam { display: flex; align-items: center; justify-content: center; gap: 4px; height: 52px; margin-bottom: 4px; border-radius: 8px; background: #33404f; color: #cfd8dc; --mdc-icon-size: 16px; }
  .eat-tvb { display: flex; gap: 4px; margin-top: 5px; } .eat-tvb span { padding: 2px 8px; border-radius: 8px; border: 1px solid var(--b); background: var(--f0); }
  .eat-tvb span.on { background: var(--f1); }
  .item.dim .name { color: var(--secondary-text-color); }
  .eat .pchip.critical, .eat .pchip.warning { text-transform: none; }
  section.grp > .row-btns { align-items: center; }
  .numw { display: inline-flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  @media (max-width: 700px) { .eat-tvp { width: 70%; } }
`;

/** c mixed over the dark card (as Easy Alerts TV does for the TV). */
const mix = (c, t) => {
  const a = [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)), b = [0x1c, 0x23, 0x33];
  return "#" + b.map((x, i) => Math.round(x + (a[i] - x) * t).toString(16).padStart(2, "0")).join("");
};

export function createTab(ctx) {
  const { SROW, SWITCH, CHIP, CHIPB, IB, esc, ago } = ctx.h;
  let s = null, err = "", filter = "all", busy = false, poll = null;
  const ws = (type, extra = {}) => ctx.ws({ type: `${DOMAIN}/${type}`, ...extra });
  const tvName = (e) => s?.tvs.find((t) => t.entity === e)?.name || e;

  async function load(quiet = false) {
    try {
      const n = await ws("state");
      if (quiet && s && n.rev === s.rev && JSON.stringify(n.tvs) === JSON.stringify(s.tvs)) return;
      s = n; err = "";
    } catch (e) { err = e?.message || String(e); }
    ctx.render();
    clearInterval(poll);
    poll = setInterval(() => {
      if (!ctx.active()) { clearInterval(poll); return; }
      const a = document.activeElement?.shadowRoot?.activeElement || null;
      if (!document.hidden && !busy && !(a && /^(INPUT|SELECT|TEXTAREA)$/.test(a.tagName) && a.type !== "checkbox")) load(true);
    }, 5000);
  }
  async function run(fn, ok) {
    busy = true;
    try { const r = await fn(); if (ok) ctx.toast(typeof ok === "function" ? ok(r) : ok); return r; }
    catch (e) { ctx.toast(e?.message || String(e), true); return null; }
    finally { busy = false; ctx.render(); }
  }
  async function save(patch) { const r = await run(() => ws("save", { options: patch }), "Saved"); if (r) s = r; ctx.render(); }

  // ── Parts ──────────────────────────────────────────────────────────────────────────────────────────────────
  const sec = (title, n, body) => `<section class="grp"><h4>${title}${n != null ? ` <span class="sub-n">· ${esc(n)}</span>` : ""}</h4>${body}</section>`;
  const item = (icon, name, line, chips, acts, cls = "") => `<div class="item ${cls}"><div class="ico"><ha-icon icon="${icon}"></ha-icon></div>
    <div class="grow"><div class="name">${name}</div>${line ? `<div class="muted">${line}</div>` : ""}${chips ? `<div class="pchips">${chips}</div>` : ""}</div>
    ${acts ? `<div class="iacts">${acts}</div>` : ""}</div>`;

  function tvsList() {
    if (!s.tvs.length) return `<div class="empty">No PiPup TVs found. Install the PiPup app on a TV and add it in the PiPup integration
      (mhoogenbosch/ha-pipup), then come back here.</div>`;
    return `<div class="list">${s.tvs.map((t) => {
      const chips = [];
      if (!t.exists) chips.push(CHIP("mdi:link-off", "Not in PiPup any more", "critical"));
      else {
        chips.push(t.online === false ? CHIP("mdi:lan-disconnect", "Offline", "critical") : t.online ? CHIP("mdi:lan-connect", "Online") : CHIP("mdi:lan-pending", "Not known", "off"));
        if (t.screen) chips.push(CHIP(t.screen === "on" ? "mdi:monitor" : "mdi:monitor-off", t.screen === "on" ? "Screen on" : "Screen off", t.screen === "on" ? "" : "off"));
        if (t.permission_problem) chips.push(CHIP("mdi:shield-alert-outline", "Permission problem", "critical"));
        if (t.app) chips.push(CHIP("mdi:application-outline", `PiPup app ${t.app}`));
        if (t.update) chips.push(CHIP("mdi:update", `App ${t.app_latest} available`, "warning"));
      }
      return item("mdi:television", esc(t.name), esc(t.entity) + (t.problems.length ? `<br><span class="errtxt">${t.problems.map(esc).join(". ")}.</span>` : ""),
        chips.join(""), (t.exists ? IB("ao:test", t.entity, "mdi:play-outline", `Show a test popup on ${t.name}`) : "")
          + SWITCH(`data-ao="tv" data-v="${esc(t.entity)}"`, t.chosen, `Send alerts to ${t.name}`), t.chosen ? "" : "dim");
    }).join("")}</div>`;
  }

  function problems() {
    if (!s.problems.length) return "";
    return `<div class="list">${s.problems.map((p) => item("mdi:alert-circle-outline", esc(p.what), esc(p.how), CHIP("", "Problem", "critical"))).join("")}</div>`;
  }

  function nowOn() {
    return s.shown.length ? `<div class="list">${s.shown.map((x) => item(x.alert === "test" ? "mdi:play-circle-outline" : "mdi:television-play", esc(x.name || x.alert),
      `${esc(x.title || "")}${x.entity ? ` · ${esc(x.entity)}` : ""} · ${ago(x.t)}`, x.tvs.map((t) => CHIP("mdi:television", tvName(t))).join(""),
      IB("ao:close", x.popup_id, "mdi:close", "Close it on the TVs"))).join("")}</div>`
      : `<div class="muted">Nothing on the TVs now.</div>`;
  }

  const sel = (key, opts, labels) => { const o = s.options; return `<select data-ao="${key}">${opts.map((v) => `<option value="${esc(v)}" ${o[key] === v ? "selected" : ""}>${esc(labels[v] ?? v)}</option>`).join("")}</select>`; };
  const num = (key, min, max, unit) => `<span class="numw"><input class="small-in" type="number" data-ao="${key}" min="${min}" max="${max}" value="${esc(s.options[key])}"><span class="unit">${unit}</span></span>`;
  const sw = (key, label) => SWITCH(`data-ao="${key}"`, !!s.options[key], label);

  function which() {
    const o = s.options;
    const tg = s.targets.length
      ? `<div class="pchips">${s.targets.map((t) => CHIPB("ao:target", t, o.targets.includes(t) ? "mdi:check" : "", t, o.targets.includes(t) ? "" : "off", o.targets.includes(t) ? "Tap to leave it out" : "Tap to pick it")).join("")}</div>
         <div class="sdesc">${o.targets.length ? "Only these targets' alerts." : "None picked: every alert."}</div>`
      : `<div class="sdesc">No targets yet: every alert goes.</div>`;
    return SROW("Targets", "Only the alerts of the targets picked here.", tg)
      + SROW("Lowest priority", "Alerts below it don't go to the TVs.", sel("min_priority", ["low", "info", "warning", "critical"], PRIO_LABEL))
      + SROW("Notifications", "Alerts that watch notifications: the notification's title, then its message.", sw("notifications", "Notifications"));
  }

  function sketch() {
    const o = s.options;
    const one = (col, label, msg, sec2, cam) => `<div class="eat-tvp" style="border-color:${mix(col, .45)};--b:${mix(col, .35)};--f0:${mix(col, .12)};--f1:${mix(col, .55)}">
      ${cam ? `<div class="eat-tvcam"><ha-icon icon="mdi:cctv"></ha-icon>Live camera</div>` : ""}
      <div class="eat-tvt">${o.label ? `${esc(label)} · ` : ""}${esc(msg)}</div>${sec2 ? `<div class="eat-tvm">${esc(sec2)}</div>` : ""}
      ${o.buttons ? `<div class="eat-tvb"><span class="on">Acknowledge</span><span>Snooze ${o.snooze_minutes % 60 === 0 ? `${o.snooze_minutes / 60} h` : `${o.snooze_minutes} min`}</span></div>` : ""}</div>`;
    return `<div class="eat-tvwrap"><div class="eat-tvscreen p-${esc(o.position || "bottom_right")}">${one("#03a9f4", "Info", "Washer done", "The laundry is ready", false)}${one("#f44336", "Doorbell", "Someone is at the front door", "", o.camera)}</div>
      <div class="muted">A sketch: the TV draws it with PiPup's own shapes and the sizes set in PiPup.</div></div>`;
  }

  function look() {
    const o = s.options, web = o.look === "banner";
    return SROW("Look", web ? "Easy Alerts' own banner, drawn by a small page in a see-through PiPup popup: the style's colours, design and animation, as on a screen. An alert with a camera goes as a camera popup."
        : "PiPup's popup, in the modern banners' look: a dark card with a soft border in the alert's colour, and its words.", sel("look", ["pipup", "banner"], LOOK_LABEL))
      + (web ? SROW("Banner size", "The web popup's size on the TV, in PiPup's pixels. Make it taller if the banner is cut off.",
          `<span class="numw">${num("banner_width", 200, 1920, "wide")}${num("banner_height", 60, 1080, "high")}</span>`) : sketch())
      + SROW("Label", "The alert's label (such as Leak) before its message.", sw("label", "Label"))
      + SROW("Style colour", "The border and the buttons in the colour of the alert's style (its own colour, else its design's). Off, or a style without one: the priority's colour.", sw("colors", "Style colour"))
      + SROW("Camera", "An alert that opens a popup with a camera (such as the doorbell) shows that camera, live.", sw("camera", "Camera"))
      + (o.camera ? SROW("Camera picture", "How the TV gets it. Video stream keeps the remote on the buttons.", sel("camera_mode", s.camera_modes, CAM_LABEL)) : "")
      + SROW("Position", "Where on the screen.", sel("position", ["", ...s.positions], POS_LABEL))
      + SROW("How long", "0 keeps it until the alert ends, is acknowledged or snoozed.", num("duration", 0, 3600, "s"));
  }

  function onTv() {
    const o = s.options;
    return SROW("Skip TVs whose screen is off", "Uses the TV's Screen sensor. Off: a TV in standby still gets it, and shows nothing.", sw("skip_off", "Skip TVs whose screen is off"))
      + SROW("Buttons", "Acknowledge and Snooze, pressed with the remote. They act on every screen and TV.", sw("buttons", "Buttons"))
      + (o.buttons ? SROW("Snooze for", "How long Snooze lasts.", num("snooze_minutes", 5, 1440, "min")) : "");
  }

  function activity() {
    const rows = s.log.filter((x) => filter === "all" || x.what === filter).map((x) => {
      const [icon, word] = KIND[x.what] || ["mdi:information-outline", x.what];
      const line = [x.title, x.entity, x.button ? `button ${x.button}` : "", x.why, x.error].filter(Boolean).map(esc).join(" · ");
      return item(icon, `${esc(word)}${x.alert ? `: ${esc(x.alert)}` : ""}`, `${x.what === "error" ? `<span class="errtxt">${line}</span>` : line}${line ? " · " : ""}${ago(x.t)}`,
        (x.tvs || []).map((t) => CHIP("mdi:television", tvName(t))).join(""));
    }).join("");
    const seg = [["all", "All"], ["shown", "Shown"], ["skipped", "Skipped"], ["error", "Errors"], ["verdict", "Tests"]]
      .map(([k, l]) => `<button class="${filter === k ? "on" : ""}" data-act="ao:filter" data-v="${k}">${l}</button>`).join("");
    return `<div class="muted">The last 200 things done: popups shown and closed, alerts skipped and why, button presses and errors. Kept across restarts.</div>
      <div class="row-btns"><div class="seg">${seg}</div>${s.log.length ? IB("ao:clear-log", null, "mdi:delete-sweep-outline", "Clear the activity", "del") : ""}</div>
      ${rows ? `<div class="list">${rows}</div>` : `<div class="muted">Nothing yet.</div>`}`;
  }

  function needs() {
    const c = s.checks;
    return `<div class="list">
      ${item("mdi:message-alert-outline", "Easy Alerts &amp; Popups", `Sends each alert's start and end. Needs ${esc(c.easy_alerts_min)} or later.`,
        !c.easy_alerts ? CHIP("", "Not set up", "critical") : c.easy_alerts_new_enough ? CHIP("mdi:check", c.easy_alerts_version ? `v${c.easy_alerts_version}` : "Found") : CHIP("", `v${c.easy_alerts_version || "?"}: update it`, "critical"))}
      ${item("mdi:television-guide", "PiPup (mhoogenbosch/ha-pipup)", `Puts the popups on the TVs. ${s.tvs.length} TV${s.tvs.length === 1 ? "" : "s"} found, ${s.options.tvs.length} chosen.`,
        c.pipup ? CHIP("mdi:check", "Found") : CHIP("", "Not set up", "critical"))}
      ${item("mdi:television-guide", "Easy Alerts TV", "This add-on: its own integration, updated in HACS.", CHIP("mdi:tag-outline", `v${s.version}`))}</div>`;
  }

  function render() {
    const head = `<div class="fold-head"><h2 class="fold-title">TVs</h2><div class="tacts"><div class="iacts">
      ${IB("ao:refresh", null, "mdi:refresh", "Refresh")}${IB("ao:sync", null, "mdi:sync", "Catch up now: show what's on, close what ended")}
      ${s?.shown?.length ? IB("ao:close-all", null, "mdi:close-box-multiple-outline", "Close every popup on the TVs", "del") : ""}</div></div></div>`;
    if (err) return `<div class="hc fold eat">${head}<div class="msg err">${esc(err)}</div></div>`;
    if (!s) return `<div class="hc fold eat">${head}<div class="muted pad">Loading…</div></div>`;
    return `<div class="hc fold eat">${head}
      <div class="fold-intro"><b>Alerts on your Android TVs</b>, with Easy Alerts TV and PiPup. When an alert starts, the TVs turned on below
        show it over whatever is playing; it closes when the alert ends, or is acknowledged or snoozed on any screen or TV.</div>
      ${problems()}
      ${tvsList()}
      ${sec("On the TVs now", s.shown.length, nowOn())}
      ${sec("Which alerts", null, which())}
      ${sec("How they look", null, look())}
      ${sec("On the TV", null, onTv())}
      ${sec("Activity", s.log.length, activity())}
      ${sec("Needs", null, needs())}</div>`;
  }

  async function click(act, v) {
    if (act === "refresh") { await load(); ctx.toast("Refreshed"); }
    else if (act === "filter") { filter = v; ctx.render(); }
    else if (act === "sync") { const r = await run(() => ws("sync"), (r) => `Caught up: ${r.shown} shown, ${r.closed} closed`); if (r?.state) s = r.state; ctx.render(); }
    else if (act === "close") { const r = await run(() => ws("close", { popup_id: v }), "Closed on the TVs"); if (r?.state) s = r.state; ctx.render(); }
    else if (act === "close-all") {
      if (!confirm("Close every popup Easy Alerts TV put on the TVs?")) return;
      const r = await run(() => ws("close"), (r) => `Closed ${r.closed}`); if (r?.state) s = r.state; ctx.render();
    } else if (act === "clear-log") {
      if (!confirm("Clear the activity?")) return;
      const r = await run(() => ws("clear_log"), "Cleared"); if (r) s = r; ctx.render();
    } else if (act === "test") {
      const r = await run(() => ws("test", { tv: v }));
      if (r) { if (r.state) s = r.state; ctx.toast(r.error ? `Not shown: ${r.error}` : `Test popup sent to ${tvName(v)}`, !!r.error); }
    } else if (act === "target") {
      const t = new Set(s.options.targets); t.has(v) ? t.delete(v) : t.add(v);
      await save({ targets: [...t] });
    }
  }

  async function change(el) {
    const k = el.dataset.ao;
    if (k === "tv") {
      const t = new Set(s.options.tvs); el.checked ? t.add(el.dataset.v) : t.delete(el.dataset.v);
      await save({ tvs: [...t] }); return;
    }
    let val = el.type === "checkbox" ? el.checked : el.value;
    if (el.type === "number") {
      val = Math.round(Number(el.value));
      const min = Number(el.min), max = Number(el.max);
      if (!Number.isFinite(val) || val < min || val > max) { ctx.toast(`Use ${min} to ${max}.`, true); el.value = s.options[k]; return; }
    }
    await save({ [k]: val });
  }

  return { render, click, change, load: () => load(), css };
}
