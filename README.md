# Casefile Director

[简体中文](README.zh-CN.md) · **[Get ZIP](https://github.com/BNB-LG/casefile-director/archive/refs/heads/main.zip)** · [Test notes](checks/RELEASE-TESTS.md)

An agent skill for faceless documentaries in English or Mandarin. **New shots use paid LeapLark video models.**

https://github.com/user-attachments/assets/aaff7aa2-46b0-4e5b-904f-ad2abf42f152

**The teal door · 4s.** A faceless figure crosses a stone corridor. This [Seedance 2.0 Mini test](checks/RELEASE-TESTS.md) covers one fictional tracking shot.

## Install

1. Extract the ZIP above, review it and rename the folder `casefile-director`. Back up any existing copy.
2. Place the whole folder in your project's `.agents/skills/` for Codex or `.claude/skills/` for Claude Code. Keep `SKILL.md` at the top level.
3. Open a new agent session. Try the skill with a script or storyboard before ordering footage.

> Use $casefile-director to plan a 90s vertical film in English. Verify my sources. Script and storyboard only. No generation or posting.

## Create your film

**Check the story.** [Date and cite claims](references/direction.md). Separate testimony from findings. Protect identities. Label AI reconstructions.

**Direct the scenes.** Pick 9:16 or 16:9. Fix the cast, wardrobe and location. Time each shot to the [narration](references/voice.md).

Try writing a new scene with this [five-second door prompt](references/door-shot.txt). It is separate from the clip above.

**Connect video access.** Use a [LeapLark video connection](https://leaplark.ai/docs/ai.json) or set `LEAPLARK_API_KEY` securely. Chat access alone is insufficient. Keep keys out of chat and Git.

**Review costs.** Confirm the model, shot count, durations, rates and estimated total before you approve.

- If there is no matching rate, pause. Estimates cannot cap the bill.
- Follow the [video workflow](references/leaplark.md). Keep each task ID for polling and download.

**Edit and deliver.** [Edit downloaded clips locally](references/production.md) with Python 3.10+, FFmpeg, ffprobe, Pillow and a suitable font.

- Supply narration or an authorized local voice runtime.
- Keep the MP4, SRT, sources, prompts and costs.
- [Social drafts](references/social.md) stay local until you authorize publishing.

## Watch the vertical edit

**Portrait edit · 16 seconds.** This silent excerpt shows captions from an earlier Chinese-language reconstruction. It comes from a different production than the opening shot.

https://github.com/user-attachments/assets/a102fb83-00aa-4fc5-aaee-4418dadb7dc5

## Resume a job safely

A 403 alone does not prove low balance. Never reorder a job with uncertain status.

1. If LeapLark confirms low balance, pause or [top up manually](https://console.leaplark.ai/?lang=zh-CN#/wallet).
2. Say “continue” in the same chat.
3. Check receipts, prices and authorization before resuming any unfinished shots.

[Skill instructions](SKILL.md) · [Validation](checks/RELEASE-TESTS.md) · [Rights](NOTICE.md)

This repository has no explicit distribution license. Check permissions before redistributing the code or media.
