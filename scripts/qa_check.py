# -*- coding: utf-8 -*-
"""四道本地质检安检门：字体检查、字幕字数与乱码检查、关键帧拼图与安全区红框图、音频响度检测。"""

from __future__ import annotations

import argparse
import io
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from _common import (  # noqa: E402
    configure_utf8_console,
    get_fonts_paths,
    get_workspace_root,
    load_config,
)

HANZI_RE = re.compile(r"[\u4e00-\u9fff]")


def load_font(font_bold: Path, size: int):
    from PIL import ImageFont

    if not font_bold.is_file():
        raise FileNotFoundError(
            f"缺少思源黑体粗体文件：{font_bold}\n"
            f"请先运行 python scripts/setup.py 下载字体，或将字体放入配置的 fonts_dir 目录。"
        )
    return ImageFont.truetype(str(font_bold), size)


def probe_video(video_path: Path) -> tuple[float, int, int]:
    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height:format=duration",
        "-of", "json",
        str(video_path),
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError as exc:
        raise RuntimeError("未找到 ffprobe，请确认已安装 FFmpeg 并加入系统 PATH。") from exc
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe 检测视频失败：{res.stderr.strip()}")
    data = json.loads(res.stdout)
    duration = float(data.get("format", {}).get("duration") or 0.0)
    streams = data.get("streams") or []
    if not streams:
        raise RuntimeError("视频中未检测到有效视频流。")
    width = int(streams[0]["width"])
    height = int(streams[0]["height"])
    return duration, width, height


def extract_frame_at(video_path: Path, timestamp: float):
    from PIL import Image

    cmd = [
        "ffmpeg", "-v", "error",
        "-ss", f"{max(0.0, timestamp):.3f}",
        "-i", str(video_path),
        "-frames:v", "1",
        "-f", "image2pipe", "-vcodec", "png", "-",
    ]
    try:
        res = subprocess.run(cmd, capture_output=True)
    except FileNotFoundError as exc:
        raise RuntimeError("未找到 ffmpeg，请确认已安装 FFmpeg 并加入系统 PATH。") from exc
    if res.returncode != 0 or not res.stdout:
        cmd[4] = "0.000"
        res = subprocess.run(cmd, capture_output=True)
    if res.returncode != 0 or not res.stdout:
        raise RuntimeError(f"ffmpeg 抽帧失败（t={timestamp:.2f}s）")
    return Image.open(io.BytesIO(res.stdout)).convert("RGB")


def format_ts(sec: float) -> str:
    m, s = divmod(sec, 60)
    return f"{int(m):02d}:{s:04.1f}"


def build_contact_sheet(video_path: Path, duration: float, out_path: Path, font_bold: Path) -> int:
    from PIL import Image, ImageDraw

    count = min(9, max(1, math.ceil(duration))) if duration > 0 else 1
    timestamps = [duration * (i + 0.5) / count for i in range(count)] if duration > 0 else [0.0]

    cell_w, cell_h = 400, 225
    label_h = 36
    pad = 16
    cols = min(3, count)
    rows = math.ceil(count / cols)
    header_h = 56

    sheet = Image.new(
        "RGB",
        (pad + cols * (cell_w + pad), header_h + pad + rows * (cell_h + label_h + pad)),
        (255, 255, 255),
    )
    draw = ImageDraw.Draw(sheet)
    draw.text(
        (pad, 12),
        f"全片关键帧拼图（共 {count} 帧 | 总长 {duration:.2f}s）",
        font=load_font(font_bold, 24),
        fill=(15, 23, 42),
    )
    ts_font = load_font(font_bold, 18)

    for idx, ts in enumerate(timestamps):
        frame = extract_frame_at(video_path, ts)
        frame.thumbnail((cell_w, cell_h), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (cell_w, cell_h), (24, 24, 28))
        tile.paste(frame, ((cell_w - frame.width) // 2, (cell_h - frame.height) // 2))

        r, c = divmod(idx, cols)
        x = pad + c * (cell_w + pad)
        y = header_h + pad + r * (cell_h + label_h + pad)
        sheet.paste(tile, (x, y))
        draw.rectangle([x, y, x + cell_w - 1, y + cell_h + label_h - 1], outline=(200, 205, 215), width=2)
        draw.text((x + 10, y + cell_h + 6), f"#{idx + 1:02d}  时间点 {format_ts(ts)}", font=ts_font, fill=(30, 41, 59))

    sheet.save(out_path)
    return count


def build_safe_zone_image(
    video_path: Path,
    duration: float,
    ratio: str,
    out_path: Path,
    font_bold: Path,
    safe_zone_cfg: dict[str, Any],
) -> None:
    from PIL import Image, ImageDraw

    mid_ts = duration * 0.5 if duration > 0 else 0.0
    base = extract_frame_at(video_path, mid_ts).convert("RGBA")
    w, h = base.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    red_fill = (255, 40, 40, 85)
    red_line = (255, 30, 30, 235)
    font = load_font(font_bold, max(22, int(min(w, h) * 0.028)))

    if ratio == "9:16":
        sz = safe_zone_cfg.get("9:16") if isinstance(safe_zone_cfg.get("9:16"), dict) else {}
        top_pct = float(sz.get("top", 0.10))
        bot_pct = float(sz.get("bottom", 0.22))
        right_pct = float(sz.get("right", 0.14))

        top_h = int(h * top_pct)
        bot_y = int(h * (1.0 - bot_pct))
        right_x = int(w * (1.0 - right_pct))

        draw.rectangle([0, 0, w, top_h], fill=red_fill)
        draw.rectangle([0, bot_y, w, h], fill=red_fill)
        draw.rectangle([right_x, top_h, w, bot_y], fill=red_fill)
        draw.rectangle([4, top_h, right_x, bot_y], outline=red_line, width=6)

        draw.text((20, max(8, top_h // 2 - 14)), f"顶部避让区 ({int(round(top_pct * 100))}%)", font=font, fill=(255, 255, 255, 255))
        draw.text((20, bot_y + 20), f"底部文案/进度条避让区 ({int(round(bot_pct * 100))}%)", font=font, fill=(255, 255, 255, 255))
        draw.text((20, top_h + 18), f"9:16 安全区（右侧已避让 {int(round(right_pct * 100))}%）", font=font, fill=(255, 235, 80, 255))
    else:
        sz = safe_zone_cfg.get("16:9") if isinstance(safe_zone_cfg.get("16:9"), dict) else {}
        bot_pct = float(sz.get("bottom", 0.15))
        bot_y = int(h * (1.0 - bot_pct))
        draw.rectangle([0, bot_y, w, h], fill=red_fill)
        draw.rectangle([4, 4, w - 5, bot_y], outline=red_line, width=6)
        draw.text((24, bot_y + 20), f"底部进度条与文案避让区 ({int(round(bot_pct * 100))}%)", font=font, fill=(255, 255, 255, 255))
        draw.text((24, 24), "16:9 横屏安全区", font=font, fill=(255, 235, 80, 255))

    merged = Image.alpha_composite(base, overlay).convert("RGB")
    merged.save(out_path)


def check_srt(srt_path: Path, ratio: str, subtitle_limits: dict[str, Any]) -> tuple[bool, list[str]]:
    default_limit = 14 if ratio == "16:9" else 11
    limit = int(subtitle_limits.get(ratio, default_limit))
    notes = []
    ok = True
    try:
        raw = srt_path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return False, [f"字幕文件不是有效的 UTF-8 编码：{srt_path}"]

    if "\ufffd" in raw:
        ok = False
        notes.append("检测到乱码替换符（\\ufffd），请检查字幕编码。")

    blocks = [b.strip() for b in re.split(r"\r?\n\s*\r?\n", raw.strip()) if b.strip()]
    if not blocks:
        return False, ["字幕文件为空，未解析到任何字幕块。"]

    empty_blocks = []
    over_lines = []
    for idx, block in enumerate(blocks, start=1):
        lines = [ln.strip() for ln in block.splitlines()]
        text_lines = lines[2:] if len(lines) >= 2 and "-->" in lines[1] else lines
        non_empty = [ln for ln in text_lines if ln]
        if not non_empty:
            empty_blocks.append(idx)
            continue
        for ln in non_empty:
            hanzi_cnt = len(HANZI_RE.findall(ln))
            if hanzi_cnt > limit:
                over_lines.append(f"第 {idx} 条超长（{hanzi_cnt} 汉字 > {limit}）：{ln}")

    if empty_blocks:
        ok = False
        notes.append(f"存在空字幕块：第 {', '.join(map(str, empty_blocks))} 条")
    if over_lines:
        ok = False
        notes.append(f"以下字幕单行超出 {ratio} 汉字上限（<= {limit} 字）：")
        notes.extend(f"  - {item}" for item in over_lines)

    if ok:
        notes.append(f"共检查 {len(blocks)} 条字幕：无空字幕、无乱码，单行汉字数全部 <= {limit} 字。")
    return ok, notes


def check_loudness(video_path: Path, target_lufs: float) -> tuple[bool, str]:
    cmd = [
        "ffmpeg", "-hide_banner", "-nostats",
        "-i", str(video_path),
        "-af", f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11:print_format=json",
        "-f", "null", "-",
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return False, "未找到 ffmpeg，无法执行音频响度检测。"
    match = re.search(r"\{\s*\"input_i\"[\s\S]*?\}", res.stderr)
    if not match:
        return False, "未检测到有效音轨或响度数据（可能视频无声音）。"
    data = json.loads(match.group(0))
    val_str = str(data.get("input_i", ""))
    try:
        lufs = float(val_str)
    except ValueError:
        return False, f"响度数值异常（input_i={val_str}），可能为纯静音。"

    if math.isinf(lufs) or math.isnan(lufs):
        return False, f"音轨为纯静音（Integrated LUFS = {val_str}），不符合 {target_lufs:.1f} LUFS 标准。"

    passed = (target_lufs - 1.5) <= lufs <= (target_lufs + 1.5)
    verdict = "通过" if passed else f"未通过（超出 {target_lufs:.1f} ± 1.5 LU 范围）"
    return passed, f"实测综合响度：{lufs:.2f} LUFS（目标：{target_lufs:.1f} ± 1.5 LU）-> {verdict}"


def resolve_ratio(project_dir: Path, cli_ratio: str | None, width: int, height: int) -> str:
    if cli_ratio:
        return cli_ratio
    meta_path = project_dir / "00_docs" / "project_meta.json"
    if meta_path.is_file():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if meta.get("ratio") in ("16:9", "9:16"):
                return meta["ratio"]
        except Exception:
            pass
    return "9:16" if height > width else "16:9"


def main() -> int:
    configure_utf8_console()

    parser = argparse.ArgumentParser(description="本地四道质检安检门：字体/字幕/关键帧与安全区/音频响度")
    parser.add_argument("--project", required=True, help="项目根目录路径")
    parser.add_argument("--video", required=True, help="待检视频文件路径")
    parser.add_argument("--srt", default=None, help="可选：待检 SRT 字幕路径")
    parser.add_argument("--ratio", choices=["16:9", "9:16"], default=None, help="可选：画幅（默认读取 project_meta.json 或按视频分辨率判断）")
    parser.add_argument("--config", default=None, help="可选：自定义 config.json 路径")
    args = parser.parse_args()

    try:
        import PIL  # noqa: F401
    except ImportError:
        print("错误：缺少 Pillow 库，请先运行：pip install Pillow", file=sys.stderr)
        return 1

    cfg, config_path = load_config(args.config)
    workspace_root = get_workspace_root(cfg, config_path)
    _, font_regular, font_bold = get_fonts_paths(cfg, workspace_root)
    safe_zone_cfg = cfg.get("safe_zone") if isinstance(cfg.get("safe_zone"), dict) else {}
    subtitle_limits = cfg.get("subtitle_limits") if isinstance(cfg.get("subtitle_limits"), dict) else {}
    target_lufs = float(cfg.get("audio_target_lufs") or -14.0)

    project_dir = Path(args.project).expanduser().resolve()
    video_path = Path(args.video).expanduser().resolve()
    review_dir = project_dir / "04_review"
    review_dir.mkdir(parents=True, exist_ok=True)

    if not video_path.is_file():
        print(f"错误：找不到待检视频：{video_path}", file=sys.stderr)
        return 1

    # 1. 字体检查
    reg_ok = font_regular.is_file() and font_regular.stat().st_size > 0
    bold_ok = font_bold.is_file() and font_bold.stat().st_size > 0
    font_ok = reg_ok and bold_ok

    duration, width, height = probe_video(video_path)
    ratio = resolve_ratio(project_dir, args.ratio, width, height)

    # 2. 字幕检查
    if args.srt:
        srt_path = Path(args.srt).expanduser().resolve()
        if not srt_path.is_file():
            srt_ok, srt_notes = False, [f"找不到指定字幕文件：{srt_path}"]
        else:
            srt_ok, srt_notes = check_srt(srt_path, ratio, subtitle_limits)
    else:
        srt_ok, srt_notes = True, ["未提供 --srt 参数，跳过字幕检查。"]

    # 3. 关键帧拼图 + 安全区红框图
    contact_path = review_dir / "contact_sheet.png"
    safe_zone_path = review_dir / "safe_zone_check.png"
    frame_cnt = build_contact_sheet(video_path, duration, contact_path, font_bold)
    build_safe_zone_image(video_path, duration, ratio, safe_zone_path, font_bold, safe_zone_cfg)

    # 4. 响度检查
    loud_ok, loud_msg = check_loudness(video_path, target_lufs)

    all_ok = font_ok and srt_ok and loud_ok
    report_lines = [
        "========================================",
        f"视频质检报告（项目：{project_dir.name}）",
        "========================================",
        f"待检视频：{video_path}",
        f"视频信息：{width}x{height} | 时长 {duration:.2f}s | 判定画幅：{ratio}",
        "",
        f"【1. 思源黑体检查】：{'通过' if font_ok else '未通过'}",
        f"  - Regular：{font_regular} ({'正常' if reg_ok else '缺失或为空'})",
        f"  - Bold   ：{font_bold} ({'正常' if bold_ok else '缺失或为空'})",
        "",
        f"【2. 字幕规范检查】：{'通过' if srt_ok else '未通过'}",
        *[f"  {ln}" for ln in srt_notes],
        "",
        "【3. 视觉抽帧与安全区预览】：已生成（请人工目视确认）",
        f"  - 关键帧拼图（{frame_cnt} 帧）：{contact_path}",
        f"  - 安全区红框图：{safe_zone_path}",
        "",
        f"【4. 音频响度检测】：{'通过' if loud_ok else '未通过'}",
        f"  - {loud_msg}",
        "",
        "----------------------------------------",
        f"综合结论：{'全部自动项通过，请查看两张预览图确认视觉效果。' if all_ok else '存在未通过项，请按上方提示修正后再出片。'}",
    ]

    report_path = review_dir / "qa_report.txt"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    print(f"质检报告：{report_path}")
    print(f"关键帧拼图：{contact_path}")
    print(f"安全区预览：{safe_zone_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
