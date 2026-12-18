# AI 视频工作流施工规范（WORKFLOW_RULES）

> 适用范围：`<workspace_root>` 下的所有 AI 视频制作任务。具体路径与参数以 `config.json`（参考 `config.example.json`）为准。执行任何步骤前必须完整阅读并严格遵守以下 9 条铁律。

---

## 1. 角色与汇报
- 用户可能不熟悉命令行与编程环境，AI 负责本地命令执行、脚本运行与文件整理。
- 每次汇报一律使用通俗大白话，并明确列出生成或修改的实际文件路径。
- **严格分步推进**：每完成当前步骤就立刻停下来汇报结果并等待指令，严禁擅自跳步或提前执行后续步骤。

## 2. 目录与系统盘保护
- 所有新视频工程统一建在 `<workspace_root>/YYYYMMDD_项目名/`，必须从模板目录 `templates/project_template` 完整复制生成。
- 所有 Node / npm / Remotion / FFmpeg 临时缓存强制指向 `<workspace_root>/<cache_dir>`（默认为 `<workspace_root>/_cache/`，对应 `npm`、`remotion`、`temp` 子目录），严禁在系统盘或用户主目录堆积缓存。

## 3. 文案绝对锁死
- `00_docs/` 中经用户确认的口播稿、字幕表与分镜表为唯一依据。
- 严禁擅自改字、漏字、添字，严禁破坏中英文之间以及中文与数字之间的间距。

## 4. 素材入库防乱序（方式 B）
- 用户从免费网页工具（如 Google Flow / Veo / Nano Banana / 网页版 Gemini 等）下载的原始文件，会直接放进 `01_raw_assets/`，不做手动改名。
- AI 必须先按文件修改/下载时间排序，生成带编号的缩略图核对表输出到 `04_review/`。
- 等用户花 10 秒确认顺序无误后，再进行规范命名与剪辑；**严禁盲猜顺序直接硬剪**。

## 5. 三模式与双引擎
- **模式 A（干货教程 / 工具拆解）**：主力使用 Remotion。
- **模式 B（AI 视觉短片 / 宣传片）**：主力使用 Python + FFmpeg。
- **模式 C（混合型）**：使用 Remotion 制作卡片与字幕 + FFmpeg 进行片段混剪。
- **画面防抖红线**：FFmpeg 严禁使用未超采样平滑处理的整数像素 `zoompan` 滤镜（防止画面抖动）。

## 6. 配音与 BGM
- **日常默认配音**：使用免费 `edge-tts` 本地生成配音（读取 `config.json` 中 `voice` 配置），默认音色固定为 `zh-CN-XiaoxiaoNeural`，统一 `1.2x` 语速。
- **手动/Gemini 配音覆盖**：若 `01_raw_assets/` 中放入了用户下载的 Gemini 合成 WAV 或其他手动配音文件，则改用该音频，并做保调 `1.2x` 变速处理（`atempo=1.2`）。
- **BGM 与混音**：不建本地大曲库，按需读取 `01_raw_assets/` 中的单首 BGM，自动做人声闪避（`sidechain`），并将成片整体响度校准至 `config.json` 的 `audio_target_lufs`（默认 `-14.0 LUFS`）。

## 7. 横竖屏双安全区与思源黑体防错字
- **画幅锁定**：每次按项目蓝图与 `config.json` 锁定以下两种规格之一（默认 `30fps`）：
  - 横屏 `16:9`：`1920x1080`，`30fps`
  - 竖屏 `9:16`：`1080x1920`，`30fps`
- **双画幅安全区**（读取 `config.json` 中的 `safe_zone`）：
  - 竖屏 `9:16`：顶部留白 `>= 10%`、底部留白 `>= 22%`、右侧留白 `>= 14%`。
  - 横屏 `16:9`：底部留白 `>= 15%`，字幕必须避开进度条和标题文案区。
- **字幕规范**：默认白字黑描边、安全区内居中、重点词黄字高亮；单行汉字上限（读取 `config.json` 中的 `subtitle_limits`）为**横屏 `<= 14` 字、竖屏 `<= 11` 字**。
- **字体锁定**：强制按显式路径加载 `<workspace_root>/<fonts_dir>/` 里的免费思源黑体（`NotoSansSC-Regular.otf` 与 `NotoSansSC-Bold.otf`），严禁依赖系统默认字体（防止渲染缺字/错字）。

## 8. 轻重分离算力与 4 道安检门
- **本地轻量质检（输出至 `04_review/`）**：15 秒样片、Remotion 快速预览、全片关键帧拼图（Contact Sheet）、安全区红框预览图、字幕/字体自检报告，一律在本地 `<workspace_root>` 快速生成。
- **渲染策略（读取 `config.json` 的 `render_strategy`）**：
  - `hybrid_colab_first`（默认）：待用户确认 `04_review/` 无误后，最终高清全片渲染与重算力 FFmpeg 混剪优先打包为 `colab_bundle.zip`（**必须打包进思源黑体字体文件**）和一键脚本 `run_colab.py`，交由用户手动上传至 Google Colab 运行；若 Colab 积分或额度耗尽，再自动切换本地电脑兜底渲染并输出到 `05_final/`。
  - `local_only`：全程在本地完成轻检与高清全片渲染，直接将成片输出到 `05_final/`。

## 9. 成片收尾清理
- 成片验收通过后，自动清理 `03_build/` 临时文件和 `<workspace_root>/<cache_dir>/` 缓存。
- 最终仅保留 `00_docs/`、`01_raw_assets/` 和 `05_final/`。

---

## 跨平台环境提示
- 思源黑体路径以 `config.json` 中的 `fonts_dir` 与 `fonts` 字段为准（默认 `<workspace_root>/_shared/fonts/NotoSansSC-Regular.otf` 和 `NotoSansSC-Bold.otf`）。
- **Windows 用户提示**：在 Windows PowerShell 中调用 npm / npx 时统一使用 `npm.cmd` / `npx.cmd`，严禁修改系统全局执行策略。
- **macOS / Linux 用户提示**：直接使用标准 `npm` / `npx` 即可。
