# -*- coding: utf-8 -*-
"""跨平台公共工具模块：UTF-8 控制台适配、防倒卖开源横幅与 config.json 解析。"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = REPO_ROOT / "config.json"
EXAMPLE_CONFIG_PATH = REPO_ROOT / "config.example.json"

OPEN_SOURCE_BANNER_TEXT = (
    "【免费开源声明】Auto Video Editor 完全免费开源，严禁商业售卖或打包收费！"
    "如您是通过闲鱼、淘宝、课程等渠道付费购买，请立即向商家申请全额退款！"
    "唯一官方免费地址：https://github.com/2815005231-code/auto-video-editor"
)


def configure_utf8_console() -> None:
    """确保 Windows / macOS / Linux 终端均以 UTF-8 输出中文，避免乱码。"""
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def print_open_source_banner() -> None:
    """在终端首行打印醒目的免费开源防倒卖横幅。"""
    configure_utf8_console()
    line = "=" * 72
    print(line)
    print(OPEN_SOURCE_BANNER_TEXT)
    print(line)


def resolve_config_path(config_arg: str | None = None) -> Path:
    """优先使用 --config 参数路径，否则使用仓库根目录 config.json。"""
    if config_arg:
        return Path(config_arg).expanduser().resolve()
    return DEFAULT_CONFIG_PATH


def load_config(config_arg: str | None = None) -> tuple[dict[str, Any], Path]:
    """读取并校验 config.json，缺失时给出友好的初始化指引。"""
    configure_utf8_console()
    config_path = resolve_config_path(config_arg)
    if not config_path.is_file():
        print(
            f"错误：未找到配置文件：{config_path}\n"
            f"请先运行初始化脚本生成配置，例如：\n"
            f'  python scripts/setup.py --workspace "<工作区路径>"',
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        data = json.loads(config_path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        print(
            f"错误：配置文件 JSON 格式有误（{config_path}）：{exc}",
            file=sys.stderr,
        )
        sys.exit(1)

    if not isinstance(data, dict):
        print(f"错误：配置文件根节点必须是 JSON 对象：{config_path}", file=sys.stderr)
        sys.exit(1)

    return data, config_path


def _resolve_subpath(raw_value: str, base_dir: Path) -> Path:
    p = Path(raw_value).expanduser()
    if p.is_absolute():
        return p.resolve()
    return (base_dir / p).resolve()


def get_workspace_root(cfg: dict[str, Any], config_path: Path) -> Path:
    raw = str(cfg.get("workspace_root") or "./workspace")
    return _resolve_subpath(raw, config_path.parent)


def get_cache_dir(cfg: dict[str, Any], workspace_root: Path) -> Path:
    raw = str(cfg.get("cache_dir") or "_cache")
    return _resolve_subpath(raw, workspace_root)


def get_fonts_paths(cfg: dict[str, Any], workspace_root: Path) -> tuple[Path, Path, Path]:
    raw_dir = str(cfg.get("fonts_dir") or "_shared/fonts")
    fonts_dir = _resolve_subpath(raw_dir, workspace_root)
    fonts_cfg = cfg.get("fonts") if isinstance(cfg.get("fonts"), dict) else {}
    reg_name = str(fonts_cfg.get("regular") or "NotoSansSC-Regular.otf")
    bold_name = str(fonts_cfg.get("bold") or "NotoSansSC-Bold.otf")
    return fonts_dir, fonts_dir / reg_name, fonts_dir / bold_name


def get_template_dir(workspace_root: Path) -> Path:
    ws_template = workspace_root / "_templates" / "project_template"
    if ws_template.is_dir():
        return ws_template
    return REPO_ROOT / "templates" / "project_template"
