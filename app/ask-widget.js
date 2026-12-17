// RacketConnect ask box as a pop-up on the map page (ADR 0033, layer 1: rule-based, no AI model, no server).
// AskWidget.mount(data) adds a launcher button and a small chat panel; answers come from ask.js over the venues data already loaded.
(function (root) {
  "use strict";
  const CSS = `
  #askfab { position: fixed; right: 16px; bottom: 40px; z-index: 4; display: flex; align-items: center; gap: 6px; padding: 10px 16px; border: 0; border-radius: var(--r-pill, 999px); background: var(--accent); color: var(--on-accent); font: 700 14px/1 var(--font-head, system-ui); box-shadow: var(--shadow); cursor: pointer; }
  #askfab:focus-visible, #askpanel button:focus-visible, #askpanel input:focus-visible { outline: 3px solid var(--hi, #F2B134); outline-offset: 2px; }
  #askpanel { position: fixed; right: 16px; bottom: 40px; z-index: 7; width: min(380px, calc(100vw - 32px)); height: min(540px, calc(100dvh - 120px)); display: flex; flex-direction: column; background: var(--panel); color: var(--text); border: 1px solid var(--line); border-radius: var(--r-md, 12px); box-shadow: var(--shadow); overflow: hidden; }
  #askpanel[hidden] { display: none; }
  #askpanel header { display: flex; align-items: center; justify-content: space-between; padding: 10px 12px; }
  #askpanel h2 { margin: 0; font: 800 16px/1.2 var(--font-head, system-ui); color: var(--accent); }
  #askclose { border: 0; background: none; color: var(--muted); font-size: 22px; line-height: 1; padding: 4px 8px; cursor: pointer; }
  #asklog { flex: 1; overflow-y: auto; padding: 10px 12px; display: flex; flex-direction: column; gap: 10px; }
  #askpanel .am { background: var(--bg); border: 1px solid var(--line); border-radius: var(--r-md, 12px); padding: 10px; font-size: 14px; }
  #askpanel .am.me { align-self: flex-end; background: var(--accent); color: var(--on-accent); border-color: var(--accent); max-width: 85%; }
  #askpanel .am p { margin: 0 0 6px; } #askpanel .am p:last-child { margin: 0; }
  #askpanel .am.note { color: var(--muted); font-size: 13px; }
  #askpanel .ai { border-top: 1px solid var(--line); padding-top: 6px; margin-top: 6px; }
  #askpanel .ai b { display: block; } #askpanel .ai span { color: var(--muted); font-size: 13px; }
  #askpanel .ai a { color: var(--accent); }
  .askmap { display: block; margin-top: 8px; font: inherit; font-size: 13px; font-weight: 600; padding: 6px 12px; border-radius: var(--r-pill, 999px); border: 1px solid var(--accent, #1F5FA8); background: none; color: var(--accent, #1F5FA8); cursor: pointer; }
  .askchips { display: flex; flex-wrap: wrap; gap: 6px; }
  .askchips button { font: inherit; font-size: 13px; padding: 5px 10px; border-radius: var(--r-pill, 999px); border: 1px solid var(--line); background: var(--chip); color: var(--text); cursor: pointer; }
  #askform { display: flex; gap: 8px; padding: 10px 12px; border-top: 1px solid var(--line); }
  #askq { flex: 1; min-width: 0; font: inherit; font-size: 16px; padding: 8px 10px; border-radius: var(--r-sm, 8px); border: 1px solid var(--line); background: var(--bg); color: var(--text); }
  #askform button { font: 700 14px var(--font-head, system-ui); padding: 8px 14px; border: 0; border-radius: var(--r-sm, 8px); background: var(--accent); color: var(--on-accent); cursor: pointer; }
  @media (max-width: 800px) {
    #askfab { right: auto; left: 12px; bottom: calc(42vh + 28px); bottom: calc(100dvh - var(--map-h, 58dvh) + 28px); top: auto; }   /* phones: sit at the bottom-left of the map (--map-h, index.html), above the sheet */
    #askfab { z-index: 2; }   /* under the panel's search suggestions and sport list */
    #askpanel { left: 0; right: 0; bottom: 0; width: auto; height: 70dvh; border-radius: var(--r-md, 12px) var(--r-md, 12px) 0 0; padding-bottom: env(safe-area-inset-bottom); }
  }
  .askfb { font-size: 13px; color: var(--muted, inherit); }
  @media (pointer: coarse) { #askfab, .askmap, .askchips button, #askform button, #askclose { min-height: 44px; } }`;

  function el(tag, attrs, text) {
    const e = document.createElement(tag);
    for (const k in attrs || {}) e.setAttribute(k, attrs[k]);
    if (text) e.textContent = text;
    return e;
  }

  function mount(data, ctx, hooks) {
    if (document.getElementById("askfab") || !root.Ask) return;
    const store = {
      get() { try { return JSON.parse(localStorage.getItem("cc_ask_profile") || "{}"); } catch (e) { return {}; } },
      set(v) { try { localStorage.setItem("cc_ask_profile", JSON.stringify(v)); } catch (e) {} },
      clear() { try { localStorage.removeItem("cc_ask_profile"); } catch (e) {} }
    };
    const ask = root.Ask.create(data, store);
    document.head.appendChild(el("style", {}, CSS));

    const fab = el("button", {id: "askfab", type: "button", "aria-expanded": "false", "aria-controls": "askpanel"}, "Ask");
    fab.insertAdjacentText("afterbegin", "\u{1F4AC} ");
    const panel = el("aside", {id: "askpanel", role: "dialog", "aria-label": "Ask RacketConnect", hidden: ""});
    const head = el("header");
    head.append(el("h2", {}, "Ask RacketConnect"));
    const close = el("button", {id: "askclose", type: "button", "aria-label": "Close"}, "×");
    head.append(close);
    const log = el("div", {id: "asklog", "aria-live": "polite"});
    const form = el("form", {id: "askform"});
    const input = el("input", {id: "askq", autocomplete: "off", placeholder: "e.g. pickleball in Reno", "aria-label": "Your question"});
    form.append(input, el("button", {}, "Ask"));
    panel.append(head, log, form);
    document.body.append(fab, panel);

    function add(node) { log.appendChild(node); node.scrollIntoView({block: "end"}); }
    function render(r) {
      const m = el("div", {class: "am"});
      r.lines.filter(Boolean).forEach(l => m.appendChild(el("p", {}, l)));
      (r.items || []).forEach(it => {
        const d = el("div", {class: "ai"});
        d.appendChild(el("b", {}, it.title)); d.appendChild(el("span", {}, it.detail));
        if (it.url && /^https?:\/\//.test(it.url)) { const a = el("a", {href: it.url, target: "_blank", rel: "noopener noreferrer"}, " Open link"); d.appendChild(a); }
        m.appendChild(d);
      });
      // "Show on map": moves the map to the answer's sport and place; on a phone the panel closes so the map is visible
      if (r.map && hooks && hooks.showOnMap) {
        const b = el("button", {type: "button", class: "askmap"}, r.map.label ? "Show " + r.map.label + " on the map" : "Show on map");
        b.addEventListener("click", () => { hooks.showOnMap(r.map); if (root.matchMedia && root.matchMedia("(max-width: 800px)").matches) open(false); });
        m.appendChild(b);
      }
      add(m);
      if (r.meta && r.meta.miss && hooks && hooks.feedback) addFeedback(r);
      if (r.chips && r.chips.length) addChips(r.chips);
    }
    // An unanswered question can be sent to us (only when the visitor presses the button). "That's wrong" style replies send the question before it.
    function addFeedback(r) {
      const text = r.kind === "support" ? prevQ : curQ;
      if (!text) return;
      const row = el("div", {class: "askchips"}), b = el("button", {type: "button"}, "Send this question to us");
      b.addEventListener("click", () => {
        const sent = hooks.feedback(text);
        row.replaceChildren(el("span", {class: "askfb"}, sent
          ? "Sent, thank you. It goes on our public to-do list on GitHub, without any of your details, and the answer goes into the map when we find it."
          : "Couldn't send from here (analytics is off or blocked). Ask us on GitHub instead."));
        if (!sent) { const a = el("a", {href: "https://github.com/abov/racketconnect/issues/new", target: "_blank", rel: "noopener noreferrer"}, " Ask on GitHub"); row.appendChild(a); }
      });
      row.appendChild(b);
      row.appendChild(el("span", {class: "askfb"}, " Shown on our public GitHub to-do list, without your details."));
      add(row);
    }
    // tappable next steps; only the newest row stays, so the log doesn't fill with stale buttons
    function addChips(list) {
      const chips = el("div", {class: "askchips"});
      list.forEach(t => { const b = el("button", {type: "button"}, t); b.addEventListener("click", () => go(t)); chips.appendChild(b); });
      add(chips);
    }
    let curQ = "", prevQ = "";
    function go(q) {
      if (!q.trim()) return;
      prevQ = curQ; curQ = q.trim();
      log.querySelectorAll(".askchips").forEach(n => n.remove());
      add(el("div", {class: "am me"}, q));
      // hooks.ready: the map loads addresses and links after the pins; answers wait for them (a no-op once loaded)
      Promise.resolve(hooks && hooks.ready ? hooks.ready() : null).then(() => {
        const r = ask.answer(q, ctx);
        // Optional AI rewrite (ADR 0061), off unless the page sets CC_PARSER_URL: only when the rules found nothing, never for off-topic, gear or about-the-site questions.
        if (root.CC_PARSER_URL && !r.meta.hit && !["refuse", "support", "gear", "learn", "product"].includes(r.kind)) return rewrite(q, ctx, r);
        render(r);
        if (hooks && hooks.answered) hooks.answered(r);   // counts only: reply kind, sport and place names from our lists; the question text leaves only via hooks.feedback, on a button press
      });
    }

    function rewrite(q, ctx, first) {   // one try: the helper service rewrites the words, our rules and data still answer
      add(el("div", {class: "am note"}, "I didn't match that, so I'm asking an AI helper to rephrase it. Your question is sent to our helper service and its AI provider (not stored), and the AI never supplies venue facts."));
      const done = r => { render(r); if (hooks && hooks.answered) hooks.answered(r); };
      fetch(root.CC_PARSER_URL, {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({q: q.slice(0, 300)})})
        .then(x => x.ok ? x.json() : {}).catch(() => ({}))
        .then(j => {
          const w = (j.rewrite || "").trim();
          if (!w || w.toLowerCase() === q.toLowerCase()) return done(first);
          const r = ask.answer(w, ctx);
          if (r.meta.hit) { r.lines = ["Read as: \u201c" + w + "\u201d (AI rephrase; the places below come from our data)."].concat(r.lines || []); done(r); } else done(first);
        });
    }

    function intro() {
      add(el("div", {class: "am note"}, "Prototype. Answers come only from our own venue data" + (root.CC_PARSER_URL ? "; an AI helper only rephrases questions the rules do not understand" : ", no AI model") + ". Ask about places to play, events, groups, how to try a sport, what is in the map view, how RacketConnect works, or the data itself (which cities have the most padel, how sure the names are, how many courts are mapped). Nothing is booked or paid here. Your sport and city are remembered in this browser only. If I can't answer, you can send the question to us; it is only sent when you press the button."));
      addChips(root.Ask.starters);
    }

    function open(on) {
      panel.hidden = !on; fab.hidden = on; fab.setAttribute("aria-expanded", on ? "true" : "false");
      if (on) { if (!log.firstChild) intro(); input.focus(); if (hooks && hooks.opened) hooks.opened(); } else fab.focus();
    }
    fab.addEventListener("click", () => open(true));
    close.addEventListener("click", () => open(false));
    panel.addEventListener("keydown", e => { if (e.key === "Escape") open(false); });
    form.addEventListener("submit", e => { e.preventDefault(); go(input.value); input.value = ""; });
    // ?ask on the map's address opens the box (old "Ask the data" links land here); ?ask=<question> also asks it
    return {open: () => open(true), ask: q => { open(true); go(String(q || "")); }};
  }

  root.AskWidget = {mount};
})(window);
