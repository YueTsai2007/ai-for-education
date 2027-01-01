"use strict";
const $ = (s) => document.querySelector(s),
  all = (s) => Array.from(document.querySelectorAll(s));
const pages = all("main .slides>section"),
  main = $("main"),
  toc = $("#toc");
let index = 0,
  deck,
  reading = false,
  // A short page or an object near the end need not reach the viewport top.
  // Preserve an explicit destination at the position the browser *actually*
  // reached; free scrolling to another position resumes viewport tracking.
  routedScrollTop = null;
function readingPageTop(p) {
  return p.getBoundingClientRect().top - main.getBoundingClientRect().top - main.clientTop;
}
function menu(open) {
  toc.hidden = !open;
  $("#menu").setAttribute("aria-expanded", String(open));
}
function mark(i) {
  index = i;
  pages.forEach((p, j) => p.classList.toggle("active", j === i));
  all("#toc a").forEach((a, j) =>
    j === i
      ? a.setAttribute("aria-current", "page")
      : a.removeAttribute("aria-current"),
  );
  $("#prev").disabled = i === 0;
  $("#next").disabled = i === pages.length - 1;
  $("#count").textContent = i + 1 + " / " + pages.length;
  // Announce only the public page heading and position, never the full text
  // of a slide whose closed answer panels may not have been revealed.
  const title = pages[i].querySelector(":scope > article > h1").textContent;
  const summary = "第 " + (i + 1) + " 页，共 " + pages.length + " 页：" + title;
  const announcement = $("#course-page-announcement");
  if (announcement && announcement.textContent !== summary) announcement.textContent = summary;
  if (deck && deck.isReady() && deck.getIndices().h !== i) deck.slide(i);
  for (const p of pages) {
    p.inert = !reading && p !== pages[i];
    if (reading || p === pages[i]) {
      p.removeAttribute("hidden");
      p.removeAttribute("aria-hidden");
    }
  }
  document.dispatchEvent(new Event("coursechange"));
}
function go(i, record = true) {
  if (i < 0 || i >= pages.length) return;
  menu(false);
  const dir = Math.sign(i - index);
  mark(i);
  if (dir && !reading) {
    const content = pages[i].querySelector("article");
    for (const child of content.children)
      Presentation.ease(child, dir, child.tagName === "H1" ? 9 : 15);
  }
  if (record && location.hash !== "#" + pages[i].id)
    history.pushState(null, "", "#" + pages[i].id);
  main.scrollTop = reading ? main.scrollTop + readingPageTop(pages[i]) : 0;
  routedScrollTop = reading ? main.scrollTop : null;
}
// A page hash changes the slide; an object hash opens its owner slide and
// then reveals the object. A same-document SVG <use> is not a navigation link.
function destination(hash) {
  if (!hash || hash === "#") return null;
  let id;
  try { id = decodeURIComponent(hash.slice(1)); } catch { return null; }
  const target = document.getElementById(id);
  if (!target) return null;
  const owner = target.closest("main .slides > section");
  const page = owner ? pages.indexOf(owner) : -1;
  return page < 0 ? null : { target, page, owner };
}
function openDestination(hash, record = false) {
  const dest = destination(hash);
  if (!dest) return false;
  if (record && location.hash !== hash) history.pushState(null, "", hash);
  go(dest.page, false);
  if (dest.target !== dest.owner) {
    for (let el = dest.target; el && el !== dest.owner; el = el.parentElement)
      if (el.tagName === "DETAILS") el.open = true;
    const t = dest.target;
    if (!t.hasAttribute("tabindex") && !t.matches("a[href],button,input,select,textarea,summary"))
      t.setAttribute("tabindex", "-1");
    t.focus?.({preventScroll: true});
    t.scrollIntoView({block: "nearest", inline: "nearest", behavior: "instant"});
    if (reading) routedScrollTop = main.scrollTop;
  }
  return true;
}
function route() {
  if (!openDestination(location.hash)) go(0, false);
}
window.addEventListener("hashchange", route);
window.addEventListener("popstate", route);
function handleCourseLink(e) {
  if (e.defaultPrevented || e.button !== 0 || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
  const a = e.target.closest?.("a");
  if (!a || a.hasAttribute("download") ||
      (a.hasAttribute("target") && a.getAttribute("target") !== "_self")) return;
  const hash = a.getAttribute("href") || a.getAttributeNS("http://www.w3.org/1999/xlink", "href");
  if (hash?.startsWith("#") && openDestination(hash, true)) e.preventDefault();
}
// Handle authored links before Reveal's own slides-level hash listener. Also
// handle the TOC, which lives outside the slides; ignore already-handled events.
main.querySelector(".slides").addEventListener("click", handleCourseLink);
document.addEventListener("click", handleCourseLink);
$("#menu").onclick = () => menu(toc.hidden);
$("#next").onclick = () => go(index + 1);
$("#prev").onclick = () => go(index - 1);
$("#mode").onclick = () => {
  reading = !reading;
  document.body.classList.toggle("reading", reading);
  $("#mode").textContent = reading ? "分页演示" : "连续阅读";
  go(index, false);
};
main.addEventListener("scroll", () => {
  if (!reading) return;
  // A scroll event from go()/scrollIntoView() arrives later; it must not
  // overwrite the owner just selected by a link, TOC entry or history route.
  if (routedScrollTop !== null && Math.abs(main.scrollTop - routedScrollTop) < 0.5) return;
  routedScrollTop = null;
  const limit = main.scrollHeight - main.clientHeight;
  const i = limit > 1 && main.scrollTop >= limit - 1
    ? pages.length - 1
    : pages.reduce((n, p, j) => readingPageTop(p) <= 60 ? j : n, 0);
  if (i !== index) mark(i);
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") menu(false);
});
function advance(direction) {
  const blocks = Array.from(
    pages[index].querySelectorAll("details[data-build]"),
  );
  const next =
    direction > 0
      ? blocks.find((d) => !d.open)
      : blocks.reverse().find((d) => d.open);
  if (next) {
    next.open = direction > 0;
    if (direction > 0)
      Presentation.ease(next.querySelector(".eq, p"), 1, 9, 230);
    next.scrollIntoView({
      block: "nearest",
      behavior: Presentation.reduced.matches ? "instant" : "smooth",
    });
    return;
  }
  go(index + direction);
}
const printClosed = new Set();
window.addEventListener("beforeprint", () => {
  printClosed.clear();
  document.documentElement.dataset.printExpanded = "1";
  for (const d of all("details")) {
    if (!d.open) {
      printClosed.add(d);
      d.open = true;
    }
  }
});
window.addEventListener("afterprint", () => {
  for (const d of printClosed) d.open = false;
  printClosed.clear();
  delete document.documentElement.dataset.printExpanded;
});
Presentation.bind({
  area: main,
  enabled: () => !reading && toc.hidden,
  move: advance,
});
route();
if (window.Reveal) {
  const revealRoot = main.querySelector(".reveal");
  // Reveal 5.x's getStatusText includes text in closed <details> and can
  // announce unattempted answers to AT. Provide its expected status node in
  // advance, but remove it from the accessibility tree and disable live
  // delivery. Our page announcement above is independent of Reveal.
  const privateStatus = document.createElement("div");
  privateStatus.className = "aria-status";
  privateStatus.hidden = true;
  privateStatus.setAttribute("aria-hidden", "true");
  privateStatus.setAttribute("aria-live", "off");
  revealRoot.prepend(privateStatus);
  deck = new Reveal(revealRoot, {
    controls: false,
    progress: false,
    keyboard: false,
    touch: false,
    disableLayout: true,
    overview: false,
    hash: false,
    transition: "none",
    embedded: true,
    autoAnimate: false,
    help: false,
  });
  deck.initialize().then(route);
}
for (const b of all("[data-feedback]")) {
  if (!b.hasAttribute("aria-pressed")) b.setAttribute("aria-pressed", "false");
  b.onclick = () => {
    const group = b.parentElement;
    for (const option of group.querySelectorAll("[data-feedback]"))
      option.setAttribute("aria-pressed", String(option === b));
    const status = group.querySelector("[role=status]");
    status.textContent = b.dataset.feedback;
    status.classList.toggle("ok", b.dataset.correct === "true");
    status.classList.toggle("warn", b.dataset.correct === "false");
    const topic = group.dataset.topic;
    if (topic) {
      const echo = document.querySelector(`[data-echo="${topic}"]`);
      if (echo) {
        echo.textContent =
          "你在本章开头的预测：「" +
          b.textContent.trim() +
          "」— 现在用下方实验验证这一判断。";
        echo.hidden = false;
      }
    }
  };
}
for (const f of all("form[data-answer]")) {
  let tries = 0;
  f.onsubmit = (e) => {
    e.preventDefault();
    const x = f.querySelector("input").valueAsNumber;
    const target = Number(f.dataset.answer);
    const tol = Number(f.dataset.tolerance || 0);
    const ok = Math.abs(x - target) <= tol + 1e-10;
    const status = f.querySelector("[role=status]");
    status.classList.toggle("ok", ok);
    status.classList.toggle("warn", !ok);
    if (ok) {
      tries = 0;
      const msg = f.dataset.ok || "正确。再解释一下计算中哪些量保持不变。";
      status.textContent = msg.startsWith("正确") ? msg : "正确。" + msg;
      return;
    }
    tries += 1;
    let msg = "";
    if (
      f.dataset.sign &&
      target !== 0 &&
      Math.abs(x + target) <= Math.max(tol, 1e-6) + 1e-6
    ) {
      msg = f.dataset.sign;
    } else if (x < target && f.dataset.low) {
      msg = f.dataset.low;
    } else if (x > target && f.dataset.high) {
      msg = f.dataset.high;
    } else {
      msg = f.dataset.hint || "请核对公式与单位后重试。";
    }
    if (tries >= 2 && f.dataset.hint2) {
      msg = msg + " 进一步提示：" + f.dataset.hint2;
    }
    status.textContent = msg;
  };
}

// Optional two-step linear dependency y = kx. Preserve the original verdict on x.
for (const form of all("form[data-follow]")) {
  form.onsubmit = (e) => {
    e.preventDefault();
    const [x, y] = Array.from(
      form.querySelectorAll("input"),
      (i) => i.valueAsNumber,
    );
    const {
      follow,
      factor,
      tol = "0.000001",
      msgBoth = "两步都正确。换个输入幅度，预测输出如何变化。",
      msgFirst = "第一步正确。检查第二步的增益符号和输入幅值。",
      msgFollow = "第一步有误，第二步与所填增益一致。请先复查并联电阻。",
      msgNeither = "先检查第一步的并联电阻和反相符号，再用自己的增益乘输入值。",
    } = form.dataset;
    const close = (a, b) => Math.abs(a - b) <= Number(tol);
    const first = close(x, Number(follow)),
      method = close(y, x * Number(factor));
    const status = form.querySelector("[role=status]");
    status.classList.toggle("ok", first && method);
    status.classList.toggle("warn", !(first && method));
    status.textContent = first
      ? method
        ? msgBoth
        : msgFirst
      : method
        ? msgFollow
        : msgNeither;
  };
}

// Optional prediction -> evidence -> revision. It is not the deck's navigation
// model. Buttons and panels are supplied by the lesson; evidence can be a
// measurement, a quotation, a diagram, etc. Never grade a private prediction.
for (const group of all("[data-inquiry]")) {
  const choices = [...group.querySelectorAll("button[data-choice]")];
  const find = (hook) => group.querySelector("[data-" + hook + "]");
  const observe = find("observe"), evidence = find("evidence");
  const revise = find("revise"), reveal = find("reveal"), solution = find("solution");
  const status = group.querySelector("[role=status]");
  if (!choices.length || !observe || !evidence || !revise || !reveal || !solution || !status) continue;
  let selected = null, original = null;
  const label = (button) => button.textContent.trim();
  group.setAttribute("data-no-advance", "");
  group.dataset.stage = "predict";
  observe.disabled = true;
  evidence.hidden = revise.hidden = solution.hidden = true;
  for (const b of choices) {
    b.setAttribute("aria-pressed", "false");
    b.onclick = () => {
      selected = b;
      for (const option of choices)
        option.setAttribute("aria-pressed", String(option === b));
      if (!original) {
        observe.disabled = false;
        status.textContent = "已选「" + label(b) + "」。现在可以查看证据。";
      } else {
        group.dataset.stage = "observe";
        revise.disabled = false;
        status.textContent = "最初选「" + label(original) + "」；目前选「" + label(b) + "」。可修改后再记录。";
      }
    };
  }
  observe.onclick = () => {
    if (!selected || original) return;
    original = selected;
    evidence.hidden = revise.hidden = false;
    group.dataset.stage = "observe";
    status.textContent = "最初选「" + label(original) + "」。对照证据，再保留或改选你的判断。";
    observe.disabled = true;
    evidence.tabIndex = -1;
    evidence.focus();
  };
  revise.onclick = () => {
    if (!original || !selected) return;
    group.dataset.stage = "revised";
    status.textContent = original === selected
      ? "查看证据前后都选「" + label(selected) + "」。哪条证据支持它？"
      : "你从「" + label(original) + "」改选了「" + label(selected) + "」。哪条证据改变了判断？";
    // No verdict or model answer until explicitly requested.
    revise.disabled = true;
    selected.focus();
  };
  reveal.onclick = () => {
    group.dataset.stage = "review";
    evidence.hidden = solution.hidden = false;
    observe.disabled = revise.disabled = reveal.disabled = true;
    for (const b of choices) b.disabled = true;
    status.textContent = "参考解法已展开。" + (original ? "请与刚才的判断逐条对照。" : "本次直接核对，没有记录独立预测。");
    solution.tabIndex = -1;
    solution.focus();
  };
}

// Independent numeric transfer (optional; not a test of the student's entire
// reasoning process). Wrong answers never unlock hints or worked solutions.
for (const f of all("form[data-transfer]")) {
  const field = f.querySelector('input[type="number"]'), status = f.querySelector("[role=status]");
  const hints = [...f.querySelectorAll("[data-hint-step]")];
  const hint = f.querySelector("[data-next-hint]"), reveal = f.querySelector("[data-reveal]");
  const solution = f.querySelector("[data-solution]");
  const target = Number(f.dataset.transfer), tol = Number(f.dataset.tolerance || 0);
  if (!field || !status || !solution || !reveal) continue;
  const validTarget = f.dataset.transfer.trim() !== "" && Number.isFinite(target) && Number.isFinite(tol) && tol >= 0;
  let shown = 0;
  for (const item of hints) item.hidden = true;
  solution.hidden = true;
  if (hint) {
    hint.disabled = !hints.length;
    hint.onclick = (e) => {
      e.preventDefault();
      if (shown >= hints.length) return;
      const item = hints[shown++];
      item.hidden = false;
      hint.disabled = shown === hints.length;
      status.classList.remove("ok", "warn");
      status.textContent = "提示 " + shown + " / " + hints.length + " 已展开。";
      item.tabIndex = -1;
      item.focus();
    };
  }
  reveal.onclick = (e) => {
    e.preventDefault();
    solution.hidden = false;
    reveal.disabled = true;
    status.classList.remove("ok", "warn");
    status.textContent = "参考解法已展开；后续作答记为对照练习。";
    solution.tabIndex = -1;
    solution.focus();
  };
  f.onsubmit = (e) => {
    e.preventDefault();
    if (!validTarget) {
      status.textContent = "本题的参考值或容差未配置，不能自动判分。";
      return;
    }
    const x = field.valueAsNumber;
    if (!Number.isFinite(x)) {
      status.textContent = "先输入一个有限数值。";
      return;
    }
    const kind = !solution.hidden ? "review" : shown ? "assisted" : f.dataset.firstAttempt ? "retry" : "unaided";
    const delta = Math.abs(x - target);
    const ok = delta <= tol || (tol > 0 && Number.isFinite(delta) &&
      delta - tol <= Math.min(tol * 1e-9, 2 * Number.EPSILON * Math.max(Math.abs(x), Math.abs(target), tol)));
    if (!f.dataset.firstAttempt) f.dataset.firstAttempt = kind + (ok ? "-correct" : "-incorrect");
    const method = { retry: "同题重试", review: "已看解法", assisted: "已用提示", unaided: "未开提示或解法" }[kind];
    f.dataset.lastAttempt = kind;
    status.classList.toggle("ok", ok);
    status.classList.toggle("warn", !ok);
    const message = ok ? "数值符合题设。" : "数值与参考值不符；请检查题设、列式和单位。";
    status.textContent = method + "：" + message;
  };
}
