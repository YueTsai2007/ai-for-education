// Only invoked at build time. The published file contains no KaTeX JS.
"use strict";
const katex = require(process.argv[2]), fs = require("node:fs");
try {
  const jobs = JSON.parse(fs.readFileSync(0, "utf8"));
  process.stdout.write(JSON.stringify(jobs.map(({page, tex, display}) => {
    try {
      return katex.renderToString(tex, {
        displayMode: display, output: "htmlAndMathml", throwOnError: true,
        maxExpand: 1000, maxSize: 100,
        strict: code => code === "htmlExtension" ? "ignore" : "error",
        macros: {"\\courseTerm": "\\htmlData{course-hit=#1}{#2}"},
        trust: ctx => {
          const a = ctx.attributes || {};
          if (ctx.command === "\\htmlData" && Object.keys(a).length === 1 &&
              /^[a-z][a-z0-9-]{0,63}$/.test(a["data-course-hit"] || "")) return true;
          throw new Error("unsupported HTML/URL command: " + ctx.command);
        },
      });
    } catch (error) {
      throw new Error(page + ": " + error.message);
    }
  })));
} catch (error) {
  process.stderr.write(error.message + "\n");
  process.exitCode = 1;
}
