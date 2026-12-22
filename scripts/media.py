#!/usr/bin/env python3
"""Local-only video preparation. Outputs are private until explicitly sanitized."""
import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path


def run(*args):
    subprocess.run([str(a) for a in args], check=True)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


# Upper slack matches build_report.validate interval checks (end <= duration + slack).
RECORDING_DURATION_SLACK = 0.001


def offset(value):
    parts = str(value).split(':')
    if len(parts) > 3:
        raise ValueError('Invalid playback offset')
    sec = sum(float(p) * 60 ** i for i, p in enumerate(reversed(parts)))
    if not math.isfinite(sec) or sec < 0:
        raise ValueError('Offset must be finite and nonnegative')
    return sec


def offset_outside_recording(sec, duration_seconds):
    return duration_seconds is not None and sec > duration_seconds + RECORDING_DURATION_SLACK


def stamp(sec):
    ms = round(sec * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f'{h:02}:{m:02}:{s:02}.{ms:03}'


def tools():
    for name in ['ffmpeg', 'ffprobe']:
        if not shutil.which(name):
            raise RuntimeError(f'{name} must be installed and on PATH')


def probe(video):
    raw = subprocess.check_output(['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(video)])
    info = json.loads(raw)
    stream = next((s for s in info['streams'] if s['codec_type'] == 'video' and not s.get('disposition', {}).get('attached_pic')), None)
    if stream is None:
        raise ValueError('No playable video stream')
    audio = next((s for s in info['streams'] if s['codec_type'] == 'audio'), None)
    try:
        duration = float(info['format']['duration'])
        if not math.isfinite(duration) or duration <= 0:
            duration = None
    except (KeyError, ValueError, TypeError):
        duration = None
    return {'file': video.name, 'duration_seconds': duration,
            'video_stream_index': stream['index'], 'width': stream.get('width'), 'height': stream.get('height'),
            'average_frame_rate': stream.get('avg_frame_rate'), 'nominal_frame_rate': stream.get('r_frame_rate'),
            'audio_stream_index': audio['index'] if audio else None,
            'audio_start_time': audio.get('start_time') if audio else None,
            'container_start_time': info['format'].get('start_time'),
            'video_start_time': stream.get('start_time')}


def prepare(args):
    from PIL import Image, ImageChops, ImageStat, ImageDraw
    tools()
    video = args.video.resolve(strict=True)
    out = args.out.resolve()
    if not math.isfinite(args.interval) or args.interval <= 0:
        raise ValueError('Interval must be finite and positive')
    if not 0 <= args.change_threshold <= 255:
        raise ValueError('Change threshold must be between 0 and 255')
    info = probe(video)
    out.mkdir(parents=True, exist_ok=False)
    frames = out / 'frames'
    sheets = out / 'sheets'
    frames.mkdir(); sheets.mkdir()
    write_json(out / 'metadata.json', info)
    run('ffmpeg', '-nostdin', '-v', 'error', '-n', '-i', video, '-map', f"0:{info['video_stream_index']}",
        '-vf', f'fps=1/{args.interval:.9f}:start_time=0', '-threads', '1', '-start_number', '0', frames / '%07d.png')
    paths = sorted(frames.glob('*.png'))
    if not paths:
        # Sub-interval recordings can be too short for fps rounding.
        run('ffmpeg', '-nostdin', '-v', 'error', '-n', '-i', video, '-map', f"0:{info['video_stream_index']}", '-frames:v', '1', '-threads', '1', frames / '0000000.png')
        paths = sorted(frames.glob('*.png'))
    if not paths:
        raise RuntimeError('No frames decoded')
    if info['audio_stream_index'] is not None:
        # Preserve offsets relative to container playback start, padding early gaps.
        run('ffmpeg', '-nostdin', '-v', 'error', '-n', '-i', video, '-map', f"0:{info['audio_stream_index']}",
            '-af', 'aresample=async=1:first_pts=0', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', out / 'audio.wav')
    ledger = []
    last_candidate = None
    last_candidate_sec = -math.inf
    cell_w, cell_h, cols, rows = 400, 250, 3, 3
    sheet = None
    for i, path in enumerate(paths):
        sec = i * args.interval
        with Image.open(path) as im:
            thumb = im.convert('L').resize((160, 90))
            diff = None if last_candidate is None else ImageStat.Stat(ImageChops.difference(thumb, last_candidate)).mean[0]
            candidate = diff is None or diff >= args.change_threshold or sec - last_candidate_sec >= 10 or i == len(paths) - 1
            if candidate:
                last_candidate, last_candidate_sec = thumb.copy(), sec
            ledger.append({'file': f'frames/{path.name}', 'seconds_nominal': round(sec, 6), 'timestamp_nominal': stamp(sec),
                           'candidate': candidate, 'mean_gray_difference_from_last_candidate': round(diff, 3) if diff is not None else None})
            j = i % (cols * rows)
            if j == 0:
                sheet = Image.new('RGB', (cell_w * cols, cell_h * rows), '#e7e9ed')
            x, y = (j % cols) * cell_w, (j // cols) * cell_h
            pic = im.convert('RGB'); pic.thumbnail((cell_w - 12, cell_h - 28))
            sheet.paste(pic, (x + (cell_w - pic.width)//2, y+4))
            ImageDraw.Draw(sheet).text((x + 8, y + cell_h - 20), f'{stamp(sec)} | {path.stem}' + (' | CANDIDATE' if candidate else ''), fill='black')
            if j == cols * rows - 1 or i == len(paths) - 1:
                sheet.save(sheets / f'{i // (cols * rows):05d}.jpg', quality=90)
    write_json(out / 'samples.json', {'interval_seconds': args.interval, 'note': 'Nominal sample times; review full video and densify around events. Candidates are navigation hints, not reviewed evidence.', 'samples': ledger})
    print(f'{len(paths)} sampled frames; {sum(x["candidate"] for x in ledger)} candidates. Private workspace: {out}')


def frame(args):
    tools()
    video = args.video.resolve(strict=True)
    dest = args.out.resolve()
    if dest.suffix.lower() != '.png' or dest.exists():
        raise ValueError('Choose a new PNG destination')
    sec = offset(args.at)
    info = probe(video)
    if offset_outside_recording(sec, info['duration_seconds']):
        raise ValueError('Requested offset is outside video duration')
    dest.parent.mkdir(parents=True, exist_ok=True)
    run('ffmpeg', '-nostdin', '-v', 'error', '-n', '-ss', f'{sec:.6f}', '-i', video, '-map', f"0:{info['video_stream_index']}", '-frames:v', '1', '-threads', '1', dest)
    if not dest.is_file() or dest.stat().st_size == 0:
        raise RuntimeError('No decodable frame at requested offset')
    print(f'Frame near requested {stamp(sec)}: {dest}. Verify exact timestamp if needed.')


def rect(value):
    vals = tuple(int(x) for x in value.split(','))
    if len(vals) != 4 or vals[0] > vals[2] or vals[1] > vals[3] or min(vals) < 0:
        raise argparse.ArgumentTypeError('Expected x1,y1,x2,y2 inclusive rectangle')
    return vals


def redact(args):
    from PIL import Image, ImageDraw
    src = args.image.resolve(strict=True)
    dest = args.out.resolve()
    if dest.exists() or dest.suffix.lower() != '.png':
        raise ValueError('Choose a new PNG destination')
    with Image.open(src) as original:
        im = original.convert('RGB')
    # Make a new canvas to avoid carrying ICC/EXIF/PNG metadata.
    flat = Image.new('RGB', im.size); flat.paste(im)
    draw = ImageDraw.Draw(flat)
    for box in args.hide + args.mark + ([args.crop] if args.crop else []):
        if box[2] >= flat.width or box[3] >= flat.height:
            raise ValueError(f'Rectangle outside source image: {box}')
    for box in args.mark:
        draw.rectangle(box, outline='#C82026', width=max(2, round(flat.width/500)))
    for box in args.hide:
        draw.rectangle(box, fill='#141414')
    if args.crop:
        x1,y1,x2,y2 = args.crop
        flat = flat.crop((x1,y1,x2+1,y2+1))
    dest.parent.mkdir(parents=True, exist_ok=True)
    flat.save(dest, 'PNG')
    print(f'Flattened image: {dest}. Manual privacy verification still required.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    a = sub.add_parser('prepare'); a.add_argument('video', type=Path); a.add_argument('--out', type=Path, required=True); a.add_argument('--interval', type=float, default=1); a.add_argument('--change-threshold', type=float, default=2); a.set_defaults(func=prepare)
    a = sub.add_parser('frame'); a.add_argument('video', type=Path); a.add_argument('--at', required=True); a.add_argument('--out', type=Path, required=True); a.set_defaults(func=frame)
    a = sub.add_parser('redact'); a.add_argument('image', type=Path); a.add_argument('--out', type=Path, required=True); a.add_argument('--hide', action='append', type=rect, default=[]); a.add_argument('--mark', action='append', type=rect, default=[]); a.add_argument('--crop', type=rect); a.set_defaults(func=redact)
    args = p.parse_args(); args.func(args)


if __name__ == '__main__':
    main()
