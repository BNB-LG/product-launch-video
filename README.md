# Product Launch Video

**English**　·　[简体中文](README.zh-CN.md)

Turn a product brief, screenshots or footage into a short launch film. Show the moment something changes, time it to a beat and hand off an editable cut.

[![LeapLark MCP concept film. A budget prompt leads to a model comparison, an approval click and a red glass ring turning into a motion poster.](docs/demo.webp)](https://raw.githubusercontent.com/BNB-LG/product-launch-video/main/docs/leaplark-mcp.mp4)

**[Watch the 28-second original with sound](https://raw.githubusercontent.com/BNB-LG/product-launch-video/main/docs/leaplark-mcp.mp4)**　·　[中文字幕版 MP4](https://github.com/BNB-LG/product-launch-video/releases/download/v1.0.0/LeapLark-MCP-Concept.zh-CN.mp4)　·　[中文分镜](docs/storyboard.zh-CN.png)　·　[Frame cues](docs/cues.csv)

**LeapLark MCP is a concept film.** The interface, models, timings and dollar amounts in the film are illustrative. No transaction took place. The film does not announce a live MCP integration. The original has English screen text. The subtitled download preserves the original picture and sound. Select Chinese in your player if captions are off.

> **v1.0.2 price estimates**　New paid generation is paused. Local rendering, public price estimates and recovery of accepted tasks by their original IDs remain available. An estimate cannot guarantee a maximum charge.

## Try it in three steps

**1. Install once.** From your project directory, use the [Skills CLI](https://skills.sh/docs/cli), [download the ZIP](https://github.com/BNB-LG/product-launch-video/releases/download/v1.0.2/Product-Launch-Video-Skill-1.0.2.zip) or [copy the folder](docs/install.md).

```sh
npx skills add BNB-LG/product-launch-video --skill product-launch-video
```

**2. Give your agent one moment to show.** A sentence is enough. Add product details, a link, approved images or a recording if you have them.

> Make a 20-second launch video for my scheduling app. Show a message turning into a free hour on the calendar. Use my screenshots, sync the click to the beat and show me the storyboard first. Keep it offline.

**3. Review and render.** Your agent can plan a cut, show a storyboard and export an MP4 with the [local setup](skills/product-launch-video/references/setup.md). You get an editable brief, beat sheet, frame cues, audio mix and a decode report. Use 16:9 or 9:16, 12–60 seconds, up to 1080p at 30 fps.

## Pick a story

| What you built | What to show | Start here |
| --- | --- | --- |
| App or web platform | A prompt becomes a motion poster | [Red glass template](skills/product-launch-video/examples/poster.json) |
| Creative tool | Pick five colors from a picture and copy the CSS | [Watch the portrait demo](docs/palette.zh.mp4) |
| Service, skill or MCP tool | Request a meeting, choose a time and see it reserved | [Editable workflow](skills/product-launch-video/examples/assistant.json) |
| Physical product | A hand opens a lamp, then light falls on the page | [Two-take recipe](skills/product-launch-video/references/directing.md) |

The red glass template recreates the **technique** with a fictional editor. The original film above was art-directed separately. Bring real screenshots or footage for demonstrations of live features. Label simulations.

## Control generation costs

| Route | Video API cost | Good for |
| --- | --- | --- |
| Local motion graphics | $0 | Type, buttons, comparisons and UI |
| Existing authorized footage | $0 | Exact product details and real use |
| [LeapLark](https://leaplark.ai/docs/ai.json) insert estimate | Read-only quote | Plan a four-second visual |

Run `python3 scripts/budgets.py --check-price` from the skill folder to compare public estimates. The single-shot quote covers **Seedance 2.0 Mini**, 4 seconds, 480p, 16:9, silent. A direct request with a budget or that exact model sets the scope without a second confirmation. Model-only planning uses the one-clip estimate and asks for a ceiling above USD 0.10. Without a clear choice, compare local motion, existing footage and a generated insert.

**The helper blocks new paid tasks until it can independently verify a provider-enforced USD limit for the exact request.** The exact catalog option determines the estimate. It uses duration at a per-second rate or an example’s output tokens at a per-million rate. A per-second display can itself be estimated from tokens. Actual charges may differ. Quoting or confirming a budget does not place an order. No automatic top-ups or paid retries. [Read the safeguards](skills/product-launch-video/references/leaplark.md).

## Run locally

After [setup](skills/product-launch-video/references/setup.md), run from the skill folder. These commands work without an API key.

```sh
P="$(mktemp -d)/film"
python3 scripts/new_project.py --template assistant --out "$P"
python3 scripts/launch.py --brief "$P/brief.json" --out "$P/board" --width 960 --proof
python3 scripts/launch.py --brief "$P/brief.json" --out "$P/master" --width 1920
printf '%s\n' "$P/master/final.mp4"
```

Use `--template poster` for the glass example. After reviewing the native source, add `--allow-native-glass` to the proof and render commands. Add `--portrait` for vertical framing, `--visual` for a local insert or `--music` for an authorized WAV. Without music, the renderer creates original interface sounds. Keep keys out of chat, media and version control.

[Installation and removal](docs/install.md) · [Shot guide](skills/product-launch-video/references/directing.md) · [Tests](docs/checks.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT](LICENSE) · [Media and fonts](NOTICE.md)
