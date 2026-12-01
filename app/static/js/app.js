/* Tend — progressive enhancement. Every core flow works with plain forms;
   this file adds charts, streaming chat and guided exercises. */
(() => {
  "use strict";
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  const csrf = () => document.body.dataset.csrf;
  const h = (tag, attrs = {}, ...kids) => {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === "class") el.className = v; else if (k === "text") el.textContent = v; else el.setAttribute(k, v);
    }
    kids.flat().forEach(k => k != null && el.append(k));
    return el;
  };
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.documentElement.classList.remove("no-js");

  /* ---------- small behaviours ---------- */
  $$("input[type=range][data-output]").forEach(r => {
    const out = $(`output[data-for="${r.id}"]`);
    const sync = () => out && (out.textContent = r.value);
    r.addEventListener("input", sync); sync();
  });
  $$("form[data-confirm]").forEach(f => f.addEventListener("submit", e => {
    if (!confirm(f.dataset.confirm)) e.preventDefault();
  }));
  $$("[data-history-back]").forEach(b => b.addEventListener("click", () => history.back()));

  /* ---------- mood chart ---------- */
  $$("svg.chart[data-series]").forEach(svg => {
    const data = JSON.parse(svg.dataset.series);
    const W = Math.max(280, Math.round(svg.getBoundingClientRect().width) || 600), H = 180, P = { l: 26, r: 10, t: 12, b: 24 };
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const ns = "http://www.w3.org/2000/svg";
    const el = (t, a) => { const n = document.createElementNS(ns, t); for (const k in a) n.setAttribute(k, a[k]); svg.append(n); return n; };
    const x = i => P.l + (i * (W - P.l - P.r)) / Math.max(1, data.length - 1);
    const y = v => P.t + ((5 - v) * (H - P.t - P.b)) / 4;
    [1, 3, 5].forEach(v => { el("line", { x1: P.l, x2: W - P.r, y1: y(v), y2: y(v), class: "grid-line" }); const t = el("text", { x: 4, y: y(v) + 4, class: "axis" }); t.textContent = v; });
    const pts = data.map((d, i) => d.mood == null ? null : [x(i), y(d.mood), d.mood]).filter(Boolean);
    if (pts.length >= 2) {
      const path = pts.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" ");
      el("path", { d: `${path} L${pts.at(-1)[0]} ${H - P.b} L${pts[0][0]} ${H - P.b} Z`, class: "area" });
      const line = el("path", { d: path, class: "line" });
      if (!reduceMotion && line.getTotalLength) {
        const len = line.getTotalLength();
        line.style.strokeDasharray = len; line.style.strokeDashoffset = len;
        line.getBoundingClientRect();
        line.style.transition = "stroke-dashoffset 1.1s cubic-bezier(.2,.7,.2,1)"; line.style.strokeDashoffset = 0;
      }
    }
    pts.forEach(p => { const c = el("circle", { cx: p[0], cy: p[1], r: 4.5, class: "dot" }); c.style.fill = `var(--m${Math.round(p[2])})`; });
    const fmt = s => new Date(s + "T12:00").toLocaleDateString("en-GB", { day: "numeric", month: "short" });
    [[0, "start"], [data.length - 1, "end"]].forEach(([i, anchor]) => { const t = el("text", { x: x(i), y: H - 6, class: "axis", "text-anchor": anchor }); t.textContent = fmt(data[i].day); });
  });

  /* ---------- onboarding ---------- */
  const onb = $("[data-onboarding]");
  if (onb) {
    const steps = $$("[data-step]", onb);
    let i = 0;
    const back = $("[data-back]", onb), next = $("[data-next]", onb), finish = $("[data-finish]", onb), skip = $("[data-skip-all]", onb);
    const show = () => {
      steps.forEach((s, k) => s.classList.toggle("active", k === i));
      $("[data-progress]", onb).style.width = `${((i + 1) / steps.length) * 100}%`;
      $("[data-step-label]", onb).textContent = `Step ${i + 1} of ${steps.length}`;
      back.hidden = i === 0; next.hidden = i === steps.length - 1; finish.hidden = i !== steps.length - 1;
      skip.textContent = i === steps.length - 1 ? "Skip" : "Skip this step";
      const hdr = $("h1", steps[i]); hdr && hdr.focus && (hdr.tabIndex = -1, hdr.focus({ preventScroll: true }));
    };
    next.addEventListener("click", () => { i = Math.min(i + 1, steps.length - 1); show(); });
    back.addEventListener("click", () => { i = Math.max(i - 1, 0); show(); });
    skip.addEventListener("click", e => { if (i < steps.length - 1) { e.preventDefault(); i++; show(); } });
    show();
  }

  /* ---------- journal ---------- */
  const shuffle = $("[data-shuffle]");
  if (shuffle) {
    const prompts = JSON.parse($("[data-prompts]").textContent);
    let k = 0;
    shuffle.addEventListener("click", () => {
      k = (k + 1) % prompts.length;
      $("[data-prompt-text]").textContent = prompts[k];
      $("[data-prompt-input]").value = prompts[k];
    });
  }
  // Drafts live in sessionStorage (this tab only) — never persisted on shared devices.
  $$("form[data-draft]").forEach(form => {
    const key = "tend-draft:" + form.dataset.draft;
    const fields = $$("textarea, input[type=text]", form);
    try {
      const saved = JSON.parse(sessionStorage.getItem(key) || "null");
      if (saved) fields.forEach(f => { if (!f.value && saved[f.name]) f.value = saved[f.name]; });
    } catch { /* ignore */ }
    let t;
    form.addEventListener("input", () => {
      clearTimeout(t);
      t = setTimeout(() => {
        sessionStorage.setItem(key, JSON.stringify(Object.fromEntries(fields.map(f => [f.name, f.value]))));
        const st = $("[data-draft-status]", form); st && (st.textContent = "Draft kept in this tab.");
      }, 400);
    });
    form.addEventListener("submit", () => sessionStorage.removeItem(key));
  });

  /* ---------- companion ---------- */
  const chat = $("[data-chat]");
  if (chat) {
    const log = $("[data-log]", chat), form = $("[data-composer]", chat), input = $("#msg", form), btn = $("button", form);
    let convId = chat.dataset.conversation || null;
    const scroll = () => { log.scrollTop = log.scrollHeight; };
    scroll();
    const grow = () => { input.style.height = "auto"; input.style.height = Math.min(input.scrollHeight, 180) + "px"; };
    input.addEventListener("input", grow);
    input.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); } });
    $$("[data-starter]", chat).forEach(b => b.addEventListener("click", () => { input.value = b.textContent; form.requestSubmit(); }));

    const crisisBox = p => h("section", { class: "support", role: "alert" },
      h("h2", { text: "You don't have to handle this alone" }),
      h("p", { text: `${p.message} If you're in immediate danger, call ${p.resources.emergency} now.` }),
      h("div", { class: "lines" }, p.resources.lines.map(([name, how, desc, href]) =>
        h("a", { class: "line", href }, h("div", {}, h("strong", { text: name }), h("span", { text: desc })), h("b", { text: how })))),
      h("p", { class: "small muted" }, "More options on the ", h("a", { href: "/help", text: "help page" }), "."));

    form.addEventListener("submit", async e => {
      e.preventDefault();
      const text = input.value.trim();
      if (!text || btn.disabled) return;
      $("[data-welcome]", log)?.remove();
      log.append(h("div", { class: "msg user", text }));
      input.value = ""; grow(); btn.disabled = true;
      const typing = h("div", { class: "msg assistant typing", "aria-label": "Tend is writing" }, h("span"), h("span"), h("span"));
      log.append(typing); scroll();
      let bubble = null;
      try {
        const res = await fetch("/api/companion/send", {
          method: "POST", headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf() },
          body: JSON.stringify({ message: text, conversation_id: convId }),
        });
        if (!res.ok || !res.body) throw new Error((await res.json().catch(() => ({}))).error || "Something went wrong.");
        const reader = res.body.getReader(), dec = new TextDecoder();
        let buf = "";
        for (;;) {
          const { value, done } = await reader.read();
          if (done) break;
          buf += dec.decode(value, { stream: true });
          let idx;
          while ((idx = buf.indexOf("\n\n")) >= 0) {
            const line = buf.slice(0, idx); buf = buf.slice(idx + 2);
            if (!line.startsWith("data: ")) continue;
            const ev = JSON.parse(line.slice(6));
            if (ev.type === "meta") {
              if (!convId) { convId = ev.conversation_id; history.replaceState(null, "", "/companion?c=" + convId); }
            } else if (ev.type === "crisis") {
              log.insertBefore(crisisBox(ev), typing);
            } else if (ev.type === "text") {
              if (!bubble) { typing.remove(); bubble = h("div", { class: "msg assistant" }); log.append(bubble); }
              bubble.textContent += ev.text;
            } else if (ev.type === "error") {
              typing.remove(); log.append(h("div", { class: "msg note", text: ev.message }));
            }
            scroll();
          }
        }
      } catch (err) {
        log.append(h("div", { class: "msg note", text: err.message || "Couldn't send. Please try again." }));
      } finally {
        typing.remove(); btn.disabled = false; input.focus(); scroll();
        const u = $("[data-usage]"); if (u) { const [a, b] = u.textContent.split("/"); u.textContent = `${parseInt(a, 10) + 1}/${b}`; }
      }
    });
  }

  /* ---------- toolkit runner ---------- */
  const toolEl = $("[data-tool]");
  if (toolEl) {
    const tool = JSON.parse($("[data-tool-json]", toolEl).textContent);
    const stage = $("[data-stage]", toolEl);
    let sessionId = null, timers = [];
    const clear = () => { timers.forEach(clearTimeout); timers = []; };
    const wait = (ms) => new Promise(r => timers.push(setTimeout(r, ms)));
    const set = (...nodes) => { stage.replaceChildren(...nodes); };
    const api = (body) => fetch(`/api/tools/${tool.slug}/complete`, { method: "POST", headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf() }, body: JSON.stringify(body) }).then(r => r.json());

    let stressBefore = null;

    // 0–10 stress scale; resolves with a number, or null if skipped.
    const askStress = (heading, sub) => new Promise(resolve => {
      const grid = h("div", { class: "stress-scale", role: "group", "aria-label": "Stress from 0, calm, to 10, very stressed" },
        Array.from({ length: 11 }, (_, n) => {
          const b = h("button", { type: "button", class: "stress-btn", text: String(n), "aria-label": `${n} out of 10` });
          b.style.setProperty("--s", n / 10);
          b.addEventListener("click", () => resolve(n));
          return b;
        }));
      const skip = h("button", { type: "button", class: "btn btn-quiet btn-sm", text: "Skip" });
      skip.addEventListener("click", () => resolve(null));
      set(h("div", { class: "eyebrow", text: "Quick check" }), h("h2", { text: heading }), h("p", { class: "muted", text: sub }),
          grid, h("div", { class: "range-row stress-ends" }, h("span", { text: "0 · Calm" }), h("span", { text: "10 · Very stressed" })),
          h("div", { style: "margin-top:14px" }, skip));
      grid.firstChild.focus();
    });

    const finish = async (extra) => {
      clear();
      let stressAfter = null;
      if (stressBefore !== null) {
        stressAfter = await askStress("And how stressed or tense do you feel now?", "Just your honest sense of it. There's no right answer.");
      }
      const r = await api({ stress_before: stressBefore, stress_after: stressAfter }); sessionId = r.session_id;
      const fb = h("div", { class: "row", style: "justify-content:center" });
      const thanks = h("p", { class: "muted small", "aria-live": "polite" });
      [["It helped", true], ["Not really", false]].forEach(([label, v]) => {
        const b = h("button", { class: "btn btn-ghost btn-sm", text: label });
        b.addEventListener("click", async () => { await api({ session_id: sessionId, helpful: v }); fb.remove(); thanks.textContent = v ? "Good to know — we'll suggest it more." : "Thanks — we'll try something different next time."; });
        fb.append(b);
      });
      let change = "";
      if (stressBefore !== null && stressAfter !== null) {
        const d = stressBefore - stressAfter;
        const msg = d > 0 ? `Your stress went from ${stressBefore} to ${stressAfter} — down ${d}.`
          : d < 0 ? `Your stress went from ${stressBefore} to ${stressAfter}. That happens — some exercises suit some moments better than others.`
          : `Your stress stayed at ${stressAfter}. Sometimes the effect comes a little later.`;
        change = h("div", { class: "card soft effect-card" },
          h("div", { class: "stress-compare", "aria-hidden": "true" },
            h("span", { class: "stress-pill", text: String(stressBefore) }), h("span", { class: "muted", text: "→" }), h("span", { class: "stress-pill after", text: String(stressAfter) })),
          h("p", { text: msg, style: "margin:8px 0 0" }),
          r.effect && r.effect.n > 1 ? h("p", { class: "small muted", text: r.effect.text, style: "margin:6px 0 0" }) : "");
      }
      set(h("h2", { text: "Well done for pausing." }), change || h("p", { class: "muted", text: "Notice how you feel now, compared to a few minutes ago." }),
          h("p", { class: "label", text: "Did this help?" }), fb, thanks, extra || "",
          h("div", { class: "row", style: "justify-content:center;margin-top:18px" },
            h("a", { class: "btn btn-quiet", href: "/toolkit", text: "Back to toolkit" }), h("a", { class: "btn btn-quiet", href: "/mood", text: "Check in" })));
    };

    const runBreathing = async () => {
      const ring = h("div", { class: "ring" }), label = h("span"), count = h("span", { class: "count" });
      const stop = h("button", { class: "btn btn-ghost btn-sm", text: "Finish early" });
      const dots = h("div", { class: "progress-dots" }, Array.from({ length: tool.cycles }, () => h("i")));
      set(h("div", { class: "breath", "aria-live": "polite" }, ring, h("div", { class: "core" }, label, count)), dots, stop);
      let stopped = false;
      stop.addEventListener("click", () => { stopped = true; finish(); });
      for (let c = 0; c < tool.cycles && !stopped; c++) {
        for (const [phase, secs] of tool.pattern) {
          if (stopped) return;
          label.textContent = phase;
          const scale = phase.startsWith("Breathe in") ? 1 : phase.startsWith("Breathe out") ? 0.55 : null;
          if (scale !== null) { ring.style.transitionDuration = reduceMotion ? "0s" : secs + "s"; ring.style.transform = `scale(${scale})`; }
          for (let s = secs; s > 0 && !stopped; s--) { count.textContent = s; await wait(1000); }
        }
        dots.children[c]?.classList.add("on");
      }
      if (!stopped) finish();
    };

    const runSteps = async () => {
      const steps = tool.steps;
      let i = 0;
      const draw = () => {
        clear();
        const [title, text, secs] = steps[i];
        const nextBtn = h("button", { class: "btn btn-primary", text: i === steps.length - 1 ? "Finish" : "Next" });
        const timerTxt = h("p", { class: "small muted" });
        nextBtn.addEventListener("click", () => { i++; i < steps.length ? draw() : finish(); });
        set(h("div", { class: "progress-dots" }, steps.map((_, k) => h("i", { class: k <= i ? "on" : "" }))),
            h("div", { class: "eyebrow", text: title }), h("p", { class: "step-text", text }), timerTxt,
            h("div", { class: "row", style: "justify-content:center" }, nextBtn));
        nextBtn.focus();
        if (secs) {
          let left = secs;
          const tick = () => { timerTxt.textContent = left > 0 ? `Take about ${left}s — or move on whenever you're ready.` : "Whenever you're ready."; if (left-- > 0) timers.push(setTimeout(tick, 1000)); };
          tick();
        }
      };
      draw();
    };

    const runGrounding = () => {
      let i = 0;
      const draw = () => {
        const [n, what] = tool.steps[i];
        const inputs = Array.from({ length: Number(n) }, (_, k) => h("input", { type: "text", placeholder: `${k + 1}.`, "aria-label": `${what} ${k + 1}`, style: "max-width:320px;margin:4px auto;display:block" }));
        const nextBtn = h("button", { class: "btn btn-primary", text: i === tool.steps.length - 1 ? "Finish" : "Next" });
        nextBtn.addEventListener("click", () => { i++; i < tool.steps.length ? draw() : finish(); });
        set(h("div", { class: "ground-big", text: n }), h("p", { class: "step-text", text: `Notice ${n} ${what}.` }),
            h("p", { class: "small muted", text: "Type them if it helps, or just notice. Nothing is saved." }), ...inputs,
            h("div", { style: "margin-top:18px" }, nextBtn));
        inputs[0]?.focus();
      };
      draw();
    };

    const runReframe = () => {
      const areas = tool.fields.map(([key, label]) => [key, label, h("textarea", { id: "f-" + key, rows: 3 })]);
      const done = h("button", { class: "btn btn-primary", text: "Done" });
      set(h("div", { style: "text-align:left;width:min(560px,100%)" },
          areas.map(([key, label, ta]) => h("div", { class: "field" }, h("label", { for: "f-" + key, text: label }), ta)),
          h("p", { class: "small muted", text: "This stays on your screen unless you choose to save it to your journal." }), done));
      done.addEventListener("click", () => {
        const body = areas.filter(([, , ta]) => ta.value.trim()).map(([, label, ta]) => `## ${label}\n${ta.value.trim()}`).join("\n\n");
        let extra = "";
        if (body) {
          const f = h("form", { method: "post", action: "/journal", style: "margin-top:16px" },
            h("input", { type: "hidden", name: "csrf", value: csrf() }), h("input", { type: "hidden", name: "kind", value: "free" }),
            h("input", { type: "hidden", name: "title", value: tool.name }), h("input", { type: "hidden", name: "body", value: body }),
            h("button", { class: "btn btn-ghost btn-sm", type: "submit", text: "Save this to my journal" }));
          extra = f;
        }
        finish(extra);
      });
      areas[0][2].focus();
    };

    $("[data-start]", stage).addEventListener("click", async () => {
      stressBefore = await askStress("Before you start: how stressed or tense do you feel?", "This lets Tend show you which exercises actually help you. Skip if you'd rather not.");
      ({ breathing: runBreathing, steps: runSteps, grounding: runGrounding, reframe: runReframe })[tool.kind]();
    });
  }

  /* ---------- personality questionnaire: 10 statements per page ---------- */
  const quiz = $("form[data-quiz]");
  if (quiz) {
    const qs = $$("[data-q]", quiz), PER = 10, pages = Math.ceil(qs.length / PER);
    const back = $("[data-quiz-back]", quiz), next = $("[data-quiz-next]", quiz), submit = $("[data-quiz-submit]", quiz);
    const prog = $("[data-quiz-progress]");
    const answered = q => !!$("input:checked", q);
    // Start on the page holding the first unanswered statement (e.g. after a server-side "missing" redirect).
    let page = Math.max(0, Math.floor(qs.findIndex(q => !answered(q)) / PER));
    quiz.classList.add("js-quiz");
    prog.hidden = false;
    const update = () => {
      const done = qs.filter(answered).length;
      $("[data-quiz-bar]").style.width = `${(done / qs.length) * 100}%`;
      $("[data-quiz-count]").textContent = `${done} of ${qs.length} answered`;
      $("[data-quiz-label]").textContent = `Page ${page + 1} of ${pages}`;
      next.disabled = !qs.slice(page * PER, page * PER + PER).every(answered);
      submit.disabled = done < qs.length;
    };
    const show = (focus) => {
      qs.forEach((q, i) => q.classList.toggle("on-page", Math.floor(i / PER) === page));
      back.hidden = page === 0;
      next.hidden = page === pages - 1;
      submit.hidden = page !== pages - 1;
      update();
      if (focus) {
        window.scrollTo({ top: 0, behavior: reduceMotion ? "auto" : "smooth" });
        $("input", qs[page * PER])?.focus({ preventScroll: true });
      }
    };
    quiz.addEventListener("change", e => {
      const q = e.target.closest("[data-q]");
      if (!q) return;
      q.classList.add("answered");
      update();
    });
    next.addEventListener("click", () => { page = Math.min(page + 1, pages - 1); show(true); });
    back.addEventListener("click", () => { page = Math.max(page - 1, 0); show(true); });
    quiz.addEventListener("submit", e => {
      const first = qs.find(q => !answered(q));
      if (first) { e.preventDefault(); page = Math.floor(qs.indexOf(first) / PER); show(true); }
    });
    show(false);
  }
})();
