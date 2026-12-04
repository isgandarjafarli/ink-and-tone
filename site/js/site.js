// Ink & Tone website. Progressive enhancement only: every section reads and works without this.
const reduce = matchMedia("(prefers-reduced-motion: reduce)");
const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
document.documentElement.classList.add("js");

// Header: a hairline once the page scrolls.
const header = $(".site-header");
if (header) {
  const onScroll = () => header.classList.toggle("scrolled", scrollY > 8);
  addEventListener("scroll", onScroll, { passive: true });
  onScroll();
}

// Sections ease in once as they arrive.
const reveals = $$(".reveal");
if ("IntersectionObserver" in window && !reduce.matches) {
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
  for (const el of reveals) {
    if (el.getBoundingClientRect().top > innerHeight) { el.classList.add("pending"); io.observe(el); }
    else el.classList.add("in");
  }
} else reveals.forEach((el) => el.classList.add("in"));

const data = (id) => { try { return JSON.parse($("#" + id)?.textContent || "null"); } catch { return null; } };
const toneSpans = (p) => p.split(" ").map((s) => {
  const span = document.createElement("span");
  span.className = "t" + toneOf(s);
  span.textContent = s;
  return span;
});
function toneOf(s) {
  const marks = ["āēīōūǖ", "áéíóúǘ", "ǎěǐǒǔǚ", "àèìòùǜ"];
  for (const ch of s.normalize("NFC").toLowerCase()) for (let t = 0; t < 4; t++) if (marks[t].includes(ch)) return t + 1;
  return 5;
}

// The hero's lock screen widget: today's word changes every few seconds, like the real one.
const card = $("#word-card");
const words = data("hero-words");
if (card && words?.length > 1) {
  const pause = $(".wc-pause", card);
  const body = $(".wc-body", card);
  const dots = $$(".wc-dots i", card);
  let i = 0, timer = null, paused = reduce.matches, hovering = false;
  const show = (n) => {
    i = (n + words.length) % words.length;
    const w = words[i];
    body.classList.add("swap");
    setTimeout(() => {
      $(".wc-word", body).textContent = w.s;
      const py = $(".wc-meta .py", body);
      py.replaceChildren(...toneSpans(w.p));
      $(".wc-mean", body).textContent = w.m.split(";")[0];
      $(".wc-zh", body).textContent = w.zh;
      $(".wc-en", body).textContent = w.en;
      dots.forEach((d, k) => d.classList.toggle("on", k === i));
      body.classList.remove("swap");
    }, reduce.matches ? 0 : 220);
  };
  const tick = () => { if (!paused && !hovering && !document.hidden) show(i + 1); };
  const setPaused = (p) => {
    paused = p;
    pause.setAttribute("aria-pressed", String(p));
    $(".visually-hidden", pause).textContent = p ? "Play the changing words" : "Pause the changing words";
    pause.classList.toggle("is-paused", p);
  };
  pause.hidden = false;
  pause.addEventListener("click", () => setPaused(!paused));
  card.addEventListener("pointerenter", () => { hovering = true; });
  card.addEventListener("pointerleave", () => { hovering = false; });
  card.addEventListener("focusin", () => { hovering = true; });
  card.addEventListener("focusout", () => { hovering = false; });
  setPaused(paused);
  timer = setInterval(tick, 4200);
}

// Stroke order: the character writes itself once when it comes into view; Replay and the
// character buttons run it again.
const grid = $(".grid-card");
if (grid) {
  const replay = $(".replay", grid);
  const picker = $(".char-picker");
  let current = $(".strokes:not(.is-hidden)", grid);
  const run = (svg) => {
    const paths = $$(".m", svg);
    svg.classList.remove("play");
    svg.classList.add("ready");
    void svg.getBoundingClientRect();
    if (reduce.matches) { svg.classList.remove("ready"); return; }
    let t = 0;
    paths.forEach((p) => { p.style.animationDelay = t + "ms"; t += 430; });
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

// Tone contours draw when a card is pointed at or focused.
$$(".tone").forEach((t) => {
  const on = () => t.classList.add("drawn");
  t.addEventListener("pointerenter", on);
  t.addEventListener("focusin", on);
});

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
    done = true;
    const right = b.dataset.value === q.answer;
    for (const x of $$("button", opts)) {
      x.disabled = true;
      if (x.dataset.value === q.answer) x.classList.add("is-right");
    }
    if (!right) b.classList.add("is-wrong");
    quiz.classList.add(right ? "right" : "wrong");
    status.textContent = right ? "That’s it." : `It’s ${q.answer}.`;
    say(q.s);
    setTimeout(() => { n++; render(); }, right ? 1300 : 2200);
  });
  render();
  quiz.hidden = false;
}
