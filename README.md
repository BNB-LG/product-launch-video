# Product Launch Video

[简体中文](README.zh-CN.md) · **[v1.0.2 ZIP](https://github.com/BNB-LG/product-launch-video/releases/download/v1.0.2/Product-Launch-Video-Skill-1.0.2.zip)** · [20s brief](skills/product-launch-video/examples/assistant.json)

An agent skill for beat-synced product demos. Start with a brief, screenshots or footage. **Render an MP4 locally without an API key.**

[![Watch the 28-second concept film. A red glass ring at 17.5 seconds sits above a timeline from 16 to 20 seconds.](docs/launch-timeline.jpg)](https://raw.githubusercontent.com/BNB-LG/product-launch-video/main/docs/leaplark-mcp.mp4)

**[28s film with sound](https://raw.githubusercontent.com/BNB-LG/product-launch-video/main/docs/leaplark-mcp.mp4)** · [Preview](docs/demo.webp) · [中文 MP4](https://github.com/BNB-LG/product-launch-video/releases/download/v1.0.0/LeapLark-MCP-Concept.zh-CN.mp4)

**LeapLark MCP concept.** The UI, models, timing and costs are simulated. No live MCP launch or transaction.

**New paid jobs are paused.** [Estimates and task recovery](skills/product-launch-video/references/leaplark.md)

## Install

1. Review the ZIP or use the [Skills CLI](docs/install.md). Back up old versions.
2. For ZIP installs, extract the whole `product-launch-video` folder in your project’s `.agents/skills/` for Codex or `.claude/skills/` for Claude Code. Keep `SKILL.md` at the top level.
3. Follow [local setup](skills/product-launch-video/references/setup.md) for Python 3.11+, the Python packages, FFmpeg and ffprobe. Open a new agent session.

[Cursor, OpenCode and removal](docs/install.md) · [Compatibility checks](docs/checks.md)

## Try it in three steps

**Describe one change.** Name the product and add an approved screenshot or clip.

> Use $product-launch-video for a 20-second calendar demo. Turn a message into a free hour. Time the click to the beat. Start with a storyboard. Work offline.

**Review the cut.** Check the on-screen claims and the timing of the click. Supply real footage for live features. Label simulated UI.

**Export the MP4.** Choose 16:9 or 9:16, 12–60 seconds, up to 1080p at 30 fps. Keep the editable brief, storyboard, timeline, mix and decode report.

## Run locally

Run this from the folder with `SKILL.md` to render **Quietdesk**, a fictional calendar app with interface sounds.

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

Copy the MP4 and project out of temporary storage. Use a fresh output folder for every run.

- `--proof` makes just the storyboard.
- `--portrait` switches the layout to vertical.
- `--visual` inserts a local clip. Use `--music` for a licensed WAV. Only use assets you can share.

## Pick a story

- **App or platform** · Turn a prompt into a [glass poster](skills/product-launch-video/examples/poster.json). Review the C++17 source and opt in with `--allow-native-glass` for each proof and render.
- **Creative tool** · [Watch a vertical edit](docs/palette.zh.mp4) go from five sampled colors to CSS.
- **Service or agent tool** · [Edit the calendar brief](skills/product-launch-video/examples/assistant.json) to show a different request and result.
- **Physical product** · [Plan two takes](skills/product-launch-video/references/directing.md) of a lamp opening and lighting a page.

The featured film was directed separately. Follow the click at 13.5s, the ring at 16s and the poster at 20s.

[Storyboard](docs/storyboard.zh-CN.png) · [Beat sheet](docs/beats.csv) · [Frame cues](docs/cues.csv)

## Control generation costs

Local animation and authorized footage cost **$0 in video API fees**. For a read-only [LeapLark](https://leaplark.ai/docs/ai.json) estimate, run `python3 scripts/budgets.py --check-price` from the skill folder.

- **Compare** up to five Seedance models. Check audio settings for each.
- **Single shot** · Seedance 2.0 Mini only. Silent 4s text to video, 16:9 at 480p.
- **Estimate** by seconds × rate, or sample output tokens × rate per million ÷ 1,000,000. Per-second rates can also be estimates. Missing or stale rates mean unknown cost.

A budget or model guides the plan. If you give only a model and the estimate exceeds USD 0.10 per clip, the agent asks for a spending limit.

**Estimates cannot cap the bill.** New orders stay blocked until the helper can verify a provider-enforced USD limit for the exact request.

No automatic top-ups or paid retries. [Resume accepted jobs by ID](skills/product-launch-video/references/leaplark.md).

Keep keys out of chat, media and version control. [MIT](LICENSE) covers the software and documentation. [Media, marks, audio and font rights](NOTICE.md) are separate.

[Skill instructions](skills/product-launch-video/SKILL.md) · [Security](SECURITY.md) · [Contribute](CONTRIBUTING.md)
