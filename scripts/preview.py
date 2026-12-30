#!/usr/bin/env python3
"""Render an offline Mandarin or English storyboard from narrate.py audio and timed captions."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import wave

from PIL import Image, ImageDraw
from layout import Layout, SIZES, language


def single_line(value):
    return isinstance(value, str) and value.strip() and value.splitlines() == [value]


def number(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def validate(data, length, cards):
    takes, cues = data['timeline'], data['captions']
    if not isinstance(takes, list) or not takes or not isinstance(cues, list) or not cues:
        raise ValueError('Use a timing.json with nonempty timeline and captions from narrate.py.')
    if not number(data['seconds']) or abs(data['seconds'] - length) > .001:
        raise ValueError('The duration in timing.json does not match narration.wav.')
    if cards is not None and (not isinstance(cards, list) or len(cards) != len(takes)):
        raise ValueError('Provide one [title, action] pair per narration take.')
    last = 0
    for i, row in enumerate(takes):
        start, duration = row['start'], row['seconds']
        if not (number(start) and number(duration) and duration > 0 and
                start >= last - 1e-6 and start + duration <= length + .0001):
            raise ValueError(f'Invalid start or duration in take {i + 1}.')
        last = start + duration
        if cards is not None:
            pair = cards[i]
            if not isinstance(pair, list) or len(pair) != 2 or not all(map(single_line, pair)):
                raise ValueError(f'Card {i + 1} needs a one-line title and action.')
    last = 0
    for i, (start, end, text) in enumerate(cues, 1):
        if not (number(start) and number(end) and last <= start < end <= length + .0001
                and round(start * 30) < round(end * 30) and isinstance(text, str)
                and all(single_line(part) for part in text.split('\n'))):
            raise ValueError(f'Check caption {i} for timing, overlap or empty text.')
        last = end


def card(path, layout, index, total, row, title, action):
    p, w, h, v = layout.px, layout.w, layout.h, layout.vertical
    image = Image.new('RGB', (w, h), '#101f25')
    draw = ImageDraw.Draw(image)
    gold, light, muted = '#f3c789', '#f4f4ef', '#b4c7c9'
    x, right = p(54 if v else 80), w - p(110 if v else 80)
    head = p(216 if v else 111)
    rule = p(266 if v else 155)
    foot = p(770 if v else 515)
    draw.text((x, head), 'CASEFILE    /    DIRECTOR', font=layout.font(26),
              fill=gold, anchor='lm')
    draw.line((x, rule, right, rule), fill='#405359', width=p(2))
    take = f'分镜   {index:02}   /   {total:02}' if layout.zh else f'TAKE   {index:02}   /   {total:02}'
    cue = f"{row['start']:.2f} s    +    {row['seconds']:.2f} s"
    draw.text((x, rule+p(54)), take, font=layout.font(24), fill=gold, anchor='lm')
    draw.text((right, rule+p(54)), cue, font=layout.font(21), fill=muted, anchor='rm')
    y = p(407 if v else 285)
    fn, lines = layout.fit(title, 59 if v else 61, 31, .765 if v else .86, 2 if v else 1, True)
    for line in lines:
        draw.text((x, y), line, font=fn, fill=light, anchor='lm')
        y += round(fn.size * 1.22)
    y += p(26 if v else 14)
    fn, lines = layout.fit(action, 31 if v else 32, 20, .765 if v else .86, 4 if v else 3)
    for line in lines:
        draw.text((x, y), line, font=fn, fill=muted, anchor='lm')
        y += round(fn.size * 1.35)
    draw.line((x, foot, right, foot), fill='#405359', width=p(3))
    draw.line((x, foot, x + round((right-x) * index / total), foot), fill=gold, width=p(3))
    image.save(path)


def old_mandarin(takes, length):
    """Approximate phrase timing only for old Mandarin projects without timed cues."""
    import re
    result = []
    for i, row in enumerate(takes):
        start = row['start']
        end = min(start + row['seconds'], length,
                  takes[i+1]['start'] if i + 1 < len(takes) else length)
        parts = [s.strip() for s in re.split(r'(?<=[，。！？；])', row['text']) if s.strip()]
        if not parts:
            raise ValueError('Missing Mandarin narration text.')
        total = sum(map(len, parts))
        first, count = start, 0
        for part in parts:
            count += len(part)
            last = end if count == total else start + (end-start) * count / total
            result.append([first, last, part])
            first = last
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('speech', type=Path, help='Folder containing narration.wav and timing.json')
    parser.add_argument('--out', type=Path, required=True, help='New storyboard project directory')
    parser.add_argument('--cards', type=Path, help='Optional JSON array of [title, action] pairs, one per take')
    parser.add_argument('--font', default=os.getenv('CASE_FONT'), help='Local font file or CASE_FONT')
    parser.add_argument('--lang', choices=('zh','en'), help='Defaults to the narration language')
    parser.add_argument('--aspect', choices=tuple(SIZES), default='16:9')
    parser.add_argument('--width', type=int, help='Output width in pixels')
    parser.add_argument('--max-seconds', type=float, help='Hard cap including the tail')
    parser.add_argument('--tail', type=float, default=1.8, help='Seconds held after narration, from 0 to 10')
    args = parser.parse_args()
    if not 0 <= args.tail <= 10:
        parser.error('--tail must be between 0 and 10 seconds.')
    source = args.speech / 'narration.wav'
    with wave.open(str(source), 'rb') as audio:
        length = audio.getnframes() / audio.getframerate()
    data = json.loads((args.speech / 'timing.json').read_text(encoding='utf-8-sig'))
    cards = json.loads(args.cards.read_text(encoding='utf-8-sig')) if args.cards else None
    takes = data['timeline']
    tag = data.get('lang', '').lower().split('-')[0]
    lang = language(args.lang or tag or None, (r['text'] for r in takes))
    if tag and lang != tag:
        raise ValueError('The selected language differs from the narration language.')
    layout = Layout(lang, args.aspect, args.width, args.font, True)
    if lang == 'zh' and 'captions' not in data:
        data['captions'] = old_mandarin(takes, length)
        print('Legacy Mandarin timeline. Check the estimated caption boundaries by ear.')
    validate(data, length, cards)
    cap = args.max_seconds if args.max_seconds is not None else data.get('max_seconds')
    if cap is not None and (not number(cap) or math.ceil((length+args.tail)*30-1e-9)/30 > cap):
        raise ValueError('Storyboard exceeds the runtime cap including its tail.')
    # The opening board covers any lead-in. Captions retain all original pauses and manual cuts.
    shots = []
    args.out.mkdir(parents=True, exist_ok=False)
    for i, row in enumerate(takes):
        if cards is not None:
            title, action = cards[i]
        elif layout.zh:
            title, action = f'旁白试听  {i+1:02}', '请核对发音、语速和字幕断句。'
        else:
            title, action = f'Narration take {i+1:02}', 'Check the pronunciation, pacing and caption breaks.'
        name = f'board-{i + 1:03}.png'
        card(args.out / name, layout, i + 1, len(takes), row, title, action)
        shots.append(dict(at=row['start'] if i else 0, src=name, zoom=[1, 1]))
    shutil.copyfile(source, args.out / 'voice.wav')
    plan = dict(storyboard=True, lang=lang, aspect=args.aspect, width=layout.w, voice='voice.wav', tail=args.tail,
                shots=shots, captions=data['captions'])
    if cap is not None:
        plan['max_seconds'] = cap
    path = args.out / 'plan.json'
    path.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding='utf-8')
    command = [sys.executable, '-B', Path(__file__).with_name('render.py'), path,
               '--out', args.out / 'preview']
    if args.font:
        command.extend(['--font', args.font])
    subprocess.run([*command, '--check'], check=True)
    subprocess.run(command, check=True)
    print('Storyboard ready. Review the narration and caption timing before the final edit.')


if __name__ == '__main__':
    try:
        main()
    except (KeyError, TypeError, ValueError, OSError, wave.Error, subprocess.CalledProcessError) as exc:
        raise SystemExit(f'Preview failed. {exc}')
