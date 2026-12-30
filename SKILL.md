---
name: casefile-director
description: Use for original faceless mannequin mystery or true-case documentary videos, bilingual narration and captions, 9:16 or 16:9 edits, evidence diagrams, short-form teasers, and social draft packages, including local/no-API production and optional video-model estimates. 中文无脸男、悬案解说、案件短视频、零新增视频 API 支出、本地动画、中文英文、竖屏。
---

# Casefile Director

Turn a sourced story into an original, coherent short documentary. Local-first by default; **no provider account or key required** to create the local video. Paid video model enhancements are optional planning only in this version. Never start new billable generation. No automatic recharge, social posting, or credential transmission.

## 1. Establish the deliverable

Work in a new private episode folder outside the skill. Preserve approved assets, scope and current cut. Use the user's language for the conversation and the selected film language for narration, captions and graphic text.

| Request | Next action |
|---|---|
| Existing film, cover, caption, social copy or upload | Locate exact film and matching SRT; use [Social](references/social.md). Do not generate new footage. Publication needs separate scope/account approval. |
| Reframe or translate | Reuse footage; check every crop, preserve original semantics and time the new narration separately. |
| New film, script or storyboard | Ask only missing language/aspect and stop at the requested stage. Run [the offline demo](references/production.md) to prove the local toolchain if needed. |
| Research, cost, status or route demonstration | Return evidence or a simulated option card; never place a new order. |
| Resume | Reuse the plan and existing media/receipts; do not resubmit uncertain tasks. |

Run `python3 -B "$SK/scripts/brief.py" --intent new --lang zh` for format choices. Pass known `--output-lang en|zh --aspect 16:9|9:16 --title ... --platform ...`. For a local readiness check use `--intent reuse --doctor`. Set `SK` to the imported directory. If the host lacks native questions, present the same choices as numbered text. Silence/defaults/examples are not consent.

## 2. Research and direct

Use [direction](references/direction.md) for a source ledger and a defensible ending before filming. Separate documented facts, testimony, inference and unknowns. No graphic harm, identifying minors, procedural details of harm, weapon/gear, attack tactics or timing, imagined perpetrator perspective, glorification, invented clues or unsupported claims. Never reproduce another creator's footage, exact script, soundtrack or proprietary identity. Use original anonymous figures and clearly label reconstructed, fictional or schematic imagery. If a real case is not verified, ask for source evidence or make a clearly fictional demonstration, never a fabricated true case.

Prefer 135–147 seconds total for a long short; cap at 150 including tail unless otherwise requested. Keep the complete conclusion. Follow [voice](references/voice.md), [layout](references/layout.md) and [local production](references/production.md). Use original or permitted footage/recording; the default demo is procedurally illustrated and caption-only. Installed local narration can be synthesized without video API; if a voice bank is unavailable, use authorized recorded narration or explicitly call it caption-only. Do not promise zero total cost: Agent subscriptions, computing, local dependency installation or optional speech charges are separate.

## 3. Route the video

Follow [routing and optional LeapLark estimates](references/leaplark.md).

- **A · local/owned**: schematic timelines, maps, text, stylized illustration, faceless animation and existing footage. Render locally. If user says $0/no API, do this without an upsell or a price lookup.
- **Auto**: use A for graphics and stylized scenes. If only specific missing atmospheric or realistic movement would benefit from video models, offer A, B economy, C higher-spec or pause; don't replace the whole film.
- **B/C · estimate only**: fresh public source lookup may establish the per-spec example estimate. Name exact model/spec, source time and scope; no guess for unmatched aspect/duration/usage. A user-specified model remains exact; don't swap or automatically increase cost.
- Implement the deterministic plan via `scripts/route.py plan PLAN.json --out ROUTE.json`; `--online-price` is explicit and sends anonymous public HTTPS GETs only. Do not send user prompts, case files or keys. Never claim model visibility proves balance.
- This release intentionally has no paid submission command, because a verified server-side maximum-dollar cap is not established. Estimates, a clickable option, a user's budget/model statement or a simulated recharge are not a guarantee against overrun. Do not work around the block via another script, API or provider. Keep the plan and continue local work or stop.

When an existing authorized host API call reports an error, classify the observed status and redacted error detail. The published contract lists HTTP 403 for both restricted access and insufficient balance; do not infer low balance from 403 alone. Only explicit wallet-balance evidence offers [Open LeapLark wallet (optional)](https://console.leaplark.ai/?lang=zh-CN#/wallet). 401 means key/auth check, 429 rate-limit, and network/5xx service issue; unknown remains unknown. Keep the draft and offer no-API local alternative. User may open the wallet manually; never infer payment or automatically resume. Real funding, fresh scoped quote, user authorization and server-side maximum remain prerequisites. No order submission in this version.

## 4. Deliver and review

Validate the exact local MP4/SRT and cue timing, orientation, safe areas, narration/levels (if present), final pause, label and source attribution. Decode the output. Record the number of new paid clips (zero for local), evidence of actual costs if any, and limitations. Provide local social drafts, cover candidates and chapter times matching the final cut, never publish automatically.

[简体中文说明](README.zh-CN.md)
