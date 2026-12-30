# Casefile Director · Faceless documentary video skill

[简体中文](README.zh-CN.md)

Create cinematic faceless mannequin case documentaries with actual AI video-model shots via [LeapLark](https://leaplark.ai). From source research and scripts to coherent shot prompts, narration, captions, portrait/landscape edits and social drafts. English and Mandarin supported.

## Watch the results

**01 · Portrait documentary excerpt (9:16, 16s)** — a silent preview from an earlier Chinese-language AI reconstruction, edited from previously generated footage. This is an example of the intended finished style, not a new full-episode API test.

https://github.com/user-attachments/assets/a102fb83-00aa-4fc5-aaee-4418dadb7dc5

[Watch or download the portrait MP4](https://github.com/user-attachments/assets/a102fb83-00aa-4fc5-aaee-4418dadb7dc5)

**02 · Cinematic landscape shot (4s)** — an actual LeapLark Seedance 2.0 Mini video API test, successfully generated and downloaded. This is one shot, not a complete documentary.

https://github.com/user-attachments/assets/aaff7aa2-46b0-4e5b-904f-ad2abf42f152

[Watch or download the landscape MP4](https://github.com/user-attachments/assets/aaff7aa2-46b0-4e5b-904f-ad2abf42f152) · [Live test evidence](checks/RELEASE-TESTS.md)

## Why faceless case documentaries?

Faceless 3D-style reconstructions make it possible to build a recognizable series without appearing on camera. The research → narrative → AI reconstruction → captions workflow is repeatable, and vertical edits suit TikTok and Douyin. Documentary episodes should distinguish verified facts from AI visualizations and treat real people respectfully.

For example, [阿辰档案 on Douyin](https://www.douyin.com/user/MS4wLjABAAAAYmUgIYxBJmRK8R3b-eNx5F4J1rjXxJi_Nj8StX0hvKi6o8GjWgrAkvY8TLVlTRPZ) displayed approximately 270K followers and 2.633M cumulative likes across 75 posts on December 30, 2026. This is an independent creator example, not Casefile Director's own performance or a guarantee of results. Test your own niche and measure viewer retention and feedback.

## Install
Download and review this repository via **Code → Download ZIP**, then extract the folder and rename it `casefile-director` (SKILL.md must be directly inside). Use your Agent's trusted skill installation workflow. For Codex, use `.agents/skills/casefile-director` inside the project, or your host’s configured user-skill directory (existing installations may use `~/.codex/skills/casefile-director`); for Claude Code, use `.claude/skills/casefile-director` in your project. Back up any installed previous version first. Open a fresh Agent conversation.

## Create your film
1. Use your existing LeapLark video-capable Agent connection, or set `LEAPLARK_API_KEY` in your secure environment according to [official documentation](https://leaplark.ai/docs/ai.json). A chat-model-only connection is not sufficient unless the Agent can also call the video endpoint. Never paste a key into chat or this repository.
2. Describe the case, language, aspect, expected length and your chosen video model or budget. The Agent will research, plan and show any missing model/cost decisions. Example:

> Use $casefile-director to make a 90-second Mandarin 9:16 faceless mystery documentary. Verify sources, maintain a consistent matte-white anonymous cast, generate the reconstruction shots through LeapLark Seedance, label AI imagery, and output a finished MP4, SRT and source ledger. Show the expected video costs before submitting billable shots. Do not publish.

3. Once an authorized model and estimated charge are settled, generate the shots, poll and download, then edit the finished film. Python 3.10+, FFmpeg/ffprobe and Pillow support assembly, narration and checking. A compatible installed voice runtime or supplied narration is needed for voice synthesis. Local editing is not a substitute for generated scene footage.

If LeapLark explicitly reports insufficient wallet balance, the Agent pauses and provides an optional [wallet link](https://console.leaplark.ai/?lang=zh-CN#/wallet). After topping up, return to the same conversation and say “continue”; the Agent checks the previously saved receipts and current authorization before generating remaining shots. No automatic payment or duplicate retries. If the key or model access is missing, the Agent explains exactly what is needed.

[Full skill](SKILL.md) · [Video API](references/leaplark.md) · [Production](references/production.md) · [Validation](checks/RELEASE-TESTS.md) · [Rights](NOTICE.md)
