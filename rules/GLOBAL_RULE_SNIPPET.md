# AI 视频工作流全局规则（精简版）

> 请将 `<workspace_root>` 与你本地 `config.json` 中配置的 `workspace_root` 保持一致。

凡是在 `<workspace_root>` 目录下执行任何视频制作任务，必须严格遵守：
1. 开工前先读取 `config.json`（参考 `config.example.json`）与 `WORKFLOW_RULES.md`（位于仓库 `rules/WORKFLOW_RULES.md` 或当前项目根目录），并严格执行其全部 9 条铁律。
2. 全程使用通俗大白话汇报，每次汇报明确列出生成或修改的实际文件路径。
3. 所有 Node / npm / Remotion / FFmpeg 临时缓存强制指向 `<workspace_root>/_cache/`（以 `config.json` 中的 `cache_dir` 为准），避免占用系统盘或主目录空间。
4. 严格分步推进：每完成当前一步就停下来汇报并等待指令，严禁擅自跳步；Windows PowerShell 用户调用 npm / npx 时统一使用 `npm.cmd` / `npx.cmd`。
