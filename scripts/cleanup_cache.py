# -*- coding: utf-8 -*-
"""成片验收后清理项目 03_build 临时文件与全局缓存，严守保护白名单。"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from _common import (  # noqa: E402
    REPO_ROOT,
    configure_utf8_console,
    get_cache_dir,
    get_workspace_root,
    load_config,
)

PROTECTED_NAMES = {"00_docs", "01_raw_assets", "05_final", "WORKFLOW_RULES.md"}


def dir_stats(target_dir: Path) -> tuple[int, int]:
    if not target_dir.is_dir():
        return 0, 0
    files = 0
    total_bytes = 0
    for p in target_dir.rglob("*"):
        if p.is_file():
            files += 1
            total_bytes += p.stat().st_size
    return files, total_bytes


def clear_dir_contents(target_dir: Path) -> None:
    if not target_dir.is_dir():
        return
    for child in target_dir.iterdir():
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child)
        else:
            child.unlink()


def main() -> int:
    configure_utf8_console()

    parser = argparse.ArgumentParser(
        description="清理指定项目的 03_build 临时文件以及全局 temp/remotion 缓存"
    )
    parser.add_argument("--project", required=True, help="项目根目录路径")
    parser.add_argument("--dry-run", action="store_true", help="仅预览可释放空间（MB），不实际删除")
    parser.add_argument("--config", default=None, help="可选：自定义 config.json 路径")
    args = parser.parse_args()

    cfg, config_path = load_config(args.config)
    workspace_root = get_workspace_root(cfg, config_path)
    cache_dir = get_cache_dir(cfg, workspace_root)
    cache_targets = [
        cache_dir / "temp",
        cache_dir / "remotion",
    ]

    project_dir = Path(args.project).expanduser().resolve()
    forbidden_roots = {workspace_root, REPO_ROOT.resolve(), Path(project_dir.anchor)}
    if not project_dir.is_dir() or project_dir in forbidden_roots:
        print(f"错误：请提供具体的项目目录（不能是根目录或工作区根目录）：{project_dir}", file=sys.stderr)
        return 1

    if project_dir.name in PROTECTED_NAMES or not (project_dir / "03_build").is_dir():
        print(f"错误：目标目录缺少 03_build，疑似非标准项目目录，已中止：{project_dir}", file=sys.stderr)
        return 1

    targets = [project_dir / "03_build", *cache_targets]

    total_files = 0
    total_bytes = 0
    mode_tag = "【预览模式 --dry-run，不删除】" if args.dry_run else "【执行清理】"
    print(mode_tag)

    for t in targets:
        f_cnt, b_cnt = dir_stats(t)
        total_files += f_cnt
        total_bytes += b_cnt
        mb = b_cnt / (1024 * 1024)
        print(f"  - {t}：{f_cnt} 个文件，{mb:.2f} MB")
        if not args.dry_run:
            clear_dir_contents(t)

    total_mb = total_bytes / (1024 * 1024)
    if args.dry_run:
        print(f"预计可释放总空间：{total_mb:.2f} MB（共 {total_files} 个文件）。")
    else:
        print(f"清理完成！共释放空间：{total_mb:.2f} MB（已清理 {total_files} 个文件）。")

    print("受保护目录/文件均未触碰：00_docs、01_raw_assets、05_final、WORKFLOW_RULES.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
