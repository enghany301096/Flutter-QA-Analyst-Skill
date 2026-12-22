# Flutter Video QA

Turn desktop or mobile screen recordings into a developer-ready QA report with timestamped screenshots, prioritized issues, acceptance criteria, and a retest plan. The skill works with Flutter apps and other software demos, including recordings with Arabic or English commentary.

The default report is an editable **Arabic (RTL) Word document**. Ask for English if preferred. The report separates reviewer requests (`QA-###`), independent observations (`AI-###`), and feature coverage (`F-###`). For example, if a video shows a file entering an upload queue, the report can confirm staging and leave upload completion unverified.

## Quick start

1. Download and extract the skill, or run `git clone <REPOSITORY_URL> flutter-video-qa` with the actual repository URL. Open a terminal in the folder containing [SKILL.md](SKILL.md).
2. [Install the skill](#install-the-skill) for your agent. For the bundled scripts, [set up Python and FFmpeg](#local-tools) in the environment where the agent runs.
3. Open your app project in the agent, attach a recording or provide an accessible local path, and try this prompt.

> Use flutter-video-qa to review demo.mp4. Create an English Word report with timestamped screenshots, working and partial features, prioritized bugs, and retest steps. Flag any video or audio you couldn't review.

**Privacy:** Check your agent's data handling before attaching private media. The bundled scripts run locally. Your agent may send attachments, frames, or other context to its model provider. Keep raw media and transcripts outside shared folders and version control.

## Install the skill

Choose one destination per agent. Project installs apply to one repository and can be shared with teammates. Personal installs apply across local projects. Paths in the project column are relative to the **app repository root**.

| Agent and documentation | Project | Personal |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills` | `~/.claude/skills` |
| [Codex CLI and IDE](https://developers.openai.com/codex/skills/) | `.agents/skills` | `~/.agents/skills` |
| [OpenCode](https://opencode.ai/docs/skills/) | `.opencode/skills` | `~/.config/opencode/skills` |
| [Cursor](https://cursor.com/docs/context/skills) | `.cursor/skills` | `~/.cursor/skills` |
| [GitHub Copilot](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills) | `.github/skills` | `~/.copilot/skills` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.gemini/skills` | `~/.gemini/skills` |

**Using multiple agents?** Codex, OpenCode, Cursor, Copilot, and Gemini CLI can share `.agents/skills` or `~/.agents/skills`. Add a separate Claude Code installation under `.claude/skills` if needed. Remote agents need access to the skill and tools in their own environment.

### macOS and Linux

Run from the downloaded skill folder. The default installs for your user. To change the destination, replace the first line with one of the commented examples or another path from the table.

```sh
base="$HOME/.agents/skills"
# base="$HOME/.claude/skills"
# base="/path/to/app/.agents/skills"
# base="/path/to/app/.claude/skills"

dest="$base/flutter-video-qa"
mkdir -p "$base" && mkdir "$dest" &&
  cp -R SKILL.md agents references scripts "$dest/" &&
  ls "$dest"
```

### Windows PowerShell

Run from the downloaded skill folder. Choose one `$base` as above.

```powershell
$base = "$HOME\.agents\skills"
# $base = "$HOME\.claude\skills"
# $base = "C:\path\to\app\.agents\skills"
# $base = "C:\path\to\app\.claude\skills"

$dest = Join-Path $base 'flutter-video-qa'
New-Item -ItemType Directory -Path $base -Force | Out-Null
New-Item -ItemType Directory -Path $dest -ErrorAction Stop | Out-Null
Copy-Item -Path SKILL.md, agents, references, scripts -Destination $dest -Recurse -ErrorAction Stop
Get-ChildItem $dest
```

Both examples expect a fresh destination. For updates, move the old skill folder outside the discovery directory first. Verify that `flutter-video-qa/SKILL.md` sits directly beside `agents/`, `references/`, and `scripts/`.

## Activate and verify

Start a fresh session in the app repository. Before sharing a video, ask the agent to identify the skill and list the inputs it needs.

- **Claude Code** — Type `/flutter-video-qa` in the prompt, then add your request. Check the slash menu for the skill.
- **Codex** — Check `/skills`, then try `$flutter-video-qa Review demo.mp4 in English.`
- **OpenCode** — Ask “Load the flutter-video-qa skill and review demo.mp4.” Check that the agent loads it through the skill tool.
- **Cursor** — In Agent chat, type `/` and select `flutter-video-qa`. Add “Compare demo.mp4 with the attached design.”
- **GitHub Copilot** — In a skills-enabled agent session, ask “Use flutter-video-qa to review demo.mp4 and summarize release risks.” Check that Copilot loads the skill instructions.
- **Gemini CLI** — Run `/skills reload`, then `/skills list`. Ask “Use flutter-video-qa to review demo.mp4” and review the activation request.
- **Other agents** — Copy the same folder into the agent's documented skills directory. If it lacks skill discovery, give it read access to the folder and say “Read flutter-video-qa/SKILL.md and follow its linked references to review demo.mp4. Tell me which files and tools you can access first.” An agent without visual input needs a reviewer to inspect the frames.

## Local tools

Native media and document tools can cover some steps. For the bundled workflow, use **Python 3.10+**, **FFmpeg and ffprobe** on PATH, **Pillow** for images and **python-docx** for Word output. No Flutter SDK or app source is required for a recording review.

Install Python and FFmpeg if missing. Examples for common package managers follow. On Windows, reopen the terminal after installation.

```sh
# macOS with Homebrew
brew install python ffmpeg

# Ubuntu / Debian with Python 3.10+ available
sudo apt update
sudo apt install python3 python3-venv ffmpeg
```

```powershell
# Windows with WinGet
winget install --id Python.Python.3.12 -e
winget install --id Gyan.FFmpeg -e
```

Create a virtual environment outside the skill folder. Run the block for your OS.

```sh
# macOS / Linux
python3 -m venv "$HOME/.venvs/flutter-video-qa"
. "$HOME/.venvs/flutter-video-qa/bin/activate"
```

```powershell
# Windows PowerShell
py -3 -m venv "$HOME\.venvs\flutter-video-qa"
& "$HOME\.venvs\flutter-video-qa\Scripts\Activate.ps1"
```

Install and verify in the activated terminal, from the skill folder.

```sh
python -m pip install Pillow python-docx
python --version
python -c "import PIL, docx; print('Image and Word dependencies ready')"
ffmpeg -version
ffprobe -version
python scripts/media.py --help
python scripts/build_report.py --help
```

Launch the agent from the activated terminal or tell it to use the environment's Python executable. Reactivate the environment in new terminals.

- **Optional local speech recognition** — Run `python -m pip install faster-whisper` and verify with `python -c "import faster_whisper"`. Supply a downloaded CTranslate2 Whisper model directory, preferably large-v3-turbo. Model weights are separate. See [faster-whisper](https://github.com/SYSTRAN/faster-whisper) for model options.
- **Optional document review** — Install [LibreOffice](https://www.libreoffice.org/download/download-libreoffice/) or use another DOCX renderer to check every page for clipped images, table breaks, and RTL layout.

## Example requests

**Arabic review**

> استخدم مهارة flutter-video-qa لمراجعة تسجيل التطبيق والتعليقات الصوتية. جهّز تقرير Word بالعربية يوضح ما يعمل وما يحتاج إلى إصلاح، مع لقطات شاشة وتوقيت كل مشكلة وأولويتها وخطوات إعادة الاختبار.

**Design comparison**

> Compare checkout.mp4 with the attached Figma exports. Show the current and expected UI side by side where possible. Separate confirmed mismatches from open design questions.

**Regression review**

> Compare the new recording with the previous QA report. Keep the original issue IDs and distinguish evidence of a fix from items that weren't retested.

## Manual workflow

Run from the skill folder with the environment active. Use a fresh, private working directory **outside the repository**. Replace the example paths, time, and pixel coordinates with values from your recording. Forward slashes also work in Python paths such as `C:/QA/session-01` on Windows.

```sh
python scripts/media.py prepare "/path/to/demo.mp4" --out "/work/private/V1" --interval 1
python scripts/media.py frame "/path/to/demo.mp4" --at 00:00:05 --out "/work/private/frame.png"
```

Inspect the sheets and full-size frames chronologically. Sample more densely around brief events. If the recording has audio, optionally generate a private draft transcript.

```sh
python scripts/transcribe_local.py "/work/private/V1/audio.wav" --model-dir "/path/to/model" --out "/work/private/V1/asr" --language auto
```

Check speech against the recording. Use `--hide` for sensitive pixels and `--mark` for the finding. Both take `x1,y1,x2,y2` relative to the original frame. Inspect the result before reuse.

```sh
python scripts/media.py redact "/work/private/frame.png" --hide 0,0,320,50 --mark 50,100,300,200 --out "/work/sanitized/evidence/E-001.png"
```

Write the reviewed findings into `/work/sanitized/report.json` using the [report data contract](references/report-data.md). Replace all sample findings with real observations. Set `privacy_reviewed` only after checking the image. The builder formats this ledger and copies its contents into the delivery package, so redact text as well as images.

```sh
python scripts/build_report.py "/work/sanitized/report.json" --out "/work/delivery"
```

Expect `App-QA-Review-AR.docx` or `App-QA-Review-EN.docx`, matching Markdown, `issues.csv`, `report.json`, and any referenced evidence. Render and inspect the Word document before sharing. Keep raw frames, recordings, and transcripts private.

See the [media workflow](references/media-workflow.md) and [report format](references/report-format.md) for sampling, evidence, and coverage rules. Recording reviews cannot establish unseen behavior or replace running tests.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Skill missing | Check the project root, exact `SKILL.md` casing, duplicate installs, and folder nesting. Restart the agent and check skill permissions. |
| Python import fails | Run `python -c "import sys; print(sys.executable)"` in the agent's terminal. Install packages with that interpreter's `-m pip`. |
| FFmpeg or ffprobe missing | Verify both commands in the agent's environment and restart the IDE after PATH changes. |
| No transcript | Check for an audio stream, a readable local model directory, and a compatible faster-whisper installation. Record any gaps and avoid unapproved uploads. |
| Output already exists | Choose a new output directory or a new PNG filename. Preserve previous evidence. |
| Report fails validation | Check issue links, timestamp bounds, required fields, and reviewed image paths against the data contract. If Word generation is unavailable, provide Markdown and disclose the limitation. |
