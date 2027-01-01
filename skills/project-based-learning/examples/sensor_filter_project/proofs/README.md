# Render and acceptance evidence

The PNGs are actual local-file Chromium captures of the default public failure receipt, not design mockups. Desktop: 1366 × 860. Mobile: 390 × 844. Recreate with `PBL_CAPTURE=1 python skills/project-based-learning/tests/test_failure_receipt.py` (optionally set `PLAYWRIGHT_CHROMIUM_EXECUTABLE`). A 320 × 640 viewport, keyboard selection, note export and the downloadable student ZIP are also exercised offline. A JS-disabled page retains the first witness, CLI exercise and downloads. No external requests or console errors were observed. No screen-reader user session or human learner study was run.

On opening, only the first failure receipt is on the bench. The other terms and implementations sit below it in one keyboard-accessible disclosure. A design note pins the visible implementation bytes, public fixture bytes and check when writing begins; switching views cannot relabel an existing draft. Editing after export invalidates the “exported” status, not a score: a note is never an acceptance run.

The four bundled implementations were rerun against the same frozen 100-point public and 112-point descending holdout files and budgets. Checking the published file hashes verifies input identity, not the chronology of original tuning. The contract is identical across both; the baseline/short-window intervention changes one design variable. Two unlike reference implementations also meet the frozen contract. All digits below are metrics computed by the Python verifier (display rounded).

| Input | Implementation | Baseline RMSE (u) | Max impulse residual (u) | First 90% (inclusive samples) | Checks |
|---|---|---:|---:|---:|---:|
|Public|Mean 7|0.8836|1.7770|7|2/6|
|Public|Mean 3|1.1796|4.0701|3|3/6|
|Public|Guard + EMA|0.2777|0.1291|5|6/6|
|Public|Rolling median|0.2074|0.1323|3|6/6|
|Holdout|Mean 7|0.9318|1.8437|7|2/6|
|Holdout|Mean 3|1.2311|4.3031|3|3/6|
|Holdout|Guard + EMA|0.2664|0.2052|5|6/6|
|Holdout|Rolling median|0.2189|0.3002|3|6/6|

Regression controls: prefix truncation + substituted suffix affecting each output, Boolean/length/non-finite interface violations, changed source SHA, modified fixture bytes, public-position hard-coding, and reference material absent from the student package. The public fixture's worst included baseline contribution for the starter is at t=43 (truth 0, output about −1.7671 u), not the first error. Its highest raw input t=82 is 21.1714 u, visibly below the plotted top (25 u).

Cautions: full-repository access removes holdout secrecy. These fixtures do not verify anomaly-classification performance, all-input causality, real sensor behavior, hardware budgets, maintainability, or learning outcomes. Teacher and baseline receipts are not student scores.

## Independent audit of the published attachments

Run `python skills/project-based-learning/tests/test_receipt_oracle.py` from the repository. This extracts the two ZIPs and eight receipts from the shipped HTML (not the build functions), checks exact student/reviewer file lists, and executes the CLIs in isolated Python processes from fresh directories. Independent calculations recompute both interface outputs' prefix behavior with a different suffix, RMSE, maximum residual, first directional crossing, flatline residual, flag counts, greatest-error witness and pass counts. Public/holdout starter witnesses are t=43 (44 included points) and t=20 (40 points), respectively. The independent arithmetic agrees with all eight reports. Both reference designs flag five samples in each fixture; all three labelled impulses are among those five, not evidence of perfect classification.

The browser suite also checks every plotted signal vertex against its axes for all public views and the displayed holdout plot, empty-note focus/status, successful JSON download, and inactive controls removed with scripting off. Mobile holdout axes have their own layout. The scorer snapshots both output lists between runs; a negative control deliberately reuses buffers and reads a future flag, and must receive an explicit causality failure rather than crash. The CLI is not a sandbox; run trusted code only.

[冻结工况，320 px 教师复核视图](holdout-mobile.webp)：图下取同一 t=58 读出两条构建轨迹的实际值；单点差异不是整体优劣。
