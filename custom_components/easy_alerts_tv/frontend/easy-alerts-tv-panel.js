// Easy Alerts TV: behind the integration's Configure. Its settings are the TVs tab on the Easy Alerts & Popups page:
// this opens it there.
// Version: v2026.12.22.11

class EasyAlertsTvPanel extends HTMLElement {
  set hass(_) {}
  set narrow(_) {}
  set panel(_) {}
  connectedCallback() {
    this.innerHTML = `<div style="padding:24px;font-family:Roboto,sans-serif;color:var(--primary-text-color)">Opening the TVs tab on the
      <a href="/easy-alerts?tab=tvs" style="color:var(--primary-color)">Easy Alerts &amp; Popups page</a>…</div>`;
    location.replace("/easy-alerts?tab=tvs");
  }
}
if (!customElements.get("easy-alerts-tv-panel")) customElements.define("easy-alerts-tv-panel", EasyAlertsTvPanel);
