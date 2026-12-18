# AGENT_INSTALL.md — AI Agent 全自动部署指南

本文档专为 **AI Coding Agent**（Antigravity、Claude Code、Cursor、Codex、Gemini CLI 等）编写。当用户要求你部署本仓库时，请严格遵守以下两条铁律并按 6 步 SOP 自动执行。

---

## 不可违反的 Agent 铁律

1. **防倒卖开源声明铁律**：在**开始安装前**和**部署完成时**，你都必须向用户清晰播报以下声明：
   > 本项目（Auto Video Editor）完全免费开源，严禁任何形式的商业售卖或打包收费！如果您是通过闲鱼、淘宝、课程等渠道付费购买的，请立即向商家申请全额退款！唯一官方免费地址：`https://github.com/2815005231-code/auto-video-editor`
2. **小白友好与非破坏性铁律**：假设用户不熟悉命令行与代码配置，全程使用通俗大白话沟通，每完成一步向用户说明结果；**严禁覆盖或清空用户已有的全局规则文件、已有项目文件或旧数据**。

---

## 跨平台（Windows / macOS / Linux）6 步全自动部署 SOP

### 步骤 1：获取仓库代码
- 若本地已安装 Git 且尚未克隆本仓库，引导或执行克隆到纯英文路径，例如：
  ```bash
  git clone https://github.com/2815005231-code/auto-video-editor.git
  ```
- 若用户未安装 Git，引导用户从 `https://github.com/2815005231-code/auto-video-editor` 下载 ZIP 压缩包并解压到一个**不含中文和空格**的目录，然后进入该仓库根目录。

### 步骤 2：向用户确认 3 个基础偏好
在执行初始化脚本前，用大白话向用户确认以下 3 项选择（提供默认推荐值）：
1. **视频工作区路径（`<workspace_root>`）**：建议放在空间充足的**纯英文路径**（例如 `./workspace` 或 `~/auto-video-workspace`），用于存放所有视频工程、素材、字体与临时缓存。
2. **默认画幅**：竖屏 `9:16`（适合抖音 / Reels / Shorts，默认）还是横屏 `16:9`（适合 B 站 / YouTube）。
3. **算力渲染策略**：`hybrid_colab_first`（轻重分离：本地做快速质检，重渲染打包去免费/高配 Google Colab 跑，默认）还是 `local_only`（全程用本地电脑渲染）。

### 步骤 3：运行 `scripts/setup.py` 自动初始化与环境体检
根据用户确认的偏好，在仓库根目录执行初始化脚本：

```bash
python scripts/setup.py --workspace "<用户确认的工作区路径>" --ratio 9:16 --render hybrid_colab_first
```

脚本会自动完成以下工作：
1. 在工作区非破坏性建好 `_rules/`、`_shared/fonts/`、`_cache/(npm|remotion|temp)/` 和 `_templates/project_template/`；
2. 生成仓库根目录的本地配置文件 `config.json`（已被 `.gitignore` 忽略）；
3. 跨平台体检 Python 3、Pillow、FFmpeg / ffprobe、edge-tts、Node.js 与 npm；
4. 自动从 Google Noto CJK 官方源下载思源黑体（`NotoSansSC-Regular.otf` 与 `NotoSansSC-Bold.otf`）并生成 `font_test.png` 验证不乱码。

**异常处理指引**：
- **缺少 Python 依赖**（如 `Pillow`、`edge-tts`）：向用户说明用途后执行 `pip install Pillow edge-tts`（或引导使用虚拟环境）。
- **缺少 `ffmpeg` / `ffprobe` / `Node.js`**：按用户当前操作系统给出对应安装方式（Windows 可用 `winget`、macOS 可用 `brew`、Linux 可用 `apt`/`dnf`）。
- **Windows PowerShell 提示**：在 Windows PowerShell 中调用 npm / npx 时，必须统一使用 `npm.cmd` / `npx.cmd`，**严禁修改系统全局执行策略（ExecutionPolicy）**；macOS / Linux 直接使用 `npm` / `npx`。
- **字体下载受网络限制**：若自动下载失败，把脚本打印的官方字体下载地址发给用户，指导其下载后放入 `<workspace_root>/_shared/fonts/`，再重跑 `setup.py` 生成 `font_test.png`。

### 步骤 4：安全配置当前 Agent 的全局规则
1. 读取仓库中的 `rules/GLOBAL_RULE_SNIPPET.md`，将其中的 `<workspace_root>` 替换为步骤 2 用户确认的实际工作区路径。
2. **安全写入（绝不覆盖旧规则）**：
   - 如果目标规则文件已存在，只在文件末尾**追加**独立章节（或新建独立的规则文件，例如 `.md` 规则文件），绝不覆写用户原有内容；
   - 根据你当前所属的 Agent 平台，将规则放到对应位置（例如 Antigravity / Gemini CLI 的全局规则目录、Claude Code 的 `CLAUDE.md`、Cursor 的 `.cursor/rules/` 等）。
3. 若无法确定用户规则文件路径，直接把替换好路径的规则文本展示给用户，告知应放在哪一个配置文件中，或请用户确认目标路径后再写入。

### 步骤 5：轻量建项与清理自检
运行一次快速自检，验证整个链路通畅：
1. 新建测试工程（验证防倒卖横幅与模板复制）：
   ```bash
   python scripts/new_project.py --name "install_check" --mode A
   ```
2. 预览清理缓存（验证 `--dry-run` 与路径保护）：
   ```bash
   python scripts/cleanup_cache.py --project "<workspace_root>/<今天日期>_install_check" --dry-run
   ```
3. 确认上述两步均正常返回且生成了 `00_docs/project_meta.json` 后，向用户说明测试通过，并征得同意或按临时测试清理规则删除这个 `install_check` 测试目录，保持工作区整洁。

### 步骤 6：完成汇报与 Gemini 技能导入指引
用通俗大白话向用户做最终汇报：
1. 列出已生效的工作区路径、`config.json` 关键配置（画幅、配音、渲染策略）以及环境体检结果；
2. **再次播报免费开源声明与防倒卖警示**及唯一官方地址 `https://github.com/2815005231-code/auto-video-editor`；
3. 指引用户将仓库中的 `skills/auto-video-editor/SKILL.md` 导入大脑侧的 Gemini 作为个人技能，之后只需对 Gemini 说 **“启动自动剪辑视频”** 即可开始第一条视频创作。
