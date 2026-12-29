# Installation and removal · 安装与卸载

## One installation per project

Use [the Skills CLI](https://skills.sh/docs/cli) in the project directory. Review the installer and select the agent you use. To avoid installer telemetry, add `DISABLE_TELEMETRY=1` before the command on macOS/Linux. The installer and the renderer are separate programs.

```sh
npx skills add BNB-LG/product-launch-video --skill product-launch-video
```

Alternatively extract [the release ZIP](https://github.com/BNB-LG/product-launch-video/releases/latest) and copy the whole `product-launch-video` folder into one skills directory. From a repository checkout the folder is at `skills/product-launch-video`. Leave existing installations intact until you check the version. Keep the scripts, assets and notices together.

| Client | Project folder | Personal folder | Call |
| --- | --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/` | `~/.agents/skills/` | `$product-launch-video` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `~/.claude/skills/` | `/product-launch-video` |
| [Cursor](https://cursor.com/docs/context/skills) | `.cursor/skills/` | `~/.cursor/skills/` | `/` then select the skill |
| [OpenCode](https://opencode.ai/docs/skills/) | `.opencode/skills/` | `~/.config/opencode/skills/` | Ask to load `product-launch-video` |

Copy example from a checkout into a Codex project on macOS or Linux. Run from the repository root.

```sh
mkdir -p .agents/skills
test ! -e .agents/skills/product-launch-video && cp -R skills/product-launch-video .agents/skills/
```

On minimal Ubuntu 24.04 systems, install the headless rendering dependencies before importing Skia. You do not need a GPU.

```sh
sudo apt-get install ffmpeg libfontconfig1 libegl1 libgl1 python3-venv
```

[Prepare Python and FFmpeg](../skills/product-launch-video/references/setup.md). Rendering requires a local shell and disk space. Let the agent plan in text when its runtime cannot render. Run a proof first. Before removing the skill, save any projects elsewhere and reconcile pending paid jobs. Use the original installer's removal command or remove only this skill folder after checking its contents. Never delete a job marker to retry a payment.

## Compatibility evidence

| Surface | Evidence |
| --- | --- |
| Linux x86-64, Python 3.12, FFmpeg 7.1 | Isolated folder install, portrait and landscape checks, local MP4 export, WAV processing, video decode and optional C++17 glass rendering |
| Vercel Skills CLI 1.12.2 | Verified discovery from the public repository. In the v1.0.0 isolated Codex and Cursor project, `--copy` installed all 32 files in `.agents/skills/product-launch-video`. A local storyboard and offline preview passed. |
| Codex, Claude Code, Cursor, OpenCode | Discovery locations from linked docs. End-to-end activation in all four hosts has not been tested. |
| macOS, Windows and managed hosts | Check Python wheels, media tools, local execution permissions and writable paths. Rendering unverified. Task recovery requires POSIX file locking. Private output creation on Windows needs Python 3.13 or later. |
| LeapLark | v1.0.1 blocks new paid requests. Offline fixture tests cover estimates and recovery by original task ID. No live billing is tested. |

## 简体中文

v1.0.1 暂停新增付费任务，保留本地制作、报价与原任务恢复。更新前先保存工程和原任务目录。

在项目目录运行上方安装命令并选择 Agent，或者从发布页下载单独的技能包。解压后把完整的 `product-launch-video` 文件夹复制到表中一个位置，避免重复加载。如需关闭安装器遥测，可在 macOS 或 Linux 的命令前加 `DISABLE_TELEMETRY=1`。首次安装依赖需要包源。安装后按[中文操作指南](../skills/product-launch-video/references/guide.zh-CN.md)先做本地分镜，不需要密钥。

精简版 Ubuntu 24.04 请先按上面的 apt 命令安装系统库。Skia 导入时依赖 libegl1 和 libgl1，无需独立显卡。

已在 Linux 隔离目录验证脚本、横竖版画面、视频解码及玻璃动效。在 v1.0.0 中，Skills CLI 1.12.2 已从公开仓库识别此技能。指定 Codex 和 Cursor 时，隔离项目中的安装命令将 32 个文件复制到共享的 `.agents/skills/product-launch-video` 目录。已在该副本上验证分镜和离线预览。表中四个客户端的专用目录来自官方文档，自动触发和其他操作系统仍需分别验证。卸载前保存工程和任务记录，先对账，再使用原安装器的移除功能，或仅移走本技能的目录。
