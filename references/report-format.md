# Report format and review rules

Use Arabic RTL by default; keep English UI labels verbatim, including error codes, and use exact glossary terms when supplied. Avoid guessing OS version, device, role or build. A screenshot of an empty screen is not proof of a feature's absence. The report is an analysis of supplied evidence, not a test execution report unless tests were separately run.

## Sections

1. **Title / الملخص التنفيذي**: app, review date, recordings, source and scope, biggest risks, release recommendation (proposed), decision blockers, counts by unique issue type, priority and QA/AI prefix; report limitations.
2. **نطاق المراجعة والمنهجية**: inventory, verified/unknown environment, design sources and authority, audio/video sampling and actual review coverage, timestamps precision, assumptions and exclusions, prior report links if available.
3. **حالة تنفيذ الميزات / Feature status**: matrix with F-ID, feature/module, status, observed result, source/timestamp, remaining work or untested behavior, related issue IDs. Status vocabulary: `observed_working` (specific success shown, not complete certification), `partial` (some steps proven, not completion), `failed` (observed failure vs known expectation), `reported_only` (speaker claims without visual confirmation), `not_shown` (not tested/shown; no absence inference), `verified_missing` (confirmed in-scope requirement and adequate evidence of absence; explain why). Do not list speculative features as requirements.
4. **جدول تتبع البنود**: one row per unique QA/AI issue, ID/title/source, screen, category, priority, action, status, owner (proposed/unassigned). Counts derived from these rows.
5. **ملاحظات المراجع (QA)**: full issue cards; include AI-supported observations separately in the same card when linked.
6. **ملاحظات مستقلة من AI**: full cards for AI-only issues. Explicitly avoid attribution to human reviewer. If none, say none identified within coverage.
7. **القرارات والأسئلة المفتوحة**: decision ID, issue(s), question, rationale, options/tradeoffs, proposed recommendation, owner, blocking impact; no invented decision. Include prototype-only features and conflicts. No acceptance criterion should be presented as approved if decision pending.
8. **خطة الإصلاح وإعادة الاختبار**: ordered by risk and dependency; each row ID, reproduction/retest scenario, expected result, regression cases and execution status. Separate smoke/regression, design checks, diagnostic verification. Proposed release gates, not claims of passing. If code supplied, reference actual verified symbols or files; otherwise suggest search areas, not fictitious paths.
9. **التغيرات مقارنة بالمراجعة السابقة** (only when supplied): old ID, new ID or feature evidence, delta, timestamp, rationale. Status: re-observed, evidence of fix, new, not re-observed, not retested. Do not mark fixed just because not shown.
10. **ملحق: الخط الزمني والحدود**: comment/visual intervals to issue(s) or explanation of exclusion/merge, successful flows, unreadable audio, gaps, untested functionality, redaction categories and actual handling. Do not repeat sensitive values. If coverage is partial, provide a clear boundary and list skipped material.

## Issue card

- ID, concise title, source QA or AI, category, proposed action, screen/path, role/preconditions, comment timestamps (or none), event timestamps (or none), evidence state, confidence and reason, priority and why, review status, proposed owner, related IDs.
- Reviewer paraphrase/quote with source if QA; AI-independent observation if AI. Separate what is visible, what was said, and AI inference or recommendation. Resolve reference-vs-comment conflicts only when authority is explicit, otherwise open decision.
- Observed steps (not inferred steps), actual outcome, expected behavior and authority (approved spec / reviewer explicit request / shown reference / established contract / proposed UX improvement). If expectation is unknown, state that and ask for a decision.
- Real evidence (source ID, absolute HH:MM:SS[.mmm] offsets, visual captions distinguishing actual/reference and noting crop/redaction). Include a sequence or adjacent times when needed. No invented image; no irrelevant evidence for spoken-only items.
- Impact and optional user scenario (clearly hypothetical), diagnostic hypotheses with checks, practical guidance (Flutter-specific only when applicable), acceptance criteria, retest steps, expected outcome, edge/regression case. All proposed not run unless separately evidenced.

## Priority / status / evidence

| Code | Meaning |
|---|---|
| P0 | Credible release-blocking risk: core workflow blocked, data loss, security or integrity risk; explain scope, evidence and why verification is urgent |
| P1 | Major function impaired with no acceptable workaround for affected workflow |
| P2 | Moderate impact, partial workflow or workaround; repeated UX problem, significant decision |
| P3 | Low impact, polish, improvement or nonblocking design decision |

Priority is a recommendation, not verified severity or scope across all devices. If evidence is insufficient for a suspected P0, label the suspicion explicitly, prioritize verification, and avoid asserting confirmed release-wide failure. Explain frequency only as observed; distinguish severity from confidence and effort. Categories: `functional`, `ui_ux`, `design_mismatch`, `missing_feature`, `change_request`, `performance`, `localization`, `security_privacy`, `decision`, `verification`. Use one primary category per issue. Review status: `review`, `verify`, `decision` (and `fixed_verified` only if independently supported by evidence and clearly scoped in a follow-up). Evidence states: `visible`, `spoken_only`, `inference`, `mixed`; confidence `high`, `medium`, `low` plus reason. For uncertain claims, quote exactly only if clear and use qualifiers. Keep status, priority, feature state, and confidence independent.

## Word appearance

A4 portrait by default, comfortable margins, navy headings, editable tables, consistent body size, Arabic RTL, readable English IDs and timestamps, page numbering and automatic headings/contents where supported. Use a short executive summary before detailed cards; avoid forcing a page break before every card. Prefer side-by-side actual/reference if legible, stacked otherwise. Use real image captions with evidence IDs. Highlight only meaningful risk or unresolved decisions. Review all rendered pages and regenerate on issues; do not assert exact page counts before rendering.

For bilingual delivery (paired Arabic and English ledgers sharing one `evidence/` folder with aligned IDs), see "Bilingual delivery (paired ledgers)" in [report-data.md](report-data.md).
