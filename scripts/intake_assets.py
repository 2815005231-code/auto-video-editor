# -*- coding: utf-8 -*-
"""扫描 01_raw_assets 原始素材，按修改时间排序生成缩略图核对表与清单（绝不改动原文件）。"""

from __future__ import annotations

import argparse
import io
import json
import math
import subprocess
import sys
from datetime import datetime
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from _common import (  # noqa: E402
    configure_utf8_console,
    get_fonts_paths,
    get_workspace_root,
    load_config,
)

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg"}


def load_font(font_bold: Path, size: int):
    from PIL import ImageFont

    if not font_bold.is_file():
        raise FileNotFoundError(
            f"缺少思源黑体粗体文件：{font_bold}\n"
            f"请先运行 python scripts/setup.py 下载字体，或将字体放入配置的 fonts_dir 目录。"
        )
    return ImageFont.truetype(str(font_bold), size)


def classify_file(path: Path) -> str | None:
    ext = path.suffix.lower()
    if ext in IMAGE_EXTS:
        return "图片"
    if ext in VIDEO_EXTS:
        return "视频"
    if ext in AUDIO_EXTS:
        return "音频"
    return None


def probe_duration(path: Path) -> float | None:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return None
    if res.returncode == 0 and res.stdout.strip():
        try:
            return round(float(res.stdout.strip()), 2)
        except ValueError:
            return None
    return None


def extract_video_frame(path: Path):
    from PIL import Image

    cmd = [
        "ffmpeg", "-v", "error",
        "-i", str(path),
        "-frames:v", "1",
        "-f", "image2pipe", "-vcodec", "png", "-",
    ]
    try:
        res = subprocess.run(cmd, capture_output=True)
    except FileNotFoundError:
        return None
    if res.returncode == 0 and res.stdout:
        try:
            return Image.open(io.BytesIO(res.stdout)).convert("RGB")
        except Exception:
            return None
    return None


def make_placeholder(font_bold: Path, w: int, h: int, bg: tuple[int, int, int], label: str):
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(img)
    font = load_font(font_bold, 26)
    bbox = draw.textbbox((0, 0), label, font=font)
    tx = (w - (bbox[2] - bbox[0])) // 2
    ty = (h - (bbox[3] - bbox[1])) // 2 - bbox[1]
    draw.text((tx, ty), label, font=font, fill=(235, 240, 250))
    return img


def fit_thumbnail(src, w: int, h: int):
    from PIL import Image

    canvas = Image.new("RGB", (w, h), (32, 34, 40))
    copy = src.convert("RGB")
    copy.thumbnail((w, h), Image.Resampling.LANCZOS)
    x = (w - copy.width) // 2
    y = (h - copy.height) // 2
    canvas.paste(copy, (x, y))
    return canvas


def truncate_text(text: str, max_chars: int = 22) -> str:
    return text if len(text) <= max_chars else text[: max_chars - 1] + "…"


def main() -> int:
    configure_utf8_console()

    parser = argparse.ArgumentParser(
        description="按修改时间整理 01_raw_assets 素材并生成带编号缩略图核对表"
    )
    parser.add_argument("--project", required=True, help="项目根目录路径")
    parser.add_argument("--config", default=None, help="可选：自定义 config.json 路径")
    args = parser.parse_args()

    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("错误：缺少 Pillow 库，请先运行：pip install Pillow", file=sys.stderr)
        return 1

    cfg, config_path = load_config(args.config)
    workspace_root = get_workspace_root(cfg, config_path)
    _, _, font_bold = get_fonts_paths(cfg, workspace_root)

    project_dir = Path(args.project).expanduser().resolve()
    raw_dir = project_dir / "01_raw_assets"
    review_dir = project_dir / "04_review"

    if not raw_dir.is_dir():
        print(f"错误：找不到素材目录：{raw_dir}", file=sys.stderr)
        return 1

    review_dir.mkdir(parents=True, exist_ok=True)

    candidates = []
    for p in raw_dir.rglob("*"):
        if not p.is_file() or p.name.startswith("."):
            continue
        kind = classify_file(p)
        if kind:
            stat = p.stat()
            candidates.append((stat.st_mtime, p.name, p, kind, stat.st_size))

    candidates.sort(key=lambda item: (item[0], item[1]))

    manifest = []
    cards = []
    thumb_w, thumb_h = 360, 202
    card_w, card_h = 360, 280
    font_idx = load_font(font_bold, 22)
    font_name = load_font(font_bold, 18)

    for i, (mtime, _, path, kind, size_bytes) in enumerate(candidates, start=1):
        code = f"#{i:02d}"
        mtime_str = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
        rel_path = path.relative_to(raw_dir).as_posix()
        duration = probe_duration(path) if kind in ("视频", "音频") else None

        manifest.append({
            "index": i,
            "code": code,
            "type": kind,
            "filename": path.name,
            "relative_path": rel_path,
            "size_bytes": size_bytes,
            "modified_time": mtime_str,
            "duration_sec": duration,
        })

        if kind == "图片":
            try:
                with Image.open(path) as im:
                    thumb = fit_thumbnail(im, thumb_w, thumb_h)
            except Exception:
                thumb = make_placeholder(font_bold, thumb_w, thumb_h, (90, 40, 40), "图片读取失败")
        elif kind == "视频":
            frame = extract_video_frame(path)
            thumb = (
                fit_thumbnail(frame, thumb_w, thumb_h)
                if frame
                else make_placeholder(font_bold, thumb_w, thumb_h, (90, 40, 40), "视频抽帧失败")
            )
        else:
            dur_txt = f"{duration:.1f}s" if duration is not None else "音频"
            thumb = make_placeholder(font_bold, thumb_w, thumb_h, (38, 66, 110), f"音频文件 ({dur_txt})")

        card = Image.new("RGB", (card_w, card_h), (248, 249, 252))
        card.paste(thumb, (0, 0))
        draw = ImageDraw.Draw(card)
        draw.rectangle([0, 0, card_w - 1, card_h - 1], outline=(210, 214, 222), width=2)
        tag = f"{code} [{kind}]" + (f" {duration:.1f}s" if duration is not None else "")
        draw.text((10, thumb_h + 8), tag, font=font_idx, fill=(20, 24, 31))
        draw.text((10, thumb_h + 42), truncate_text(path.name, 22), font=font_name, fill=(75, 82, 95))
        cards.append(card)

    sheet_path = review_dir / "intake_contact_sheet.png"
    if not cards:
        empty_img = make_placeholder(font_bold, 800, 220, (45, 48, 56), "01_raw_assets 中暂未发现图片/视频/音频素材")
        empty_img.save(sheet_path)
    else:
        cols = min(3, len(cards))
        rows = math.ceil(len(cards) / cols)
        pad = 20
        header_h = 64
        sheet_w = pad + cols * (card_w + pad)
        sheet_h = header_h + pad + rows * (card_h + pad)
        sheet = Image.new("RGB", (sheet_w, sheet_h), (255, 255, 255))
        draw = ImageDraw.Draw(sheet)
        title = f"素材入库顺序核对表（共 {len(cards)} 个文件，按修改时间升序）"
        draw.text((pad, 16), title, font=load_font(font_bold, 26), fill=(15, 23, 42))

        for idx, card in enumerate(cards):
            r, c = divmod(idx, cols)
            x = pad + c * (card_w + pad)
            y = header_h + pad + r * (card_h + pad)
            sheet.paste(card, (x, y))
        sheet.save(sheet_path)

    manifest_path = review_dir / "intake_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        f"素材入库核对清单（项目：{project_dir.name}）",
        f"扫描目录：{raw_dir}",
        f"共发现 {len(manifest)} 个素材文件（按修改时间从早到晚排列，未改名原文件）：",
        "-" * 60,
    ]
    for item in manifest:
        size_mb = item["size_bytes"] / (1024 * 1024)
        dur = f" | 时长 {item['duration_sec']}s" if item["duration_sec"] is not None else ""
        lines.append(
            f"{item['code']} [{item['type']}] {item['filename']} "
            f"| 时间 {item['modified_time']} | {size_mb:.2f} MB{dur}"
        )
    if not manifest:
        lines.append("（当前目录为空，请先将原始素材放入 01_raw_assets）")

    list_path = review_dir / "intake_list.txt"
    list_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"缩略图核对表：{sheet_path}")
    print(f"结构化清单：{manifest_path}")
    print(f"大白话清单：{list_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
