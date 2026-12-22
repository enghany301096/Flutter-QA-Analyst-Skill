#!/usr/bin/env python3
"""Generate private draft SRT and JSON using a local faster-whisper model."""
import argparse
import json
import math
import subprocess
from pathlib import Path


def srt_time(seconds):
    ms = max(0, round(seconds * 1000))
    h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('audio', type=Path); p.add_argument('--model-dir', required=True, type=Path); p.add_argument('--out', required=True, type=Path)
    p.add_argument('--language', default='auto'); p.add_argument('--device', default='cpu'); p.add_argument('--compute-type', default='int8')
    p.add_argument('--start', type=float, default=0); p.add_argument('--duration', type=float)
    a = p.parse_args()
    if not math.isfinite(a.start) or a.start < 0 or (a.duration is not None and (not math.isfinite(a.duration) or a.duration <= 0)):
        p.error('Invalid start/duration')
    audio = a.audio.resolve(strict=True)
    model_path = a.model_dir.resolve(strict=True)
    if not model_path.is_dir() or not (model_path / 'model.bin').is_file():
        p.error('Provide a local CTranslate2 Whisper model directory with model.bin. No automatic download.')
    if not (model_path / 'tokenizer.json').is_file():
        p.error('Local tokenizer.json required to avoid tokenizer downloads.')
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        p.error(f'faster-whisper unavailable: {exc}. Use approved local/native ASR or report the gap.')
    model = WhisperModel(str(model_path), device=a.device, compute_type=a.compute_type, local_files_only=True)
    out = a.out.resolve(); out.mkdir(parents=True, exist_ok=False)
    clip = None
    if a.start or a.duration is not None:
        clip = out / 'private_window.wav'
        cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-n', '-ss', str(a.start), '-i', str(audio)]
        if a.duration is not None:
            cmd += ['-t', str(a.duration)]
        subprocess.run(cmd + ['-ac', '1', '-ar', '16000', str(clip)], check=True)
    segments, info = model.transcribe(str(clip or audio), language=None if a.language == 'auto' else a.language,
                                      task='transcribe', beam_size=5, vad_filter=True, condition_on_previous_text=False)
    records = []
    for s in segments:
        records.append({'start': round(s.start+a.start, 3), 'end': round(s.end+a.start, 3), 'text': s.text.strip(),
                        'avg_logprob': s.avg_logprob, 'no_speech_prob': s.no_speech_prob, 'review_status': 'raw_unreviewed'})
    if clip:
        clip.unlink()
    payload = {'status': 'RAW - unreviewed; may contain secrets and hallucinations; do not distribute', 'model_dir_name': model_path.name,
               'language': info.language, 'window_start': a.start, 'window_duration': a.duration, 'segments': records}
    (out/'transcript.raw.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    blocks = [f'{i}\n{srt_time(s["start"])} --> {srt_time(s["end"])}\n{s["text"]}' for i,s in enumerate(records,1)]
    (out/'transcript.raw.srt').write_text('\n\n'.join(blocks)+'\n', encoding='utf-8')
    print(f'{len(records)} draft segments. Manually review and redact before delivery.')


if __name__ == '__main__':
    main()
