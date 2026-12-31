// Optional lightweight integration check. Actual layout and native interactions use scene_runtime.py.
const {JSDOM, VirtualConsole} = require("jsdom");
const fs = require("node:fs");
(async () => {
  for (const matches of [false, true]) {
    const errors = [];
    const console = new VirtualConsole();
    console.on("jsdomError", e => { if (e.type !== "css-parsing" && e.type !== "css parsing") errors.push(e.message); });
    const dom = new JSDOM(fs.readFileSync(process.argv[2], "utf8"), {
      pretendToBeVisual: true, runScripts: "dangerously", virtualConsole: console,
      url: "https://offline.test/", beforeParse(w) {
        const m = new w.EventTarget(); m.matches = matches;
        w.matchMedia = () => m;
        w.HTMLElement.prototype.scrollIntoView = () => {};
      },
    });
    try {
      await dom.window.checkScene();
      await dom.window.checkSceneDisposal();
      if (errors.length) throw new Error(errors.join("; "));
    } finally { dom.window.close(); }
  }
  console.log("Scene DOM PASS: two motion modes, stable node/focus, coalescing, snapshot/restore, dispose, legacy");
})().catch(e => { console.error(e); process.exitCode=1; });
