# Report data contract (for scripts/build_report.py)

Create a sanitized UTF-8 `report.json` using the shape below. All text is report-ready and in the requested language (Arabic by default). The builder formats, not analyzes; it cannot confirm truth, full coverage, or redaction. Use only human/model-reviewed evidence. Put sanitized screenshots in an `evidence/` folder beside JSON. Each evidence file must be PNG/JPG and `privacy_reviewed: true` only after actual visual review. All times are playback offsets, `HH:MM:SS` or `HH:MM:SS.mmm`; `end` equals `start` for stills. Use recording IDs from `recordings`. For other supplied sources, use named citations in `expected_source`/text; do not fabricate video timestamps. Use `[]` for genuinely absent optional lists and explicitly describe limits. No issues is valid if no issue was found in actual coverage. Avoid Markdown syntax inside text fields; arrays are rendered as separate lines.

```json
{
  "language": "ar",
  "app": "Example App",
  "date": "2026-01-01",
  "environment": "Windows; version and role unknown",
  "summary": "Example only; replace with actual observed findings.",
  "release_recommendation": "Proposed gate, not a release decision",
  "scope": ["Observed upload workflow"],
  "method": ["Actual method and reviewed intervals; model and sampling precision"],
  "references": ["Reference design name and authority, or none supplied"],
  "limitations": ["No app execution, logs or network traces"],
  "privacy": ["Categories actually redacted; never include values"],
  "recordings": [{"id":"V1","file":"demo.mp4","duration_seconds":120,"details":"1280x720; audio available; 30 nominal fps"}],
  "features": [{
    "id":"F-001","name":"File staging","status":"partial",
    "observed":"Queue entry shown; upload completion not demonstrated",
    "times":[{"video":"V1","start":"00:00:05","end":"00:00:12"}],
    "remaining":"Verify completed upload and server confirmation","related":["QA-001"]
  }],
  "issues": [{
    "id":"QA-001","title":"Queue does not progress","source":"QA",
    "category":"functional","priority":"P1","priority_reason":"Core workflow affected in recorded session",
    "status":"review","action":"Investigate and fix","screen":"Transfer queue","owner":"Unassigned",
    "preconditions":"New session; role unknown","evidence_state":"mixed","confidence":"high","confidence_reason":"Visible state in two verified frames",
    "comment_times":[{"video":"V1","start":"00:00:09","end":"00:00:12"}],
    "event_times":[{"video":"V1","start":"00:00:05","end":"00:00:12"}],
    "reviewer_note":"Paraphrase of reviewer; not verbatim","visual_observation":"Queue stays at 0% at the recorded points",
    "ai_analysis":"Cause not established; inspect worker and logs",
    "observed_steps":["Open queue","Observe item"],"actual":"0% at both observations",
    "expected":"Transfer starts, or waiting reason is displayed","expected_source":"Reviewer request; verify product contract",
    "impact":"User cannot tell why transfer is waiting","related":[],
    "guidance":["Check persisted pause state and worker logs"],
    "acceptance":["Given an eligible job, when scheduled, show accurate state and progress or a clear reason for waiting"],
    "retest_steps":["Stage a file in a fresh session","Observe state and server response"],"retest_expected":"Transfer progresses or reports actionable block",
    "regression":["Pause/resume individual job"],
    "evidence":[{"id":"E-001","video":"V1","time":"00:00:05","kind":"actual","file":"evidence/E-001.png","caption":"Queue at start; cropped/redacted if applicable","privacy_reviewed":true}]
  }],
  "decisions": [{"id":"D-001","related":["QA-001"],"question":"What should a paused worker do?","options":["Keep paused and explain","Resume only after user action"],"recommendation":"Pending owner approval","owner":"Product owner","impact":"Blocks final acceptance criteria"}],
  "timeline": [{"video":"V1","start":"00:00:00","end":"00:02:00","note":"Summarize observed coverage, split by real screen/event; explicitly note omissions or unclear intervals","related":["F-001","QA-001"]}],
  "previous_review_delta": []
}
```

Optional issue fields `objective_assessment` and `user_scenario` add a separate evaluation and explicitly hypothetical user scenario.

The JSON above is illustrative, not real evidence, and will not build unless the referenced sanitized image exists. An independent AI issue must have an `AI-` ID, `source: "AI"`, and `reviewer_note` empty or explicitly not attributed. Use `kind` values `actual`, `reference`, `before`, `after`, `context`; `time` and `video` refer to an actual recording, even for a reference shown in it. For static reference files not visible in recordings, describe source in the report; attach separately with clearly attributed source if required, never invent timestamps. `previous_review_delta`, if used, is a list of plain report-ready strings referencing old/new IDs and actual evidence. `timeline` must account for all reviewed and omitted intervals; builder checks timestamp bounds, not completeness. `related` may link other QA/AI or F IDs. All IDs unique; no unresolved links. A `fixed_verified` issue requires independent follow-up proof described in evidence and analysis; do not use in recording-only initial reviews.

Required dependencies for builder: Python 3.10+, python-docx, Pillow. Run:

```sh
python scripts/build_report.py /path/to/sanitized/report.json --out /path/to/new/delivery
```

Outputs `App-QA-Review-AR.docx`/`EN.docx`, matching Markdown, `issues.csv`, `report.json` and only referenced sanitized evidence copies. All source values in JSON must already be sanitized. The script rejects an existing output directory, unknown IDs, out-of-bounds timestamps, invalid statuses and unreviewed or unsafe screenshot paths. It cannot validate content accuracy or identify secrets. Render and visually QA the DOCX before delivering. For an actual report, adapt typography, widths or grouping if required; don't bypass QA.

## Bilingual delivery (paired ledgers)

When the same review is delivered in Arabic and English, produce two sanitized ledgers instead of one `report.json`:

- **Paired file naming**: `report.ar.json` and `report.en.json` beside the same `evidence/` folder. The existing single-language `report.json` workflow above remains unchanged and fully valid; paired ledgers are an additional delivery pattern, not a replacement.
- **One shared `evidence/` folder**: both JSON roots reference the identical relative `evidence/<file>` paths, so each sanitized screenshot is reviewed and redacted once and appears in both reports.
- **ID and timestamp alignment**: QA- and AI- issue IDs, F- feature IDs, D- decision IDs, E- evidence IDs, and recording IDs must be identical across both ledgers, with identical timestamps (`start`/`end`/`time`) for the same observations. `related` links resolve identically in both. The only expected divergence is `language` (`"ar"` in the Arabic ledger, `"en"` in the English ledger) and free text.
- **No translation by the builder**: the builder formats, it does not translate. Every free-text field in each JSON (summary, titles, observed/expected, captions, guidance, acceptance, retest text, limitations, timeline notes, etc.) must already be report-ready in that ledger's language before the builder runs.

Build each ledger separately, each into its own new output directory (the script rejects an existing output directory):

```sh
python scripts/build_report.py /path/to/sanitized/report.ar.json --out /path/to/delivery/ar
python scripts/build_report.py /path/to/sanitized/report.en.json --out /path/to/delivery/en
```

Then deliver `App-QA-Review-AR.docx` and `App-QA-Review-EN.docx` together with the shared sanitized evidence copies. Render and visually QA both DOCX files before delivering.

Illustrative minimal pair (example only — not real evidence; the full contract fields still apply, and single-ledger reports normally use one complete `report.json`):

```json
{
  "language": "ar",
  "app": "تطبيق مثال",
  "summary": "مثال توضيحي فقط؛ استبدله بالنتائج الفعلية المراجَعة.",
  "recordings": [{"id":"V1","file":"demo.mp4","duration_seconds":120,"details":"1280x720"}],
  "issues": [{
    "id":"QA-001","title":"قائمة الانتظار لا تتقدم","source":"QA","category":"functional",
    "priority":"P1","status":"review","actual":"0% عند نقطتي الملاحظة",
    "evidence":[{"id":"E-001","video":"V1","time":"00:00:05","kind":"actual","file":"evidence/E-001.png","caption":"قائمة الانتظار في البداية؛ مقصوصة/منقّحة عند الحاجة","privacy_reviewed":true}]
  }]
}
```

```json
{
  "language": "en",
  "app": "Example App",
  "summary": "Illustrative only; replace with actual reviewed findings.",
  "recordings": [{"id":"V1","file":"demo.mp4","duration_seconds":120,"details":"1280x720"}],
  "issues": [{
    "id":"QA-001","title":"Queue does not progress","source":"QA","category":"functional",
    "priority":"P1","status":"review","actual":"0% at both observations",
    "evidence":[{"id":"E-001","video":"V1","time":"00:00:05","kind":"actual","file":"evidence/E-001.png","caption":"Queue at start; cropped/redacted as needed","privacy_reviewed":true}]
  }]
}
```
