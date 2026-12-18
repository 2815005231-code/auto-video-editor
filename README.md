简体中文 | [English](README_EN.md)

# Auto Video Editor — AI 自动剪辑视频工作流

> [!CAUTION]
> **免费开源声明与防倒卖警示**
> 本项目**完全免费开源**，严禁任何形式的商业售卖、倒卖、转售或打包进付费课程！
> 如果您是在**闲鱼、淘宝、小红书、微信群、知识星球**等任何渠道付费购买到的，请立即向商家申请全额退款并举报！
> 唯一官方免费地址：`https://github.com/2815005231-code/auto-video-editor`
>
> *个人创作者免费下载用于剪辑自己的日常视频完全不受限，仅严禁商业售卖或倒卖本项目本身。*

一套专为个人创作者打造的跨平台 AI 自动剪辑视频工作流（支持 Windows / macOS / Linux）。只需把思路交给“大脑”，把繁琐的素材整理、配音、质检和渲染交给本地 AI Agent，零剪辑基础也能稳定输出高质量横竖屏成片。

---

## 一、双边协作理念：大脑派单 + 双手执行

1. **大脑侧（Gemini）—— 负责策划与把关**
   - 导入本仓库的技能文件 `skills/auto-video-editor/SKILL.md` 后，Gemini 会先和你做深度对齐（定主题、定画幅、定模式、锁死口播文案与分镜表）。
   - 随后输出清晰的工作步骤清单，并采用**“方式 A 一步一给指令”**逐步派单，绝不跳步瞎改你的文案。
2. **双手侧（本地 AI Agent）—— 负责跑脚本与落地**
   - 配合 Antigravity、Claude Code、Cursor、Codex 等任意本地编程 Agent，读取 `AGENT_INSTALL.md` 与 `WORKFLOW_RULES.md`。
   - 自动完成建工程、按时间理素材、生成配音、跑 4 道本地安检门、打包 Colab 或本地渲染，每完成一步就停下来用大白话向你汇报结果。

---

## 二、核心亮点

- **A / B / C 三模式与双引擎**：
  - **模式 A（干货教程 / 工具拆解）**：主力使用 **Remotion** 生成高可读性信息卡片与动态排版；
  - **模式 B（AI 视觉短片 / 宣传片）**：主力使用 **Python + FFmpeg** 进行节奏卡点混剪（内置防抖红线，禁用未平滑处理的整数像素 `zoompan`）；
  - **模式 C（混合型）**：Remotion 卡片字幕 + FFmpeg 片段混剪。
- **免费网页素材“方式 B”入库与 10 秒防乱序**：从免费网页工具下载的图片/视频直接丢进 `01_raw_assets/`，无需手动改名；脚本自动按修改时间升序生成带编号的缩略图拼图，你花 10 秒确认顺序后再开剪，彻底告别乱序。
- **免费本地 `edge-tts` 1.2x 配音**：默认使用 `zh-CN-XiaoxiaoNeural` 1.2x 语速本地免费合成配音；如果放入了自己录制或 Gemini 生成的高拟真 WAV 音频，自动优先采用并做保调 1.2x 变速，叠加单首 BGM 自动人声闪避（`sidechain`）。
- **思源黑体跨平台防错字**：自动从 Google 官方源下载免费思源黑体（`NotoSansSC-Regular.otf` / `NotoSansSC-Bold.otf`），全程按显式路径加载，杜绝缺字、错字或方块字。
- **轻重分离 / 纯本地双算力策略**：默认 `hybrid_colab_first`（本地轻量预览与质检，高清重渲染一键打包 `colab_bundle.zip` + `run_colab.py` 拖进 Google Colab 运行），也支持 `local_only` 纯本地全流程出片。
- **4 道本地安检门**：自动检查**思源黑体有效性**、**SRT 字幕单行字数（16:9 `<= 14` 字 / 9:16 `<= 11` 字）与乱码**、**全片关键帧拼图 + 横竖屏安全区红框图**、**`-14.0 LUFS` 音频响度**。
- **一键防误删清缓存**：支持 `--dry-run` 预览可释放空间，清理临时构建与缓存时严格保护 `00_docs`、`01_raw_assets`、`05_final` 与 `WORKFLOW_RULES.md`。

---

## 三、一句话让你的 AI Agent 全自动安装

### 1. 给本地 AI Agent（Antigravity / Claude Code / Cursor / Codex 等）

直接复制下面这段话发给你的本地 AI Agent：

```text
请阅读 https://github.com/2815005231-code/auto-video-editor 中的 AGENT_INSTALL.md，严格按里面的步骤帮我把这套 AI 视频自动剪辑工作流全自动部署到本地，全程用大白话告诉我进展。
```

### 2. 给大脑侧（Gemini）导入技能

将本仓库中的 [`skills/auto-video-editor/SKILL.md`](skills/auto-video-editor/SKILL.md) 导入 Gemini 作为个人技能（或直接把本仓库地址发给支持技能安装的 Gemini 助手安装该 Skill）。之后只需对它说一句：**“启动自动剪辑视频”**，即可开始拍片。

---

## 四、仓库目录结构

```text
auto-video-editor/
├── LICENSE                         # PolyForm Noncommercial 1.0.0 非商用开源协议
├── README.md                       # 中文主说明文档
├── README_EN.md                    # 英文入口文档
├── AGENT_INSTALL.md                # 写给任意 AI Agent 看的全自动部署 SOP
├── config.example.json             # 跨平台配置模板（复制或由 setup.py 生成 config.json）
├── .gitignore                      # 屏蔽本地 config.json、缓存、字体与音视频大文件
├── rules/
│   ├── WORKFLOW_RULES.md           # 9 条核心施工铁律
│   └── GLOBAL_RULE_SNIPPET.md      # 可直接配入各 AI Agent 的精简全局规则片段
├── scripts/
│   ├── _common.py                  # UTF-8 控制台适配、防倒卖横幅与 config.json 解析
│   ├── setup.py                    # 一键初始化工作区、环境体检与思源黑体下载
│   ├── new_project.py              # 新建 YYYYMMDD_项目名 标准化工程
│   ├── intake_assets.py            # 方式 B 素材入库扫描与缩略图核对表生成
│   ├── qa_check.py                 # 4 道本地安检门质检脚本
│   ├── pack_colab.py               # 打包 colab_bundle.zip 与一键 run_colab.py
│   └── cleanup_cache.py            # 安全清理临时缓存与 03_build
├── skills/
│   └── auto-video-editor/
│       └── SKILL.md                # 大脑总控技能文档
└── templates/
    └── project_template/           # 标准化 00~05 六阶段项目目录模板
```

---

## 五、`config.example.json` 常用参数说明

首次运行 `python scripts/setup.py` 会自动生成本地 `config.json`（已被 `.gitignore` 忽略，不会上传）。常用参数如下：

| 参数字段 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `workspace_root` | `"./workspace"` | 你的视频工作区根目录（建议使用纯英文路径，如 `./workspace` 或 `~/auto-video-workspace`） |
| `cache_dir` | `"_cache"` | 临时缓存目录，强制隔离 Node / npm / Remotion / FFmpeg 缓存 |
| `fonts_dir` | `"_shared/fonts"` | 公共思源黑体存放目录 |
| `fonts` | `NotoSansSC-Regular.otf` / `Bold.otf` | 显式加载的常规体与粗体文件名 |
| `default_ratio` | `"9:16"` | 默认视频画幅，支持 `"9:16"`（竖屏）或 `"16:9"`（横屏） |
| `fps` | `30` | 默认帧率 |
| `voice` | `edge-tts` / `zh-CN-XiaoxiaoNeural` / `1.2` | 默认配音引擎、音色与语速倍率 |
| `render_strategy` | `"hybrid_colab_first"` | 算力策略：`"hybrid_colab_first"`（本地轻检 + Colab 重渲染）或 `"local_only"`（纯本地） |
| `audio_target_lufs` | `-14.0` | 成片目标综合响度（LUFS） |
| `subtitle_limits` | `16:9` 为 `14`，`9:16` 为 `11` | 字幕单行最大汉字数上限 |
| `safe_zone` | `9:16` 顶 `0.1` / 底 `0.22` / 右 `0.14`；`16:9` 底 `0.15` | 横竖屏安全区避让比例 |

---

## 六、开源协议与署名

- 本项目采用 **PolyForm Noncommercial License 1.0.0** 协议开源，完整条款见 [LICENSE](LICENSE)。
- 版权归属：**Copyright (c) 2026 Clark (2815005231-code)**
- 官方仓库：`https://github.com/2815005231-code/auto-video-editor`
