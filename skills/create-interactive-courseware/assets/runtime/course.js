"use strict";
const $ = (s) => document.querySelector(s),
  all = (s) => Array.from(document.querySelectorAll(s));
const pages = all("main .slides>section"),
  main = $("main"),
  toc = $("#toc");
let index = 0,
  deck,
  reading = false;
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
  main.scrollTop = reading ? pages[i].offsetTop : 0;
}
function route() {
  const i = pages.findIndex((p) => "#" + p.id === location.hash);
  go(Math.max(0, i), false);
}
window.addEventListener("hashchange", route);
window.addEventListener("popstate", route);
document.addEventListener("click", (e) => {
  const a = e.target.closest('a[href^="#"]');
  if (a) {
    e.preventDefault();
    go(pages.findIndex((p) => "#" + p.id === a.hash));
  }
});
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
  const i = pages.reduce(
    (n, p, j) => (p.offsetTop <= main.scrollTop + 60 ? j : n),
    0,
  );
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
  deck = new Reveal(main.querySelector(".reveal"), {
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
          "你在第 1 页的预测：「" +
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
