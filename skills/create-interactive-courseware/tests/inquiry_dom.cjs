// DOM-only companion when Chromium isn't available. Dev dependency: jsdom.
// Build tests/fixtures/inquiry.json, then: node tests/inquiry_dom.cjs /path/to/course.html
const assert = require("node:assert/strict");
const fs = require("node:fs");
const { JSDOM, VirtualConsole } = require("jsdom");

const html = fs.readFileSync(process.argv[2], "utf8");
const problems = [];
function open() {
  const console = new VirtualConsole();
  console.on("jsdomError", (e) => problems.push(e.message));
  const dom = new JSDOM(html, { url: "https://fixture.invalid/", runScripts: "dangerously",
    virtualConsole: console, beforeParse(w) {
      w.matchMedia = () => ({ matches: true, addEventListener() {} });
      w.HTMLElement.prototype.scrollIntoView = () => {};
    }});
  return dom;
}
const root = open();
const w = root.window, doc = w.document, $ = (s) => doc.querySelector(s);
const inquiry = $("[data-inquiry]"), evidence = $("[data-evidence]");
const observe = $("[data-observe]"), revise = $("[data-revise]");
const choices = [...doc.querySelectorAll("[data-choice]")], solution = inquiry.querySelector("[data-solution]");
const predStatus = inquiry.querySelector("[role=status]");
assert.ok(observe.disabled && evidence.hidden && solution.hidden && revise.hidden);
assert.equal(w.getComputedStyle(solution).display, "none", "grid styling must not reveal the hidden answer");
choices[0].click();
assert.equal(choices[0].getAttribute("aria-pressed"), "true");
assert.ok(!observe.disabled && evidence.hidden && solution.hidden);
assert.doesNotMatch(predStatus.textContent, /正确|错误/);
observe.click();
assert.ok(!evidence.hidden && !revise.hidden && solution.hidden);
assert.equal(doc.activeElement, evidence);
choices[2].click(); revise.click();
assert.match(predStatus.textContent, /从「变小」改选了「变大」/);
assert.ok(solution.hidden);
choices[0].click(); revise.click();
assert.match(predStatus.textContent, /前后都选「变小」/);
inquiry.querySelector("[data-reveal]").click();
assert.equal(inquiry.dataset.stage, "review");
assert.equal(doc.activeElement, solution);
assert.ok(!solution.hidden && choices.every(b => b.disabled));
assert.notEqual(w.getComputedStyle(solution).display, "none");
$("#next").click();
const transfer = $("form[data-transfer]"), hints = [...transfer.querySelectorAll("[data-hint-step]")];
const hint = transfer.querySelector("[data-next-hint]"), answer = transfer.querySelector("[data-solution]");
const status = transfer.querySelector("[role=status]"), field = transfer.querySelector("input");
function submit(value) {
  field.value = value;
  transfer.dispatchEvent(new w.Event("submit", { bubbles: true, cancelable: true }));
  return status.textContent;
}
assert.ok(hints.every(p => p.hidden) && answer.hidden);
assert.match(submit(""), /输入一个有限数值/);
for (let i = 0; i < 3; i++) {
  assert.equal(submit("-12"), (i ? "同题重试" : "未开提示或解法") + "：数值与参考值不符；请检查题设、列式和单位。");
  assert.ok(hints.every(p => p.hidden) && answer.hidden);
}
for (const v of ["11.99", "12", "12.01"]) assert.equal(submit(v), "同题重试：数值符合题设。");
assert.match(submit("12.011"), /不符/);
assert.equal(transfer.dataset.lastAttempt, "retry");
assert.equal(transfer.dataset.firstAttempt, "unaided-incorrect");
hint.click(); assert.ok(!hints[0].hidden && hints[1].hidden && answer.hidden);
hint.click(); assert.ok(!hints[1].hidden && hint.disabled && answer.hidden);
assert.equal(doc.activeElement, hints[1]);
assert.equal(submit("12"), "已用提示：数值符合题设。");
assert.equal(transfer.dataset.lastAttempt, "assisted");
transfer.querySelector("[data-reveal]").click();
assert.equal(doc.activeElement, answer);
assert.equal(submit("12"), "已看解法：数值符合题设。");
assert.equal(transfer.dataset.lastAttempt, "review");
$("#prev").click(); assert.ok(!solution.hidden);
$("#next").click(); assert.ok(!answer.hidden);
$("#next").click();
$("[data-feedback]").click();
assert.equal($("#old [role=status]").textContent, "旧版即时反馈。");
const old = $("form[data-answer]");
old.querySelector("input").value = 0;
for (const expected of ["核对读数", "核对读数 进一步提示：再检查单位"]) {
  old.dispatchEvent(new w.Event("submit", { bubbles: true, cancelable: true }));
  assert.equal(old.querySelector("[role=status]").textContent, expected);
}
const quick = open();
for (const g of quick.window.document.querySelectorAll("[data-inquiry],form[data-transfer]")) {
  g.querySelector("[data-reveal]").click();
  assert.ok(!g.querySelector("[data-solution]").hidden);
  if (g.matches("[data-inquiry]")) assert.match(g.querySelector("[role=status]").textContent, /没有记录独立预测/);
  for (const h of g.querySelectorAll("[data-hint-step]")) assert.ok(h.hidden);
}
root.window.close(); quick.window.close();
assert.deepEqual(problems, []);
console.log("PASS: delayed prediction, observation, revision, two fast routes, hints, numeric boundary, no auto-answer, legacy compatibility (DOM only)");
