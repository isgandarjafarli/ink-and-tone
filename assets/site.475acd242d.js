// Ink & Tone website. Progressive enhancement only: every section reads and works without this.
const reduce = matchMedia("(prefers-reduced-motion: reduce)");
const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
document.documentElement.classList.add("js");

// Header: a hairline once the page scrolls, and light over light bands, dark over dark ones.
const header = $(".site-header");
if (header) {
  const bands = $$("#main > *, .site-footer");
  let queued = false;
  const update = () => {
    queued = false;
    header.classList.toggle("scrolled", scrollY > 8);
    const y = header.offsetHeight / 2;
    const band = bands.find((b) => { const r = b.getBoundingClientRect(); return r.top <= y && r.bottom > y; });
    header.classList.toggle("on-light", !!band && !band.classList.contains("night"));
  };
  const onScroll = () => { if (!queued) { queued = true; requestAnimationFrame(update); } };
  addEventListener("scroll", onScroll, { passive: true });
  addEventListener("resize", onScroll, { passive: true });
  update();
}

// The small-screen menu closes when a link is chosen, on Escape, and on a tap outside it.
const menu = $(".menu");
if (menu) {
  const close = () => { if (menu.open) menu.open = false; };
  menu.addEventListener("click", (e) => { if (e.target.closest("a")) close(); });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && menu.open) { close(); $("summary", menu).focus(); }
  });
  document.addEventListener("click", (e) => { if (!menu.contains(e.target)) close(); });
}

// Sections ease in once as they arrive; lists marked data-stagger bring their items in one by one.
const reveals = $$(".reveal");
if ("IntersectionObserver" in window && !reduce.matches) {
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
  }, { rootMargin: "0px 0px -10% 0px", threshold: 0.12 });
  for (const el of reveals) {
    if (el.getBoundingClientRect().top < innerHeight * 0.92) continue;
    el.classList.add("pending");
    if (el.hasAttribute("data-stagger")) {
      [...el.children].forEach((c, i) => { c.style.transitionDelay = `${i * 90}ms`; });
    }
    io.observe(el);
  }
}

const data = (id) => { try { return JSON.parse($("#" + id)?.textContent || "null"); } catch { return null; } };
function toneOf(s) {
  const marks = ["āēīōūǖ", "áéíóúǘ", "ǎěǐǒǔǚ", "àèìòùǜ"];
  for (const ch of s.normalize("NFC").toLowerCase()) for (let t = 0; t < 4; t++) if (marks[t].includes(ch)) return t + 1;
  return 5;
}
// Syllables are written together, with an apostrophe before a, o or e: yílùpíng’ān.
const joinMark = (s, i) => (i && /^[aoe]/i.test(s.normalize("NFD")) ? "’" : "") + s;
const joinPinyin = (p) => p.split(" ").map(joinMark).join("");
const toneSpans = (p) => p.split(" ").map((s, i) => {
  const span = document.createElement("span");
  span.className = "t" + toneOf(s);
  span.textContent = joinMark(s, i);
  return span;
});

// Hearing a word: only with a Chinese voice that is built into the device, so nothing is sent
// anywhere. Without one, the buttons stay hidden.
let voice = null;
const pickVoice = () => {
  if (!("speechSynthesis" in window)) return;
  const zh = speechSynthesis.getVoices().filter((v) => /^zh[-_](CN|Hans)/i.test(v.lang) && v.localService);
  voice = zh.find((v) => /Tingting|Ting-Ting|Lili|Yu-shu/i.test(v.name)) || zh[0] || null;
  $$(".say").forEach((b) => { b.hidden = !voice; });
};
const say = (text) => {
  if (!voice) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.voice = voice; u.lang = voice.lang; u.rate = 0.8;
  speechSynthesis.speak(u);
};
if ("speechSynthesis" in window) {
  pickVoice();
  speechSynthesis.addEventListener?.("voiceschanged", pickVoice);
  document.addEventListener("click", (e) => { const b = e.target.closest(".say"); if (b) say(b.dataset.say); });
}

// The live widget: like the large home screen widget, a new word arrives on a timer, ✓ marks the
// word known and → moves on. It pauses while pointed at or focused, and with reduced motion it
// only changes when asked.
const widget = $("#widget");
const words = data("hero-words");
if (widget && words?.length > 1) {
  const body = $(".wg-body", widget);
  const dots = $$(".wg-dots i", widget);
  const pause = $(".wg-pause", widget);
  const known = $(".wg-known", widget);
  const next = $(".wg-next", widget);
  const status = $(".wg-status", widget);
  const bar = $(".wg-progress i", widget);
  const dwell = 5200;
  widget.style.setProperty("--dwell", dwell + "ms");
  let i = 0, timer = null, paused = reduce.matches, hold = false, inView = false, visible = false;

  const fill = (w) => {
    $(".wg-word", body).textContent = w.s;
    $(".wg-meta .py", body).replaceChildren(...toneSpans(w.p));
    $(".wg-mean", body).textContent = w.m;
    const zh = $(".wg-zh", body);
    const at = w.zh.indexOf(w.s);
    if (at >= 0) {
      const b = document.createElement("b");
      b.textContent = w.s;
      zh.replaceChildren(w.zh.slice(0, at), b, w.zh.slice(at + w.s.length));
    } else zh.textContent = w.zh;
    $(".wg-zhpy", body).textContent = w.py;
    $(".wg-en", body).textContent = w.en;
    $(".wg-level", widget).textContent = "HSK " + w.level;
  };
  const restartBar = () => {
    widget.classList.remove("running");
    void bar.offsetWidth;
    if (!paused && !hold && visible) widget.classList.add("running");
  };
  const schedule = () => {
    clearTimeout(timer);
    restartBar();
    if (!paused && !hold && visible) timer = setTimeout(() => show(i + 1), dwell);
  };
  const show = (n) => {
    i = (n + words.length) % words.length;
    const swap = () => {
      fill(words[i]);
      dots.forEach((d, k) => d.classList.toggle("on", k === i));
      known.classList.remove("done");
      if (reduce.matches) { schedule(); return; }
      body.classList.remove("out");
      body.classList.add("in");
      void body.offsetWidth;
      body.classList.remove("in");
      schedule();
    };
    if (reduce.matches) swap();
    else { body.classList.add("out"); setTimeout(swap, 280); }
  };
  const setPaused = (p) => {
    paused = p;
    pause.setAttribute("aria-pressed", String(p));
    $(".visually-hidden", pause).textContent = p ? "Play the changing words" : "Pause the changing words";
    widget.classList.toggle("paused", p);
    schedule();
  };
  pause.addEventListener("click", () => setPaused(!paused));
  next.addEventListener("click", () => { status.textContent = ""; show(i + 1); });
  known.addEventListener("click", () => {
    known.classList.add("done");
    status.textContent = `${words[i].s} marked as known`;
    setTimeout(() => show(i + 1), reduce.matches ? 0 : 520);
  });
  const holdOn = () => { hold = true; clearTimeout(timer); widget.classList.add("paused"); };
  const holdOff = () => { hold = false; widget.classList.toggle("paused", paused); schedule(); };
  widget.addEventListener("pointerenter", holdOn);
  widget.addEventListener("pointerleave", holdOff);
  widget.addEventListener("focusin", holdOn);
  widget.addEventListener("focusout", (e) => { if (!widget.contains(e.relatedTarget)) holdOff(); });
  const seen = () => { visible = inView && !document.hidden; schedule(); };
  document.addEventListener("visibilitychange", seen);
  if ("IntersectionObserver" in window) {
    new IntersectionObserver((es) => { inView = es[0].isIntersecting; seen(); }, { threshold: 0.4 }).observe(widget);
  } else { inView = true; visible = !document.hidden; }
  for (const b of [pause, known, next]) b.hidden = false;
  setPaused(paused);
}

// Stroke order: the character writes itself once when it comes into view; Replay and the
// character buttons run it again. The strip under it lights each stroke as it is drawn.
const grid = $(".grid-card");
if (grid) {
  const replay = $(".replay", grid);
  const picker = $(".char-picker");
  let current = $(".strokes:not(.is-hidden)", grid);
  let timers = [];
  const strip = (ch) => $$(`.char-info[data-char="${ch}"] .strip li`);
  const run = (svg) => {
    timers.forEach(clearTimeout); timers = [];
    const paths = $$(".m", svg);
    const steps = strip(svg.dataset.char);
    steps.forEach((s) => s.classList.remove("lit"));
    svg.classList.remove("play");
    svg.classList.add("ready");
    void svg.getBoundingClientRect();
    if (reduce.matches) { svg.classList.remove("ready"); return; }
    let t = 0;
    paths.forEach((p, k) => {
      p.style.animationDelay = t + "ms";
      timers.push(setTimeout(() => { steps.forEach((s, j) => s.classList.toggle("lit", j === k)); }, t));
      t += 430;
    });
    timers.push(setTimeout(() => steps.forEach((s) => s.classList.remove("lit")), t + 300));
    svg.classList.add("play");
  };
  const choose = (ch) => {
    $$(".strokes", grid).forEach((s) => s.classList.toggle("is-hidden", s.dataset.char !== ch));
    $$(".char-info").forEach((s) => s.classList.toggle("is-hidden", s.dataset.char !== ch));
    $$("button", picker).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.char === ch)));
    current = $(`.strokes[data-char="${ch}"]`, grid);
    run(current);
  };
  replay.hidden = false;
  picker.hidden = false;
  replay.addEventListener("click", () => run(current));
  picker.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) choose(b.dataset.char); });
  if ("IntersectionObserver" in window && !reduce.matches) {
    current.classList.add("ready");
    const io = new IntersectionObserver((es) => {
      if (es.some((e) => e.isIntersecting)) { run(current); io.disconnect(); }
    }, { threshold: 0.5 });
    io.observe(grid);
  }
}

// "Try one": the app's tone question, playable here.
const quiz = $("#quiz");
const qs = data("quiz-words");
if (quiz && qs?.length) {
  const opts = $(".quiz-options", quiz);
  const status = $(".quiz-status", quiz);
  let n = 0, done = false;
  const render = () => {
    const q = qs[n % qs.length];
    done = false;
    quiz.classList.remove("right", "wrong");
    $(".quiz-word", quiz).textContent = q.s;
    $(".quiz-mean", quiz).textContent = q.m;
    status.textContent = "";
    opts.replaceChildren(...q.options.map((o) => {
      const b = document.createElement("button");
      b.type = "button";
      b.lang = "zh-Latn-pinyin";
      b.append(...toneSpans(o));
      b.dataset.value = o;
      return b;
    }));
  };
  opts.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b || done) return;
    const q = qs[n % qs.length];
    const keyboard = opts.contains(document.activeElement) && b.matches(":focus-visible");
    done = true;
    const right = b.dataset.value === q.answer;
    for (const x of $$("button", opts)) {
      x.disabled = true;
      if (x.dataset.value === q.answer) x.classList.add("is-right");
    }
    if (!right) b.classList.add("is-wrong");
    quiz.classList.add(right ? "right" : "wrong");
    status.textContent = right ? "That’s it." : `It’s ${joinPinyin(q.answer)}.`;
    say(q.s);
    setTimeout(() => { n++; render(); if (keyboard) opts.querySelector("button")?.focus({ preventScroll: true }); }, right ? 1300 : 2200);
  });
  render();
  quiz.hidden = false;
}

// Press kit: copy a description to the clipboard.
if (navigator.clipboard) {
  for (const b of $$(".copy")) {
    b.hidden = false;
    b.addEventListener("click", async () => {
      const text = $$("p", b.closest(".blurb")).map((p) => p.textContent.trim()).join("\n\n");
      const label = $("span", b);
      try { await navigator.clipboard.writeText(text); label.textContent = "Copied"; }
      catch { label.textContent = "Select and copy"; }
      setTimeout(() => { label.textContent = "Copy"; }, 1800);
    });
  }
}

// Contact form: a link such as support/?topic=press#contact arrives with that topic chosen.
const topicSelect = $("#c-topic");
if (topicSelect) {
  const want = new URLSearchParams(location.search).get("topic");
  const option = want && $$("option", topicSelect).find((o) => o.dataset.topic === want);
  if (option) option.selected = true;
}
