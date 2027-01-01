# 高端产品发布视频

[English](README.md) · **[v1.0.2 安装包](https://github.com/BNB-LG/product-launch-video/releases/download/v1.0.2/Product-Launch-Video-Skill-1.0.2.zip)** · [20 秒脚本](skills/product-launch-video/examples/assistant.json)

给 Product Launch Video 一段介绍、几张截图或一段实拍，把产品的关键操作剪在节拍上。**在本机导出 MP4 和可编辑时间线，无需 API Key。**

[![观看 28 秒中文字幕概念片。红色玻璃环取自第 17.5 秒，下方时间尺覆盖第 16 至 20 秒。](docs/launch-timeline.zh-CN.jpg)](https://github.com/BNB-LG/product-launch-video/releases/download/v1.0.0/LeapLark-MCP-Concept.zh-CN.mp4)

**[28 秒中文字幕版](https://github.com/BNB-LG/product-launch-video/releases/download/v1.0.0/LeapLark-MCP-Concept.zh-CN.mp4)** · [有声原片](https://raw.githubusercontent.com/BNB-LG/product-launch-video/main/docs/leaplark-mcp.mp4) · [动图预览](docs/demo.webp)

LeapLark MCP 是概念演示。片中界面、模型、用时与金额均为模拟，没有实际交易，也不代表 MCP 已上线。[中文字幕](docs/leaplark-mcp.zh-CN.vtt)可在播放器中开启。

**v1.0.2 暂停新付费生成。** 仍可[查公开估价或凭原任务 ID 恢复](skills/product-launch-video/references/leaplark.md)。

## 安装

1. 解压上方安装包或使用 [Skills CLI](docs/install.md)。检查文件，备份旧版本。
2. 手动安装时，将整个 `product-launch-video` 文件夹放到项目的 `.agents/skills/`（Codex）或 `.claude/skills/`（Claude Code）。打开文件夹就应看到 `SKILL.md`。
3. 按[中文指南](skills/product-launch-video/references/guide.zh-CN.md)准备 Python 3.11+、依赖包、FFmpeg 与 ffprobe，然后新开一次 Agent 对话。

[Cursor、OpenCode 和卸载方法](docs/install.md) · [兼容性验证](docs/checks.md)

## 三步开始

**说清一个变化。** 给出产品名和关键动作，附上有权使用的截图或录屏。

> 用 $product-launch-video 给我的日历应用做一条 20 秒演示。从一句消息开始，展示如何在日历里留出一小时。点击声要卡点。先给我看分镜，全程本地制作。

**检查分镜。** 核实每句话和点击时机。演示已上线功能时用真实素材，模拟界面要标注。

**导出 MP4。** 支持 16:9 或 9:16，时长 12 至 60 秒，最高 1080p、30 帧每秒。保留可编辑脚本、分镜、节拍表、逐帧事件、混音和解码报告。

## 本地试跑

准备好[渲染环境](skills/product-launch-video/references/setup.md)后，在包含 `SKILL.md` 的目录执行这段 Shell 命令。它会离线制作虚构日历应用 **Quietdesk** 的英文样片，带界面音效。按末行路径找到成片，把工程和 MP4 移到长期保存的位置。

```sh
(
set -e
cd scripts
d=$(mktemp -d)
p="$d/movie"
python3 new_project.py \
  --template assistant \
  --out "$p"
b="$p/brief.json"
python3 launch.py \
  --brief "$b" \
  --out "$p/edit"
echo "$p/edit/final.mp4"
)
```

给渲染命令加 `--proof` 可以只出分镜。用 `--portrait` 切换竖版，`--visual` 插入本地素材，`--music` 指定获授权的 WAV 音乐。每次使用新的输出目录。

## 不同产品，怎么拍

- **应用或平台** · 让一句提示词变成[玻璃环海报](skills/product-launch-video/examples/poster.json)。先审阅 C++17 源码，再给每次分镜与渲染命令加 `--allow-native-glass`。
- **创作工具** · 看[中文竖屏演示](docs/palette.zh.mp4)如何从图片取五种颜色，再复制 CSS。
- **服务或 Agent 工具** · 改写[日历示例](skills/product-launch-video/examples/assistant.json)中的请求和处理结果。
- **实体产品** · 用[两个镜头](skills/product-launch-video/references/directing.md)拍下台灯展开、光线落到书页。

首页概念片经过单独设计。对照[九宫格](docs/storyboard.zh-CN.png)、[节拍表](docs/beats.csv)和[逐帧事件表](docs/cues.csv)，可以看到第 13.5 秒点击确认、第 16 秒切入玻璃环、第 20 秒揭晓海报。模板用来练习这套剪法。

## 预算由你决定

本地动效和已有授权素材的**视频 API 费用为零**。在技能目录运行 `python3 scripts/budgets.py --check-price`，可以只读查询 [LeapLark](https://leaplark.ai/docs/ai.json) 公开估价。

- **对比**最多五款 Seedance，各型号的音频设置可能不同。
- **单镜头估价**仅对应一条 Seedance 2.0 Mini 文生视频，4 秒、480p、16:9、静音。
- **计价**按秒价乘时长，或示例输出 token 数乘每百万单价再除以一百万。秒价也可能是换算值。报价缺失或过期时，费用未知。

已明确预算或指定型号可用于规划。只指定型号且单条预估超过 0.10 美元时，需补充上限。

**估价无法保证最终扣费上限。** 在能核验服务端对该请求执行美元硬限额之前，脚本会阻止新付费任务。不会自动充值或重试扣费，已受理任务只能按原 ID 恢复。[安全与恢复](skills/product-launch-video/references/leaplark.md)

密钥不要放入聊天、文件或代码仓库。[MIT](LICENSE) 适用于软件与文档，[影片、商标、音频和字体](NOTICE.md)另有权利说明。

[技能入口](skills/product-launch-video/SKILL.md) · [安全](SECURITY.md) · [参与贡献](CONTRIBUTING.md)
