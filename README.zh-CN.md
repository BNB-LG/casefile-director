# 无脸男案件解说

[English](README.md) · **[下载 ZIP](https://github.com/BNB-LG/casefile-director/archive/refs/heads/main.zip)** · [实测记录](checks/RELEASE-TESTS.md)

用 Casefile Director 把核实过的资料做成无脸白模案件解说，支持中文与英文。**新镜头需要调用 LeapLark 付费视频模型。**

https://github.com/user-attachments/assets/aaff7aa2-46b0-4e5b-904f-ad2abf42f152

**青色门前 · 4 秒。** 镜头跟着一位穿深色大衣的无脸人物走过石廊。这段虚构重现来自 LeapLark [Seedance 2.0 Mini 单镜头实测](checks/RELEASE-TESTS.md)。

## 安装

1. 解压上方 ZIP，检查后将文件夹改名为 `casefile-director`。已有同名版本请先备份。
2. 将整个文件夹放到项目的 `.agents/skills/`（Codex）或 `.claude/skills/`（Claude Code）。打开文件夹就应看到 `SKILL.md`。
3. 新开一次 Agent 对话。可以先做脚本和分镜，不下单。

> 用 $casefile-director 根据我提供的资料，策划一条 90 秒的中文竖屏案件解说。把已核实的事实与待查问题分开，始终跟拍同一位匿名人物。先给脚本和分镜，到此为止。不生成视频，不发布。

## 制作影片

**核对故事。** 给每个关键说法记下日期和出处，整理成[来源清单](references/direction.md)。区分当事人说法和调查结论，尊重真实人物，标注 AI 情景重现。

**设计镜头。** 选择 9:16 或 16:9。固定人物、服装与地点，按[旁白](references/voice.md)安排节奏，再数还缺多少镜头。[五秒推门提示词](references/door-shot.txt)是另一份写作示例。

**确认视频预算。** 使用已接通 [LeapLark 视频接口](https://leaplark.ai/docs/ai.json)的 Agent，或在安全环境配置 `LEAPLARK_API_KEY`。只有聊天权限无法生成这些镜头。不要把密钥贴到聊天或仓库中。

授权前核对模型、镜头数、每条时长、单价和总估价。估价无法保证扣费上限。匹配不到同规格价格就暂停核实。按[视频调用流程](references/leaplark.md)操作，保存原任务 ID。

**剪辑交付。** 用已下载的视频素材、Python 3.10+、FFmpeg、ffprobe、Pillow 和合适的字体完成[本地剪辑与检查](references/production.md)。旁白可用自备录音，或另行配置有权使用的本地语音环境。保留 MP4、SRT 字幕、来源、提示词与费用记录。[发布文案](references/social.md)先存为本地草稿，发布要单独授权。

## 竖屏剪辑

**竖屏剪辑 · 16 秒。** 这是早期中文 AI 案件重现的静音节选，用来展示剪辑与字幕。它和首屏的单镜头来自两次不同制作。

https://github.com/user-attachments/assets/a102fb83-00aa-4fc5-aaee-4418dadb7dc5

## 安全续接任务

只有接口明确提示余额不足时，才选择暂停或[前往钱包](https://console.leaplark.ai/?lang=zh-CN#/wallet)。手动充值后回原对话说「继续」，核对回执、最新价格和授权范围，只接着做未完成的镜头。不会自动充值。任务状态不明时不要重新下单。单独一个 403 不能证明余额不足。

[技能入口](SKILL.md) · [验收记录](checks/RELEASE-TESTS.md) · [权利与来源](NOTICE.md)

仓库尚未指定分发许可证。再分发代码或媒体前请先核实授权。
