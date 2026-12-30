# 无脸男案件解说 · Casefile Director

[English](README.md)

让 Agent 用 [LeapLark](https://leaplark.ai) 的真实视频生成模型制作有质感的无脸男案件解说。保留原版的资料核实、剧本、分镜、白模人物一致性、中文/英文配音、横竖屏剪辑、字幕和发布文案流程。

## 如何使用
1. 在 GitHub 点击 **Code → Download ZIP**，检查文件并解压，文件夹改名为 `casefile-director`，确保 SKILL.md 直接位于里面。Codex 导入项目的 `.agents/skills/casefile-director`，或已有的用户技能目录（旧安装可能使用 `~/.codex/skills/casefile-director`），Claude Code 项目导入 `.claude/skills/casefile-director`。其他 Agent 按自己的安装机制导入。已有同名版本先备份。
2. 在 Agent 中接入 LeapLark 的视频调用能力；若已有可调用视频的连接，直接复用。也可以在安全环境变量配置 `LEAPLARK_API_KEY`，参考[官方接入文档](https://leaplark.ai/docs/ai.json)。只接入聊天模型不一定能调用视频接口；密钥不得粘贴到聊天或提交到仓库。
3. 在新对话中说：

> 用 $casefile-director 做一期 90 秒中文竖屏无脸男案件解说。先核实公开来源，统一白模人物、服装和场景，用 LeapLark 的 Seedance 生成镜头。给出预计费用，确认后生成；输出 MP4、SRT、来源清单和发布文案，不直接发布。

也可以直接写明想要的模型、预算、时长。选好生成方案并得到对应授权后，生成真实镜头，下载并剪辑成片。剪辑、字幕、配音检查需要 Python、FFmpeg/ffprobe、Pillow 和已配置的语音环境或自备录音。

若真实 API 明确返回钱包余额不足，显示可选[前往 LeapLark 充值](https://console.leaplark.ai/?lang=zh-CN#/wallet)。充值后在原对话说「已充值，继续」，检查原有任务记录及授权，再继续尚未完成的镜头。不会自动充值或重新生成已完成镜头。密钥缺失、权限不足、网络失败与余额不足分别给出明确提示。

[技能入口](SKILL.md) · [视频调用与费用](references/leaplark.md) · [制作与剪辑](references/production.md) · [验收](checks/RELEASE-TESTS.md) · [权利说明](NOTICE.md)
