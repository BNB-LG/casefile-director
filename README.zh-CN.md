# 无脸男案件解说 · Casefile Director

[English](README.md)

用自然语言做原创、证据导向的悬案/案件短视频。默认无 Key 本地制作，兼容中文和英文、横屏和竖屏。可生成脚本、示意图、白模无脸人物动画、字幕、视频、封面、来源表及社媒文案。

**默认路径 0 新增视频 API 费用，不代表 Agent 订阅、设备或可选配音全部免费。** 这个版本不自动提交付费视频生成。

## 三步开始

1. 在 GitHub 仓库点击 **Code → Download ZIP**，或下载已提供的 Release ZIP。先检查文件内容；解压后如外层名称为 `casefile-director-main`，把该文件夹改名为 `casefile-director`，确保里面直接有 SKILL.md，而不是重复套一层。Codex 可在核对并备份旧版后复制到 `~/.codex/skills/casefile-director`（或自定义 CODEX_HOME 下的 skills）；Claude Code 项目技能可放在 `.claude/skills/casefile-director`。其他支持 SKILL.md 的 Agent 按自身文档导入。打开新的对话。
2. 用自然语言把故事、格式、预算、停止点讲清楚：

> 用 $casefile-director 做一期 90 秒中文竖屏无脸男案件分析。先核实公开来源、区分确认事实和未知、标注重演；只用本地原创图形、动画或我授权的素材，视频 API 预算 $0；输出 MP4、SRT、来源清单和发布文案草稿，不发布。

3. 无 Key 快速试跑：需要已有 Python 3.10+、Pillow、FFmpeg/ffprobe 和本地字体。进入技能目录运行下面命令（不自动安装、下载或调模型）。

```sh
umask 077
python3 -B scripts/brief.py --intent reuse --doctor
python3 -B scripts/demo.py --lang zh --out ./casefile-demo
```

`casefile-demo/cut/film.mp4` 是原创、明确标注虚构的无脸男风格 9:16 示例，配字幕及程序动画，不使用第三方素材或音乐。本地示例默认字幕版；中文口播可用自己的录音，或者事先配置好的本地语音环境（不会自动下载模型）。若 FFmpeg 已含 Flite，也可运行 `python3 -B scripts/demo.py --lang en --aspect 16:9 --narration local-flite --out ./casefile-demo-en` 验证全本地英语口播横屏；此示例仍沿用竖屏素材，以背景填充而非强制拉伸。[配音](references/voice.md)

## 自动判断还是模型增强？

- A：精确时间线、地图、文件、白模动画、已有授权镜头直接本地做，新增视频 API 花费 $0；用户说 0 美元时不强推付费。
- B：经济增强建议——只为少量缺失写实镜头查官方例子匹配价格。
- C：更高规格增强建议——规格/用量例子匹配才报价，不硬猜。
- 暂停：保留原计划与素材。

如果用户在已授权的 API 请求中收到明确账户余额不足，显示可选 [前往 LeapLark 充值](https://console.leaplark.ai/?lang=zh-CN#/wallet)，也可以留在当前计划或本地继续。不是所有 403 都代表余额不足；身份、限额、网络等错误分开处理。既不会自动充值，也不会自动生成。本版没有付费下单命令，待实际服务端可验证硬限额后再接通。详见 [智能路由](references/leaplark.md)。

不要复用别人的视频、配音、音乐、脚本；真实案件内容应有证据并尊重相关人员，不做血腥或可操作性的犯罪演示，不编造事实，不保证爆款。

[技能入口](SKILL.md) · [制作](references/production.md) · [画幅](references/layout.md) · [文案](references/social.md)

[技术验收](checks/RELEASE-TESTS.md) · [出处和权利说明](NOTICE.md)
