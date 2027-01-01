# 高端产品发布视频 · Product Launch Video

[English](README.md)　·　**简体中文**

给 Agent 一段产品介绍、几张截图或一段素材，做一条让观众看懂产品的发布短片。关键操作踩在节拍上，文案、镜头和时间都能改。

[![LeapLark MCP 概念片。从输入预算、比较模型到点击确认，红色玻璃环最终变成动态海报。](docs/demo.webp)](https://github.com/BNB-LG/product-launch-video/releases/download/v1.0.0/LeapLark-MCP-Concept.zh-CN.mp4)

**[下载 28 秒中文字幕版](https://github.com/BNB-LG/product-launch-video/releases/download/v1.0.0/LeapLark-MCP-Concept.zh-CN.mp4)**　·　[有声原片](https://raw.githubusercontent.com/BNB-LG/product-launch-video/main/docs/leaplark-mcp.mp4)　·　[中文九宫格](docs/storyboard.zh-CN.png)　·　[单独下载字幕](docs/leaplark-mcp.zh-CN.vtt)　·　[逐帧节拍表](docs/cues.csv)

**LeapLark MCP 为概念演示。** 片中的界面、模型、时长参数和金额都用于说明流程，没有发生真实扣费，也不代表 MCP 功能已经上线。原片是英文界面。中文字幕版保留了全部原始画面和声音，字幕可开关。若播放器未自动显示，请在字幕菜单选择“简体中文”。

> **v1.0.2 报价更新**　新付费生成已暂停。你仍可离线制作影片、查询公开报价，或按原任务 ID 恢复已受理的任务。估价不能保证最终扣费上限。

## 三步开始

**1. 把 Skill 装进 Agent。** 在项目目录运行以下命令，或[下载独立安装包](https://github.com/BNB-LG/product-launch-video/releases/download/v1.0.2/Product-Launch-Video-Skill-1.0.2.zip)，按[安装说明](docs/install.md)直接复制文件夹。

```sh
npx skills add BNB-LG/product-launch-video --skill product-launch-video
```

**2. 说清楚一个值得展示的瞬间。** 附上产品介绍、官网链接、已获授权的图片或录屏。只有一句话也能先做分镜。

> 帮我的预约工具做一条 20 秒发布片。从一句消息开始，演示如何在日历中留出一小时。用我的截图，让点击声和画面卡点。先给我看分镜，全程本地制作。

**3. 审片、改稿、导出。** 先按[中文指南](skills/product-launch-video/references/guide.zh-CN.md)准备渲染环境。除了 MP4，还能得到可编辑脚本、分镜、节拍表、逐帧事件表、混音和解码报告。支持横竖版、12 至 60 秒、最高 1080p、30 帧每秒。

## 不同产品，怎么拍

| 产品 | 最值得展示的一步 | 可复用示例 |
| --- | --- | --- |
| 应用、网站或平台 | 一句提示词变成动态海报 | [红色玻璃模板](skills/product-launch-video/examples/poster.json) |
| 创作工具 | 从图片取五种颜色，再复制 CSS | [中文竖屏演示](docs/palette.zh.mp4) |
| 服务、Skill 或 MCP | 提出需求、选择时段、确认预约 | [可编辑流程](skills/product-launch-video/examples/assistant.json) |
| 实体产品 | 手指展开台灯，光线落到书页 | [双镜头配方](skills/product-launch-video/references/directing.md) |

红色玻璃模板示范首页原片的制作手法，使用虚构编辑器，可以自由改写。首页原片为单独制作的作品。展示正式功能时，请提供真实截图或视频，清楚标注模拟画面。

## 预算由你决定

| 路线 | 视频 API 费用 | 适用情况 |
| --- | --- | --- |
| 本地动效 | $0 | 大字、界面、按钮、对比 |
| 自有或已授权视频 | $0 | 精确展示实物和真实用法 |
| [LeapLark](https://leaplark.ai/docs/ai.json) 镜头估价 | 只读核价 | 规划一段 4 秒镜头 |

在技能目录运行 `python3 scripts/budgets.py --check-price` 可比较公开估价。单镜头报价支持 **Seedance 2.0 Mini**，4 秒、480p、16:9、静音。明确要求生成并给出预算或指定该型号时，Agent 会沿用这个选择，无需重复确认。只指定型号时按单条估价规划，超过 0.10 美元先询问预算。没有明确选择时，先比较本地动效、自有素材与生成方案。

**在能独立核验服务端单笔美元硬限额之前，脚本会阻止新付费任务。** 脚本按匹配规格的目录单位估算，使用每秒价格乘以时长，或按同规格示例的输出 token 量和每百万单价计算。按秒展示的价格也可能由 token 换算，实际结算可能不同。确认预算、安装或询价都不会发起新订单。不会自动充值或重试扣费。[安全说明](skills/product-launch-video/references/guide.zh-CN.md)

## 本地试跑

按[中文指南](skills/product-launch-video/references/guide.zh-CN.md)安装依赖，在技能目录执行下列命令。无需 API Key。

```sh
P="$(mktemp -d)/film"
python3 scripts/new_project.py --template assistant --out "$P"
python3 scripts/launch.py --brief "$P/brief.json" --out "$P/board" --width 960 --proof
python3 scripts/launch.py --brief "$P/brief.json" --out "$P/master" --width 1920
printf '%s\n' "$P/master/final.mp4"
```

用 `--template poster` 切换到需要 C++17 编译器的红色玻璃示例。检查内置源码后，给分镜和渲染命令都加上 `--allow-native-glass`。加 `--portrait` 输出竖版，`--visual` 导入视频，`--music` 导入获授权的 WAV。未指定音乐时，渲染器会合成界面音效。密钥不进入聊天、素材和代码仓库。

[安装与卸载](docs/install.md) · [中文指南](skills/product-launch-video/references/guide.zh-CN.md) · [测试](docs/checks.md) · [参与贡献](CONTRIBUTING.md) · [安全](SECURITY.md) · [MIT](LICENSE) · [素材与字体](NOTICE.md)
