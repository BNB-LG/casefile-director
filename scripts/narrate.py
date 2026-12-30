#!/usr/bin/env python3
"""Offline English and Mandarin narration with matching timed captions."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import sys

RATE = 24000
MODEL, BANK = "kokoro-v1.0.onnx", "voices-v1.0.bin"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def number(x, lo, hi):
    return type(x) in (int, float) and math.isfinite(x) and lo <= x <= hi


def line(s):
    return isinstance(s, str) and s.strip() and s.splitlines() == [s]


def load(path, lang):
    raw = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        rows = json.loads(raw)
    elif path.suffix.lower() == ".tsv":
        require(lang == "zh", "Use --lang zh for a Mandarin pinyin TSV.")
        rows = []
        for i, text in enumerate(raw.splitlines(), 1):
            if text.strip():
                fields = text.split("\t")
                require(len(fields) == 2 and all(v.strip() for v in fields),
                        f"TSV line {i} needs text, a tab, and tone-numbered pinyin.")
                rows.append(dict(text=fields[0].strip(), pinyin=fields[1].strip()))
    else:
        rows = [s.strip() for s in raw.splitlines() if s.strip()]
    require(isinstance(rows, list) and rows, "Provide at least one narration take.")
    return [dict(text=r) if isinstance(r, str) else r for r in rows]


def auto_parts(s, zh):
    """Prefer punctuation near a balanced break. Never split a number or a word."""
    width = 17 if zh else 42
    parts = []
    while len(s) > width:
        target = len(s) / math.ceil(len(s) / width)
        points = []
        for i in range(1, min(width+1, len(s))):
            left, right = s[i-1], s[i]
            if right in "。！？，、；：,:;.!?'”’)]」》" or i < 3 or len(s)-i < 3:
                continue
            if zh:
                if re.match(r"[a-zA-Z0-9.,:％%-]", left) and re.match(r"[a-zA-Z0-9.,:％%年月日号时分秒-]", right):
                    continue
            elif not right.isspace():
                continue
            bonus = width * .28 if left in "。！？，；,:;.!?" else 0
            points.append((abs(i-target)-bonus, i))
        if not points:
            break
        cut = min(points)[1]
        parts.append(s[:cut].strip())
        s = s[cut:].strip()
    return parts + [s]


def weight(part, zh):
    if zh:
        from mandarin import normalize
        try:
            part = normalize(part)
        except ValueError:
            pass  # A read override may cover words that cannot be normalized.
        return max(1, len(part) + .6 * part.count(","))
    return len(re.sub("[^a-zA-Z0-9]", "", part))*.68 + len(part.split())*1.5 + 1.4*(part[-1] in ",.!?")


def prepare(r, args, index, last):
    zh = args.lang == "zh"
    require(isinstance(r, dict) and line(r.get("text")), "Provide one nonempty line of text.")
    text = r["text"].strip()
    explicit = "|" in text
    parts = [s.strip() for s in text.split("|")] if explicit else auto_parts(text, zh)
    require(all(parts), "Empty caption at a | boundary.")
    message = ("" if zh else " ").join(parts) if explicit else text
    reading = r.get("read", message)
    require(line(reading), "read must be one line of spoken text.")
    weights = parts
    if "|" in reading:
        weights = [s.strip() for s in reading.split("|")]
        require(len(parts) == len(weights) and all(weights), "Align read breaks with the caption breaks.")
        reading = ("" if zh else " ").join(weights)
    speed, gap = r.get("speed", args.speed), r.get("gap", 0 if last else args.gap)
    require(number(speed, *args.limits) and number(gap, 0, 10), "Invalid speed or gap.")
    cuts = r.get("cuts", [])
    require(isinstance(cuts, list) and (not cuts or len(cuts)+1 == len(parts)) and
            all(number(t, 0, 3600) for t in cuts) and
            all(a < b for a, b in zip([0]+cuts, cuts)), "Use one increasing cut time per caption break.")
    data = dict(text=message, read=reading, speed=speed, gap=gap, file=f"{index:02d}.wav")
    if zh:
        from mandarin import prepare as mandarin
        spoken, pin, speech = mandarin(reading, r.get("pinyin", r.get("phonetic")))
        data.update(read=spoken, phonetic=pin)
    else:
        require("pinyin" not in r and "phonetic" not in r, "Pinyin requires --lang zh.")
        speech = reading
    return data, speech, parts, [weight(p, zh) for p in weights], cuts


def boundaries(samples, weights, cuts, np):
    duration = len(samples) / RATE
    if cuts:
        require(cuts[-1] < duration, "A cut exceeds the recorded take.")
        return [0, *cuts, duration]
    n = len(weights)
    require(duration/n > .04, "Too many caption breaks in this take.")
    energy = np.sqrt(np.mean(samples[:len(samples)//240*240].reshape(-1, 240)**2, axis=1))
    times = np.arange(len(energy))/100
    borders = [0]
    margin = min(.5, duration/n*.48)
    for j, fraction in enumerate((np.cumsum(weights)/sum(weights))[:-1], 1):
        score = np.log1p(150*energy) + ((times-fraction*duration)/.16)**2
        score[(times < borders[-1]+margin) | (times > duration-(n-j)*margin)] = np.inf
        require(np.isfinite(score).any(), "Reduce the number of caption breaks.")
        borders.append(float(times[np.argmin(score)]))
    return borders + [duration]


def make_audio(a, rows, model_dir, out):
    import numpy as np
    import soundfile as sf
    import onnxruntime as ort
    from scipy import signal
    from kokoro_onnx import Kokoro
    ort.disable_telemetry_events()
    zh = a.lang == "zh"
    locale = "zh-cn" if zh else "en-gb" if a.voice.startswith("b") else "en-us"
    prefix = ("zm_", "zf_") if zh else ("am_", "af_", "bm_", "bf_")
    require(a.voice.startswith(prefix), "Choose a voice for --lang " + a.lang)
    prepared = []
    for i, row in enumerate(rows, 1):
        try:
            prepared.append(prepare(row, a, i, i == len(rows)))
        except ValueError as exc:
            raise ValueError(f"Take {i}: {exc}") from exc
    model = Kokoro(str(model_dir / MODEL), str(model_dir / BANK))
    installed = sorted(v for v in model.get_voices() if v.startswith(prefix))
    require(a.voice in installed, "Installed voices for this language: " + ", ".join(installed))
    if zh:
        for i, (_, speech, *_) in enumerate(prepared, 1):
            missing = set(speech).difference(model.tokenizer.vocab)
            require(not missing, f"Take {i}: unsupported sound {sorted(missing)}. Adjust read or pinyin.")
    filt = signal.butter(2, 68 if zh else 65, btype="highpass", fs=RATE, output="sos")
    out.mkdir(parents=True, exist_ok=False)
    cues, timeline = [], []
    with sf.SoundFile(str(out/"narration.wav"), mode="w", samplerate=RATE, channels=1, subtype="PCM_16") as track:
        cursor = round(a.lead*RATE)
        track.write(np.zeros(cursor))
        for i, (data, speech, parts, weights, cuts) in enumerate(prepared, 1):
            try:
                mode = dict(is_phonemes=True) if zh else dict(lang=locale)
                y, sr = model.create(speech, voice=a.voice, speed=data["speed"], **mode)
                require(sr == RATE and y.ndim == 1 and np.isfinite(y).all(), "Unexpected waveform.")
                y = signal.sosfilt(filt, y)
                audible = np.flatnonzero(abs(y) > .003)
                require(len(audible), "Silent waveform.")
                y = y[max(0, audible[0]-(1080 if zh else 640)):audible[-1]+(1560 if zh else 1450)]
                fade = min(192, len(y)//3)
                require(fade > 0, "Empty voice sample.")
                y[:fade] *= np.linspace(0, 1, fade)
                y[-fade:] *= np.linspace(1, 0, fade)
                y *= min(.112/np.sqrt(np.mean(y**2)), .87/np.max(abs(y)))
                borders = boundaries(y, weights, cuts, np)
                start = cursor/RATE
                for left, right, text in zip(borders, borders[1:], parts):
                    l, r = round(start+left, 4), round(start+right, 4)
                    require(round(l*30) < round(r*30), "Caption shorter than one frame.")
                    cues.append([l, r, text])
                data.update(start=start, seconds=len(y)/RATE, cuts=borders[1:-1],
                            peak_db=float(20*np.log10(max(abs(y)))), rms_db=float(10*np.log10(np.mean(y**2))))
                sf.write(out/data["file"], y, RATE, subtype="PCM_16")
                track.write(y)
                pause = round(data["gap"] * RATE)
                track.write(np.zeros(pause))
                cursor += len(y) + pause
                timeline.append(data)
            except Exception as exc:
                raise ValueError(f"Take {i}: {exc}. Any partial audio is for review only.") from exc
    info = dict(model=MODEL, lang=a.lang, locale=locale, voice=a.voice, speed=a.speed, lead=a.lead,
                seconds=cursor/RATE, timeline=timeline, captions=cues)
    (out/"timing.json").write_text(json.dumps(info, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    print(f"{a.lang} · {len(rows)} takes · {len(cues)} captions · {info['seconds']:.3f}s · {out}")


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--lang", choices=["en", "zh"], default="en")
    p.add_argument("--lines", type=Path, required=True, help="UTF-8 text, JSON list, or Mandarin .tsv")
    p.add_argument("--out", type=Path, required=True, help="New voice directory")
    p.add_argument("--model-dir", type=Path, default=os.getenv("KOKORO_HOME") or None)
    p.add_argument("--voice", help="Default bm_daniel for English, zm_yunjian for Mandarin")
    p.add_argument("--speed", type=float)
    p.add_argument("--lead", type=float)
    p.add_argument("--gap", type=float)
    a = p.parse_args()
    zh = a.lang == "zh"
    a.voice = a.voice or ("zm_yunjian" if zh else "bm_daniel")
    if a.speed is None:
        a.speed = 1.08 if zh else 1.0
    if a.lead is None:
        a.lead = 0 if zh else .28
    if a.gap is None:
        a.gap = .15 if zh else .23
    a.limits = (.5, 2) if zh else (.6, 1.4)
    require(number(a.speed, *a.limits) and number(a.lead, 0, 5) and number(a.gap, 0, 5),
            "Invalid speed or pauses. See references/voice.md.")
    require(a.model_dir, "Specify --model-dir or KOKORO_HOME. This tool never downloads voices.")
    model_dir = a.model_dir.expanduser().resolve()
    out = a.out.expanduser().resolve()
    require(not out.exists() and not a.out.expanduser().is_symlink(), "Use a new output directory.")
    require(model_dir not in out.parents, "Keep output outside the model directory.")
    for name in [MODEL, BANK]:
        require((model_dir/name).is_file(), f"Missing local {name}. Check --model-dir.")
    make_audio(a, load(a.lines.expanduser(), a.lang), model_dir, out)


if __name__ == "__main__":
    try:
        main()
    except ImportError as exc:
        sys.exit(f"Missing local voice dependency ({exc}). See references/voice.md.")
    except Exception as exc:
        sys.exit(f"Narration stopped. {exc}")
