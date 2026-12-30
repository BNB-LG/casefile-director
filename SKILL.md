---
name: casefile-director
description: Create, re-edit or package original English or Mandarin faceless mannequin case documentaries, mysteries, unsolved cases and strange true stories. Use for case selection, research, bilingual scripts, 16:9 or 9:16 shorts, narration, captions, storyboards, video model cost estimates and approval, finished edits, cover frames, chapters and social copy for these films. 中文可用。无脸白模案件解说、悬案短片、真实事件、英文或普通话配音、横屏竖屏、旧片重剪、封面和社媒文案。
---

# Casefile Director

Make an original, evidence-led story with a complete ending. Speak to the user in their language. Write and record the film in its selected language. Work inside a separate episode folder. Resolve `$SK` to this skill directory. Keep orders, media, approvals and outputs out of the skill. [中文说明](README.zh-CN.md)

## 1. Identify the requested stage first

Read the latest instruction with the current project, approved wording, files, receipts and previous decisions. Reuse settled choices. A mention of a video model, price or a past project does not establish a new order.

| Request | Action |
|---|---|
| Existing film, cover, social copy or upload | Locate the correct cut, duration, language and SRT. Follow [Social copy](references/social.md). Skip all generation, model questions and account checks. Only upload or publish with separate, explicit scope and account authorization. A saved draft needs a readback. |
| Resume or extend | Inspect the original receipts first. Preserve the edit, cast, wardrobe, voice and approved clips. Only newly requested missing shots enter a new batch. Never order an uncertain shot twice. |
| Reframe or translate | Reuse footage locally. Keep the original language or aspect unless asked to change it. Make a new audio timeline for a new language. Check every crop. |
| Research, costs, compatibility, feedback or skill testing | Answer in chat with evidence, a table or static mockup. Do not open a model picker just to demonstrate one. |
| Explicit request to try the picker | Show a clearly labeled rehearsal of the model and budget choices; no paid calls. End after interpreting the reply. |
| New film, script or storyboard | Respect the requested stopping point. Resolve format only when it affects the work. A script or preview alone needs no video API. |

For a new film, run `scripts/brief.py --intent new --lang zh` with Python. Add only known values for `--output-lang en|zh`, `--aspect 16:9|9:16`, `--title` and `--platform`. The first language sets the chat UI. Use `--lang en` for English UI. Ask only for missing choices in one interaction. Apply the real reply via `bindings` and run again with resolved flags. Use `plan_defaults` for the edit. When the user delegates, prefer English and landscape for a general film, portrait for a vertical destination. Make both versions only on request. Preserve the film language for existing cuts.

**Asking the user.** When a native question tool is available, send the nonempty `questions` from the relevant step through it. In Codex use `functions.request_user_input_async` when exposed, passing only `{"questions": result.questions}`. Adapt to host limits. In chat-only environments present the same choices as numbered text. With no channel for a reply, save the pending choice. Continue independent local work. Cancellation, silence, examples, defaults and recommendations never count as approval.

## 2. Find the ending and plan the film

1. For a shortlist, give distinct, sourced candidates with a concrete hook, confirmed outcome, open question and feasible runtime. Verify current attention separately from historical interest. If the user wants to choose, wait for their pick. If delegated, select the strongest complete story.
2. Read [Editorial and screen direction](references/direction.md). Keep dated source links for each material claim. Check primary records and updates. Separate observed facts, testimony, legal findings, inference and unknowns. Use respectful anonymous reconstructions and original language. Avoid graphic harm and invented evidence.
3. Write the question, defensible answer, limits and last human beat first. Build the opening and sequence around them. Unless the user asks otherwise, aim for 135–147 seconds within **150 seconds including the tail**. Narrow scope or rewrite the middle if needed. Preserve a complete last sentence and room to absorb it. Do not deliver an unfinished story as a finished film.
4. Follow [Local production](references/production.md), [Voice](references/voice.md) and [Frame layout](references/layout.md). Run local checks before promising a render. Prefer supplied narration or local synthesis. Check names, dates and pauses by ear. Time each language separately. Match shots to the recording. Maintain continuity and explicitly label reconstructions. A storyboard is a preview.

## 3. Choose footage and control spending

- For a new documentary, use actual LeapLark video-model footage for the faceless scenes; Seedance is the default family. Retain the original scene/cast continuity and existing authorized footage for revisions. Local editing, captions and diagrams are not a separate scene-generation workflow. Count the missing shots after timing the edit. For a quote, show the table and stop. Follow [LeapLark video choices](references/leaplark.md).
- For a real new batch without an explicit model, **ask for human selection** before preparing any order. The prompt identifies the film, language, orientation, number and duration of clips, price source, USD per generated second, net and hold. Show incompatibilities, budget gaps and the option to pause. Interpret a reply using its saved menu. An explicit model skips this one choice. Do not silently replace it.
- Use the Agent's already connected LeapLark video tool if available, or the secure `LEAPLARK_API_KEY` and the bundled `scripts/video.py` direct API helper. Do not ask for a key in chat. A text/chat model connection alone does not establish video tool access. If neither video access path exists, explicitly report the missing connection, preserve the storyboard, and stop before claiming a finished film.
- A user-specified model or budget can resolve the model-choice menu; use their explicit generation authorization for the exact scope when it covers the expected paid calls. For unapproved or unpriced work, explain the current estimate/rate, uncertainty and number/duration of clips, then ask for consent. Estimates are not enforced server caps; do not promise a hard limit that the API does not provide. Submit approved jobs, retain each ID and poll/download; do not disable ordinary approved calls solely because automatic spending-limit APIs are absent. A payment approval never authorizes posting.
- If an observed error explicitly means wallet balance is insufficient, pause at that shot and show [optional top-up](https://console.leaplark.ai/?lang=zh-CN#/wallet), or pause. A generic 403, authentication failure, access restriction or missing connection is not proof of low balance. When the user says “已充值，继续”, inspect the saved job and authorization, recheck the current price, and continue only the remaining approved shots once the provider accepts; do not regenerate completed footage or charge for a duplicate. Never automatically recharge or run after an unobserved payment.

## 4. Finish and package

Check every shot boundary, action, caption, diagram, spoken fact, audio level, final pause, runtime and full decode. Resolve problems at their source. Deliver the final MP4, SRT, research notes, reusable prompts, costs and any limitations. Record pending jobs and next steps privately.

For each finished cut, also prepare a **local social draft** unless declined. Follow [Social copy](references/social.md) to write concise platform-specific text, choose three actual frames, anchor chapters to the matching final SRT and validate the local preview. Use the named destinations only, or one generic post. Preserve approved copy and covers. Lead with one recommendation. Never publish automatically.
