# Local narration and caption timing

The agent runs the commands in this guide. Use the **film language** for `narrate.py --lang`. The chat language can be different. To make two language versions, keep two voice folders and time each edit against its own recording. Use the narrator's own words or a licensed synthetic voice. Do not imitate a real speaker.

## What needs to be available

If the user supplied a recording, skip synthesis. Measure the audio, align captions to it and put both in the edit plan. To preview imported narration, provide a PCM WAV named `narration.wav` with a matching `timing.json` as described below.

For offline speech, use an existing Python environment with `kokoro-onnx`, `onnxruntime`, `numpy`, `soundfile` and `scipy`. English needs a working English phonemizer in that installation. Mandarin also needs `pypinyin`, `misaki.transcription` and `ordered-set`. Point `KOKORO_HOME` or `--model-dir` to a trusted local folder containing `kokoro-v1.0.onnx` and `voices-v1.0.bin`. Check rights for the intended use. The skill does not ship or download model files. No video API or video account is used.

Check dependencies in the interpreter intended for speech. Rendering may use a different interpreter. If synthesis is unavailable, keep the script, subtitle breaks and storyboard. Use an authorized alternative or a supplied recording when available. Get permission before installing anything or using paid speech.

## Start with plain text

Write one take per nonempty UTF-8 line. The agent should use short takes that can be corrected independently. Each take can contain multiple captions. A vertical bar marks an exact text break and is never spoken. Without bars, the helper splits longer lines near punctuation or word boundaries. Automatic cuts estimate timing from the amount of speech and nearby low-energy intervals. Check every cut by ear.

```text
The clock stopped at six thirty.|The hall was empty.
Only the last signal remained.
```

Use an existing local voice interpreter for `python3` and a new output folder in the episode project. The example assumes the model directory is already configured.

```sh
python3 -B "$SK/scripts/narrate.py" --lang en --lines english.txt --out voice-en
python3 -B "$SK/scripts/narrate.py" --lang zh --lines mandarin.txt --out voice-zh
```

| Option | English default | Mandarin default |
|---|---|---|
| `--lang` | `en` when omitted | `zh` |
| `--voice` | `bm_daniel` | `zm_yunjian` |
| `--speed` | 1.0, range 0.6–1.4 | 1.08, range 0.5–2.0 |
| `--lead` | 0.28 seconds | 0 seconds |
| `--gap` | 0.23 seconds | 0.15 seconds |

Use `bm_` or `bf_` for British English, `am_` or `af_` for American English, and `zm_` or `zf_` for Mandarin. The chosen voice must be in the local voice bank. Lead and default gap accept 0–5 seconds. The final take has no automatic gap. Add the closing room tone with the plan's `tail` field.

## Direct pronunciation and pauses

A UTF-8 `.json` file accepts an array of strings or objects. Keep visible and spoken words equivalent. `text` appears in the subtitles. Use `read` for pronunciation, `speed` for one take, and `gap` for a pause of 0–10 seconds after it. To improve the automatic timing estimate for a long pronunciation override, mark corresponding breaks with `|` in both fields. To pin an exact cut, add `cuts` in seconds **relative to the recorded take**, in increasing order, with one value per internal break. First measure the take. Recheck cuts after any voice or speed change.

```json
[
  {"text":"The clock stopped at 6:30.|The hall was empty.","read":"The clock stopped at six thirty.|The hall was empty.","gap":0.28},
  {"text":"Only the last signal remained.","speed":0.97}
]
```

## Mandarin readings

Ordinary Chinese text works without a pinyin file. The helper preserves the original captions and separately expands common dates, 24-hour times, integers, percentages, decimals and short flight codes. For example, `2014年3月8日` becomes 二零一四年三月八日, `08:19` becomes 八点十九分 and `马航MH370` becomes 马航三七零. It treats MH followed by digits as Malaysia Airlines and spells other two-letter codes approximately in Mandarin. Supply `read` for different meanings, mixed-language names, serial numbers, units or ambiguous dates. Verify names, number readings, tones and pauses.

```json
[
  {"text":"2014年3月8日，|马航MH370从吉隆坡起飞。"},
  {"text":"机上有239人。","read":"机上有两百三十九人。"},
  {"text":"银行行长重回重庆。","pinyin":{"行长":"hang2 zhang3","重回":"chong2 hui2"}},
  {"text":"是谁？|他还在等吗？","pinyin":"shi4 shei2? ta1 hai2 zai4 deng3 ma5?"}
]
```

A `pinyin` dictionary overrides matching phrases in the **expanded Chinese reading** for that take. Each entry applies to all occurrences. Split a take to give identical words different readings. A full pinyin string overrides the entire take. Supply one numbered syllable per spoken Chinese character, using 1–4 for tones, 5 for neutral and `v` for ü. Punctuation and spaces are optional in full pinyin. The previous two-column format remains available with `--lang zh --lines script.tsv`. Use a real tab and no header.

```text
门铃响了。	men2ling2 xiang3le5.
是谁按的门铃？	shi4 shei2 an4de5 men2ling2?
```

## Files to check

- `01.wav`, `02.wav`, etc. contain individual takes. `narration.wav` contains the full mono 24 kHz PCM recording including lead and gaps.
- `timing.json` records `lang` (`en` or `zh`), `locale`, `voice`, `seconds`, `timeline` and `captions`. Each take has `file`, `text`, `read`, `start`, `seconds` and relative `cuts`. Mandarin also records `phonetic` for review. Take duration excludes its following gap.
- Copy `captions` directly into the edit plan. Each entry contains absolute start, absolute end and one line of text. When using the preview helper, provide one storyboard card per take. After changing a take, update the full audio, timestamps and edit together. Never treat a partial output folder as complete.

## 中文速查

口播用成片语言。中文稿每行写一句，直接保留日期、数字和航班号。需要指定字幕切点时，用 `|` 隔开。想把画面的「239 人」念成「两百三十九人」，用 JSON 的 `read` 写出整句读法。遇到人名、多音字或地名，只需在该句的 `pinyin` 字典里给出对应词语的拼音。整句拼音和旧版双列 TSV 也能使用。

先听 `narration.wav`，检查数字、案名和停顿。自动字幕时间是估计值，必要时用 `cuts` 调整本句内的切点。录音改动后重新计算后续字幕和镜头时间，给最后一句留足空间。
