# -*- coding: utf-8 -*-
"""一键初始化工作区、生成 config.json、跨平台环境体检并准备思源黑体。"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from _common import (  # noqa: E402
    EXAMPLE_CONFIG_PATH,
    REPO_ROOT,
    configure_utf8_console,
    print_open_source_banner,
    resolve_config_path,
)

FONT_URLS = {
    "NotoSansSC-Regular.otf": (
        "https://raw.githubusercontent.com/notofonts/noto-cjk/main/"
        "Sans/OTF/SimplifiedChinese/NotoSansSC-Regular.otf"
    ),
    "NotoSansSC-Bold.otf": (
        "https://raw.githubusercontent.com/notofonts/noto-cjk/main/"
        "Sans/OTF/SimplifiedChinese/NotoSansSC-Bold.otf"
    ),
}

PROJECT_STAGE_DIRS = (
    "00_docs",
    "01_raw_assets",
    "02_audio",
    "03_build",
    "04_review",
    "05_final",
)


def copy_if_missing(src: Path, dst: Path) -> str:
    if dst.exists():
        return f"保留已有文件：{dst}"
    if not src.is_file():
        return f"跳过（源文件缺失）：{src}"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return f"已同步：{dst}"


def _run_version(cmd: list[str]) -> tuple[bool, str]:
    try:
        res = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=8
        )
        if res.returncode == 0:
            first_line = (res.stdout or res.stderr).strip().splitlines()[0] if (res.stdout or res.stderr).strip() else "已安装"
            return True, first_line
        return False, f"返回码 {res.returncode}"
    except FileNotFoundError:
        return False, "未在 PATH 中找到"
    except Exception as exc:
        return False, str(exc)


def check_environment() -> bool:
    """跨平台体检运行环境，返回 Pillow 是否可用。"""
    print("\n[环境体检] 当前系统："
          f"{platform.system()} {platform.release()} ({platform.machine()})")

    # 1. Python 3
    py_ver = platform.python_version()
    print(f"  [正常] Python 3：{py_ver} ({sys.executable})")

    # 2. Pillow
    pillow_ok = importlib.util.find_spec("PIL") is not None
    if pillow_ok:
        import PIL
        print(f"  [正常] Pillow：{PIL.__version__}")
    else:
        print("  [缺失] Pillow：未安装（可运行 pip install Pillow）")

    # 3. FFmpeg / ffprobe
    for tool in ("ffmpeg", "ffprobe"):
        exe = shutil.which(tool)
        if exe:
            ok, ver = _run_version([exe, "-version"])
            tag = "[正常]" if ok else "[异常]"
            print(f"  {tag} {tool}：{ver}")
        else:
            print(f"  [缺失] {tool}：未安装或未加入 PATH")

    # 4. edge-tts
    edge_exe = shutil.which("edge-tts")
    edge_mod = importlib.util.find_spec("edge_tts") is not None
    if edge_exe:
        print(f"  [正常] edge-tts CLI：{edge_exe}")
    elif edge_mod:
        print("  [正常] edge-tts Python 模块：已安装（可通过 python -m edge_tts 调用）")
    else:
        print("  [缺失] edge-tts：未安装（可运行 pip install edge-tts）")

    # 5. Node.js
    node_exe = shutil.which("node")
    if node_exe:
        ok, ver = _run_version([node_exe, "-v"])
        print(f"  {'[正常]' if ok else '[异常]'} Node.js：{ver}")
    else:
        print("  [缺失] Node.js：未安装（模式 A/C 使用 Remotion 时需要）")

    # 6. npm（Windows 优先探测 npm.cmd）
    npm_candidates = ["npm.cmd", "npm"] if os.name == "nt" else ["npm"]
    npm_exe = next((shutil.which(c) for c in npm_candidates if shutil.which(c)), None)
    if npm_exe:
        ok, ver = _run_version([npm_exe, "-v"])
        print(f"  {'[正常]' if ok else '[异常]'} npm ({Path(npm_exe).name})：v{ver.lstrip('v')}")
    else:
        print("  [缺失] npm：未安装（模式 A/C 使用 Remotion 时需要）")

    return pillow_ok


def download_fonts(fonts_dir: Path) -> None:
    """从 Google Noto CJK 官方源下载思源黑体 Regular/Bold（已存在则跳过）。"""
    print("\n[字体准备] 正在检查思源黑体（Noto Sans CJK SC）...")
    for filename, url in FONT_URLS.items():
        target = fonts_dir / filename
        if target.is_file() and target.stat().st_size > 100 * 1024:
            size_mb = target.stat().st_size / (1024 * 1024)
            print(f"  [跳过] 已存在有效字体：{target} ({size_mb:.2f} MB)")
            continue

        part = fonts_dir / f"{filename}.part"
        print(f"  [下载] {filename} <- {url}")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "AutoVideoEditor-Setup/1.0"})
            with urllib.request.urlopen(req, timeout=60) as resp, open(part, "wb") as out:
                shutil.copyfileobj(resp, out)
            part.replace(target)
            size_mb = target.stat().st_size / (1024 * 1024)
            print(f"  [完成] 已保存：{target} ({size_mb:.2f} MB)")
        except Exception as exc:
            if part.exists():
                part.unlink()
            print(
                f"  [警告] 下载 {filename} 失败：{exc}\n"
                f"         请手动从以下地址下载并放到 {target}：\n"
                f"         {url}"
            )


def generate_font_test(fonts_dir: Path) -> None:
    """使用 Pillow 渲染 font_test.png 验证思源黑体无乱码。"""
    reg = fonts_dir / "NotoSansSC-Regular.otf"
    bold = fonts_dir / "NotoSansSC-Bold.otf"
    if not (reg.is_file() and bold.is_file()):
        print("  [提示] 暂缺思源黑体 Regular/Bold，跳过生成 font_test.png。")
        return

    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (960, 240), (24, 28, 36))
    draw = ImageDraw.Draw(img)
    f_bold = ImageFont.truetype(str(bold), 34)
    f_reg = ImageFont.truetype(str(reg), 26)
    draw.text((36, 42), "思源黑体 Bold 测试：Auto Video Editor 2026", font=f_bold, fill=(255, 220, 90))
    draw.text((36, 118), "思源黑体 Regular 测试：中英文与数字 123456 间距正常", font=f_reg, fill=(240, 244, 250))
    out_path = fonts_dir / "font_test.png"
    img.save(out_path)
    print(f"  [完成] 已生成字体验证图：{out_path}")


def main() -> int:
    configure_utf8_console()
    print_open_source_banner()

    parser = argparse.ArgumentParser(description="一键初始化 Auto Video Editor 工作区与 config.json")
    parser.add_argument("--workspace", required=True, help="工作区根目录路径（用于存放项目、素材、字体与缓存）")
    parser.add_argument("--ratio", choices=["9:16", "16:9"], default="9:16", help="默认视频画幅（默认 9:16）")
    parser.add_argument("--voice", default="zh-CN-XiaoxiaoNeural", help="默认 edge-tts 配音音色")
    parser.add_argument("--rate", type=float, default=1.2, help="默认配音语速倍率（默认 1.2）")
    parser.add_argument(
        "--render",
        choices=["hybrid_colab_first", "local_only"],
        default="hybrid_colab_first",
        help="渲染策略：hybrid_colab_first（默认）或 local_only",
    )
    parser.add_argument("--config", default=None, help="可选：自定义 config.json 输出路径")
    parser.add_argument("--skip-font-download", action="store_true", help="跳过自动下载思源黑体")
    args = parser.parse_args()

    workspace_root = Path(args.workspace).expanduser().resolve()
    config_path = resolve_config_path(args.config)

    # 1. 非破坏性建立工作区目录结构
    rules_dir = workspace_root / "_rules"
    fonts_dir = workspace_root / "_shared" / "fonts"
    cache_subdirs = [workspace_root / "_cache" / sub for sub in ("npm", "remotion", "temp")]
    tpl_root = workspace_root / "_templates" / "project_template"

    for d in [rules_dir, fonts_dir, *cache_subdirs, *(tpl_root / s for s in PROJECT_STAGE_DIRS)]:
        d.mkdir(parents=True, exist_ok=True)

    print(f"\n[工作区] 目录已就绪：{workspace_root}")

    # 2. 同步规则文件（不覆盖已有文件）
    sync_pairs = [
        (REPO_ROOT / "rules" / "WORKFLOW_RULES.md", rules_dir / "WORKFLOW_RULES.md"),
        (REPO_ROOT / "rules" / "GLOBAL_RULE_SNIPPET.md", rules_dir / "GLOBAL_RULE_SNIPPET.md"),
        (REPO_ROOT / "templates" / "project_template" / "WORKFLOW_RULES.md", tpl_root / "WORKFLOW_RULES.md"),
    ]
    for src, dst in sync_pairs:
        print("  " + copy_if_missing(src, dst))

    # 3. 写出 config.json
    if EXAMPLE_CONFIG_PATH.is_file():
        cfg = json.loads(EXAMPLE_CONFIG_PATH.read_text(encoding="utf-8-sig"))
    else:
        cfg = {}

    cfg["workspace_root"] = str(workspace_root)
    cfg["default_ratio"] = args.ratio
    voice_cfg = cfg.get("voice") if isinstance(cfg.get("voice"), dict) else {}
    voice_cfg["engine"] = voice_cfg.get("engine", "edge-tts")
    voice_cfg["name"] = args.voice
    voice_cfg["rate"] = args.rate
    cfg["voice"] = voice_cfg
    cfg["render_strategy"] = args.render

    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n[配置] 已生成配置文件：{config_path}")

    # 4. 环境体检
    pillow_ok = check_environment()

    # 5. 字体下载与验证
    if args.skip_font_download:
        print("\n[字体准备] 已指定 --skip-font-download，跳过字体下载。")
    else:
        download_fonts(fonts_dir)

    if pillow_ok:
        generate_font_test(fonts_dir)

    print("\n[初始化完成] 下一步可运行：")
    print('  python scripts/new_project.py --name "我的第一个视频" --mode A')
    return 0


if __name__ == "__main__":
    sys.exit(main())
