# 无脸男案件解说 · Casefile Director

[English](README.md)

让 Agent 用 [LeapLark](https://leaplark.ai) 的真实视频生成模型制作有质感的无脸男案件解说。保留原版的资料核实、剧本、分镜、白模人物一致性、中文/英文配音、横竖屏剪辑、字幕和发布文案流程。

## 先看效果

**01 · 竖屏成片片段（9:16，16 秒）** — 此前制作的中文 AI 案件还原成片的静音节选，展示最终剪辑与字幕质感，并非本版本全片 API 实测。

https://github.com/user-attachments/assets/a102fb83-00aa-4fc5-aaee-4418dadb7dc5

[观看或下载竖屏 MP4](https://github.com/user-attachments/assets/a102fb83-00aa-4fc5-aaee-4418dadb7dc5)

**02 · 横屏电影感镜头（4 秒）** — 实际通过 LeapLark Seedance 2.0 Mini 视频 API 生成并成功下载的单镜头，不是整期成片。

https://github.com/user-attachments/assets/aaff7aa2-46b0-4e5b-904f-ad2abf42f152

[观看或下载横屏 MP4](https://github.com/user-attachments/assets/aaff7aa2-46b0-4e5b-904f-ad2abf42f152) · [真实调用验收](checks/RELEASE-TESTS.md)

## 为什么值得尝试无脸男案件解说？

无脸男 3D 风格的案件还原，不需要创作者真人出镜，又能形成统一、具有辨识度的视觉风格。通过「查证资料 → 剧本叙事 → AI 镜头还原 → 配音字幕」重复制作竖屏短视频，适合在抖音和 TikTok 测试新的短视频账号。真实案件应明确区分已证实事实和 AI 示意画面，尊重当事人。

以抖音的独立创作者 [阿辰档案](https://www.douyin.com/user/MS4wLjABAAAAYmUgIYxBJmRK8R3b-eNx5F4J1rjXxJi_Nj8StX0hvKi6o8GjWgrAkvY8TLVlTRPZ) 为例，2026 年 12 月 30 日主页显示约 **27 万粉丝、263.3 万累计获赞、75 条作品**。这是同类创作的独立案例，不是本 Skill 的实测流量或起号收益承诺。

## 如何使用
1. 在 GitHub 点击 **Code → Download ZIP**，检查文件并解压，文件夹改名为 `casefile-director`，确保 SKILL.md 直接位于里面。Codex 导入项目的 `.agents/skills/casefile-director`，或已有的用户技能目录（旧安装可能使用 `~/.codex/skills/casefile-director`），Claude Code 项目导入 `.claude/skills/casefile-director`。其他 Agent 按自己的安装机制导入。已有同名版本先备份。
2. 在 Agent 中接入 LeapLark 的视频调用能力；若已有可调用视频的连接，直接复用。也可以在安全环境变量配置 `LEAPLARK_API_KEY`，参考[官方接入文档](https://leaplark.ai/docs/ai.json)。只接入聊天模型不一定能调用视频接口；密钥不得粘贴到聊天或提交到仓库。
3. 在新对话中说：

> 用 $casefile-director 做一期 90 秒中文竖屏无脸男案件解说。先核实公开来源，统一白模人物、服装和场景，用 LeapLark 的 Seedance 生成镜头。给出预计费用，确认后生成；输出 MP4、SRT、来源清单和发布文案，不直接发布。

也可以直接写明想要的模型、预算、时长。选好生成方案并得到对应授权后，生成真实镜头，下载并剪辑成片。剪辑、字幕、配音检查需要 Python、FFmpeg/ffprobe、Pillow 和已配置的语音环境或自备录音。

若真实 API 明确返回钱包余额不足，显示可选[前往 LeapLark 充值](https://console.leaplark.ai/?lang=zh-CN#/wallet)。充值后在原对话说「已充值，继续」，检查原有任务记录及授权，再继续尚未完成的镜头。不会自动充值或重新生成已完成镜头。密钥缺失、权限不足、网络失败与余额不足分别给出明确提示。

[技能入口](SKILL.md) · [视频调用与费用](references/leaplark.md) · [制作与剪辑](references/production.md) · [验收](checks/RELEASE-TESTS.md) · [权利说明](NOTICE.md)
