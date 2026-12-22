# Media preparation and evidence workflow

## Local dependencies

Python 3.10+, FFmpeg and ffprobe on PATH, Pillow. Optional: faster-whisper and an already downloaded local CTranslate2 Whisper model directory (large-v3-turbo preferred when available). No model weights, binaries, API keys or private reference videos are bundled. Do not install/download or transmit user data without appropriate permission; model downloads alone are not user media uploads. If dependencies or media access are unavailable, disclose the limitation and use available native tools. The original video is never written to.

## First pass

Run from the skill directory; use a new private output folder for each source.

```sh
python scripts/media.py prepare recording.mp4 --out private/V1 --interval 1
```

Outputs `metadata.json`, `frames/*.png`, `samples.json`, `sheets/*.jpg`, and `audio.wav` if an audio stream exists. Sample times are nominal playback offsets from zero on a regular FFmpeg sampling grid, not original source PTS. The `candidate` flag uses a small grayscale difference plus periodic anchors; it can miss a tiny toast, a cursor, a subtle text change or a short event. Inspect all sheets in chronological order, zoom into full-size samples, cross-check speech and inspect transient/ambiguous events more densely. Do not call frame extraction a visual review. For very long videos, divide review into contiguous segments; track actual review coverage and omissions. Avoid exporting sheets or raw frames to the user because they may contain secrets.

## Dense evidence

```sh
python scripts/media.py frame recording.mp4 --at 00:03:12.500 --out private/V1/evidence-192500.png
```

The requested seek is a playback offset. Check the result against adjacent frames; FFmpeg selects a decodable frame at/after the requested offset (normal transcoding seek). Label timestamps approximate if frame-accurate PTS has not been established. Near an event, repeat at 0.1–0.25s spacing or use FFmpeg to decode all frames of a short range (`ffmpeg -ss 00:03:12 -i recording.mp4 -t 2 -map 0:v:0 -fps_mode passthrough private/dense/%05d.png`; create the directory first). For frame-exact claims obtain source frame timestamps with ffprobe and verify the selected frame. Do not pretend a static screenshot proves animation, latency, a backend side effect, or unseen behavior. Use multiple independently verified time points for durations and state transitions.

## Audio review

```sh
python scripts/transcribe_local.py private/V1/audio.wav --model-dir /path/to/local/model --out private/V1/asr --language ar
```

`--language auto` allows model detection. `--device cpu --compute-type int8` is the default; use appropriate supported hardware. If available, inspect the recording's audio directly or use another local model, documenting the actual method. The script generates RAW SRT/JSON only, with approximate model timestamps; the files may contain secrets and hallucinations. Review the transcript in context, align to video, and for unclear speech run `--start 180 --duration 12` into a new private output folder; use overlapping windows (e.g. 180–192, 188–200) to resolve boundaries. Do not concatenate overlapping transcripts blindly. Mark unresolvable parts `[غير واضح]`, and document missing/ambiguous coverage. Keep reviewer quotes verbatim only when clearly audible; otherwise paraphrase and label it. If delivering transcripts, create a corrected/redacted SRT and JSON, keeping timing and uncertainty. Never publish raw ASR output or run a cloud upload as a fallback.

## Safe screenshots

Inspect full frame for secrets first. Use `redact` with absolute pixel coordinates (x1,y1,x2,y2, inclusive, measured on original frame). Use a new destination path, outside raw input dirs. Rectangles mark evidence; opaque filled boxes remove sensitive data. Crop is optional and applied after redactions and marks. The result is a flattened RGB PNG without source metadata. No automation can identify every secret; manually inspect the final image, including taskbars, browser address bars, file lists, QR codes, names, notifications and edges. Avoid exposing filenames/path segments that reveal private data. Use new screenshot filenames without identifying details. If safe redaction would hide the relevant evidence, omit the image and explain why.

```sh
python scripts/media.py redact private/V1/evidence-192500.png --out sanitized/evidence/E-001.png --hide 0,0,1557,50 --mark 200,300,400,450
```

Compare screenshot and caption with the original in private. Only sanitized, reviewed PNG/JPG files may enter the report's `evidence/` folder. Do not embed the video, raw image, reversible Word overlays, cropped-off original content, credentials, external URLs or transcripts in DOCX metadata. Keep private files outside delivery.
