# -*- coding: utf-8 -*-
"""从标准模板新建 YYYYMMDD_项目名 工程目录并写入 project_meta.json。"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from _common import (  # noqa: E402
    configure_utf8_console,
    get_fonts_paths,
    get_template_dir,
    get_workspace_root,
    load_config,
    print_open_source_banner,
)

RATIO_MAP = {
    "16:9": (1920, 1080),
    "9:16": (1080, 1920),
}

INVALID_CHARS = re.compile(r'[<>:"/\\|?*]')


def main() -> int:
    configure_utf8_console()
    print_open_source_banner()

    parser = argparse.ArgumentParser(
        description="从标准模板新建 <workspace_root>/YYYYMMDD_项目名 工程目录"
    )
    parser.add_argument("--name", required=True, help="项目名称（支持中文，不含非法路径字符）")
    parser.add_argument("--mode", required=True, choices=["A", "B", "C"], help="制作模式：A=Remotion教程 B=FFmpeg短片 C=混合")
    parser.add_argument("--ratio", choices=["16:9", "9:16"], default=None, help="视频画幅：16:9 或 9:16（默认读取 config.json）")
    parser.add_argument("--config", default=None, help="可选：自定义 config.json 路径")
    args = parser.parse_args()

    cfg, config_path = load_config(args.config)
    workspace_root = get_workspace_root(cfg, config_path)
    template_dir = get_template_dir(workspace_root)
    _, font_regular, font_bold = get_fonts_paths(cfg, workspace_root)

    ratio = args.ratio or str(cfg.get("default_ratio") or "9:16")
    if ratio not in RATIO_MAP:
        print(f"错误：不支持的画幅配置：{ratio}（仅支持 16:9 或 9:16）", file=sys.stderr)
        return 1

    clean_name = args.name.strip()
    if not clean_name or clean_name in {".", ".."} or INVALID_CHARS.search(clean_name):
        print('错误：项目名不能为空、"." 或 ".."，且不能包含 <>:"/\\|?* 等非法字符。', file=sys.stderr)
        return 1

    if not template_dir.is_dir():
        print(f"错误：找不到项目模板目录：{template_dir}", file=sys.stderr)
        return 1

    date_prefix = datetime.now().strftime("%Y%m%d")
    folder_name = f"{date_prefix}_{clean_name}"
    target_dir = workspace_root / folder_name

    if target_dir.exists():
        print(f"错误：目标项目目录已存在，为防覆盖已中止：{target_dir}", file=sys.stderr)
        return 1

    shutil.copytree(template_dir, target_dir, ignore=shutil.ignore_patterns(".gitkeep"))

    width, height = RATIO_MAP[ratio]
    voice_cfg = cfg.get("voice") if isinstance(cfg.get("voice"), dict) else {}
    meta = {
        "project_name": clean_name,
        "folder_name": folder_name,
        "project_dir": str(target_dir),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "mode": args.mode,
        "ratio": ratio,
        "resolution": f"{width}x{height}",
        "width": width,
        "height": height,
        "fps": int(cfg.get("fps") or 30),
        "render_strategy": str(cfg.get("render_strategy") or "hybrid_colab_first"),
        "tts": {
            "engine": str(voice_cfg.get("engine") or "edge-tts"),
            "voice": str(voice_cfg.get("name") or "zh-CN-XiaoxiaoNeural"),
            "speed": float(voice_cfg.get("rate") or 1.2),
        },
        "fonts": {
            "regular": str(font_regular),
            "bold": str(font_bold),
        },
        "audio_target_lufs": float(cfg.get("audio_target_lufs") or -14.0),
    }

    meta_path = target_dir / "00_docs" / "project_meta.json"
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"项目创建成功：{target_dir}")
    print(f"元数据已写入：{meta_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
