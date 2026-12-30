# Casefile Director · Faceless documentary video skill

[简体中文](README.zh-CN.md)

Create an original evidence-led short with a faceless visual language. Choose local/no-key by default and optional realism planning only when useful. Supports English and Mandarin, 9:16 and 16:9, narration, captions, cover frames, and social drafts.

**Local demo: $0 new video-API spend.** It creates original illustrated scenes, adds timed captions and outputs an MP4 and subtitle file; narration is optional. Your Agent subscription and computer are separate costs. This build does not submit paid video jobs.

## Install

On the GitHub repository choose **Code → Download ZIP**, or use the release ZIP if supplied. Review the contents and extract the folder. A GitHub branch archive may be named `casefile-director-main`; rename that extracted folder to `casefile-director`. The `SKILL.md` file must be directly inside it (not a nested second folder). Install/import the folder using your Agent's trusted skill workflow; for Codex local use, copy the reviewed directory to `$HOME/.codex/skills/casefile-director` (or `$CODEX_HOME/skills/casefile-director` if configured), backing up any prior version outside the active skill directory first. Claude Code supports project skills in `.claude/skills/casefile-director`. Restart or open a fresh Agent conversation. Other SKILL.md hosts may have different install paths; follow their own documentation. No install script is executed automatically.

## Test without entering a key

Python 3.10+, Pillow, FFmpeg and ffprobe, and a readable local TrueType font are required. Do not execute downloads or change system settings without your permission. From the extracted skill directory:

```sh
umask 077
python3 -B scripts/brief.py --intent reuse --doctor
python3 -B scripts/demo.py --lang zh --out ./casefile-demo
```

The output at `casefile-demo/cut/film.mp4` is an original fictional proof, 9:16, caption-only by default; an optional English-only local Flite narration test is available if FFmpeg includes that filter. `captions.srt`, `verify.json`, `plan.json` and local assets are included in the new output directory. No network, music, stock footage, key or paid call. For a landscape English test with installed FFmpeg Flite, run `python3 -B scripts/demo.py --lang en --aspect 16:9 --narration local-flite --out ./casefile-demo-en`. Imported portrait art is contained rather than stretched; design native landscape graphics for a final landscape film.

## One prompt

> Use $casefile-director to build a 90-second Mandarin vertical faceless documentary about a sourced case. Verify all factual claims, mark reconstructions, use a complete ending, and use only original local illustration or authorized footage. Budget USD 0 for new video-model calls; output MP4, SRT, source ledger, and draft social copy. Do not publish.

For local speech, use a permitted recording or the installed offline voice runtime described in [Voice](references/voice.md); the package does not distribute voice weights. If unavailable, a caption-only cut is a clearly labeled fallback.

## Optional cinematic enhancement

If a genuinely missing realistic shot benefits from generative video, the skill can show A (local), B (economy), C (higher-spec) or pause; it can look up official LeapLark public prices for strictly matched example settings only. Real provider billing is not guaranteed by examples. Portrait and other unmatched specs stay unpriced. New paid submission is disabled until a verified server-side hard cap exists. If an existing authorized provider request explicitly reports insufficient wallet balance, the optional wallet link is offered. No auto-recharge or auto-resume. [Route details](references/leaplark.md)

All reconstructions must be marked; source your claims, distinguish uncertainty from findings, and use only media you own or can use. No graphic violence or instructional crime content. No social posting without approval. Never put API keys or private files in a repository.

[Main skill](SKILL.md) · [Local production](references/production.md) · [Chinese guide](README.zh-CN.md)

[Validation record](checks/RELEASE-TESTS.md) · [Provenance and rights](NOTICE.md)
