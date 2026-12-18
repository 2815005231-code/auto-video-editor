# -*- coding: utf-8 -*-
"""打包项目文件与思源黑体为 colab_bundle.zip，并在 03_build 生成一键 run_colab.py。"""

from __future__ import annotations

import argparse
import sys
import zipfile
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

INCLUDE_DIRS = ("00_docs", "01_raw_assets", "02_audio", "03_build")
EXCLUDE_DIR_NAMES = {"node_modules", "__pycache__", ".git", ".venv"}

RUN_COLAB_TEMPLATE = '''# -*- coding: utf-8 -*-
"""Google Colab 一键渲染启动脚本（自动解压、配置思源黑体并导出 /content/output/final.mp4）。"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

BUNDLE_CANDIDATES = [
    Path("/content/colab_bundle.zip"),
    Path("colab_bundle.zip"),
]
WORK_DIR = Path("/content/work")
OUTPUT_DIR = Path("/content/output")
FINAL_MP4 = OUTPUT_DIR / "final.mp4"


def find_bundle() -> Path:
    for p in BUNDLE_CANDIDATES:
        if p.is_file():
            return p
    raise FileNotFoundError("未找到 colab_bundle.zip，请先将其上传到 Colab 的 /content/ 目录。")


def setup_fonts(work_dir: Path) -> tuple[Path, Path]:
    fonts_src = work_dir / "fonts"
    reg = fonts_src / "__FONT_REGULAR_NAME__"
    bold = fonts_src / "__FONT_BOLD_NAME__"
    if not reg.is_file() or not bold.is_file():
        raise FileNotFoundError(f"压缩包中缺少思源黑体文件：{fonts_src}")

    # 注册到 Linux 系统字体目录，同时通过环境变量显式传递路径
    sys_font_dir = Path("/usr/share/fonts/truetype/noto-sc")
    sys_font_dir.mkdir(parents=True, exist_ok=True)
    for font_file in fonts_src.glob("*.*"):
        shutil.copy2(font_file, sys_font_dir / font_file.name)
    subprocess.run(["fc-cache", "-f"], check=False)

    os.environ["FONT_REGULAR"] = str(reg)
    os.environ["FONT_BOLD"] = str(bold)
    print(f"思源黑体已就位：{bold}")
    return reg, bold


def find_render_entry(work_dir: Path) -> Path | None:
    for rel in ("03_build/render_final.py", "03_build/render.py"):
        candidate = work_dir / rel
        if candidate.is_file():
            return candidate
    return None


def main() -> int:
    bundle = find_bundle()
    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"正在解压：{bundle} -> {WORK_DIR}")
    with zipfile.ZipFile(bundle, "r") as zf:
        zf.extractall(WORK_DIR)

    setup_fonts(WORK_DIR)

    entry = find_render_entry(WORK_DIR)
    if entry is None:
        print("未找到渲染入口脚本（03_build/render_final.py 或 03_build/render.py）。")
        print("请先在项目中生成渲染脚本后重新打包。")
        return 1

    env = os.environ.copy()
    env["PROJECT_DIR"] = str(WORK_DIR)
    env["OUTPUT_PATH"] = str(FINAL_MP4)

    print(f"开始执行渲染入口：{entry}")
    res = subprocess.run([sys.executable, str(entry)], cwd=str(WORK_DIR), env=env)
    if res.returncode != 0:
        print(f"渲染脚本退出异常，返回码：{res.returncode}")
        return res.returncode

    if not FINAL_MP4.is_file():
        candidates = sorted((WORK_DIR / "05_final").glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
        if candidates:
            shutil.copy2(candidates[0], FINAL_MP4)

    if FINAL_MP4.is_file():
        size_mb = FINAL_MP4.stat().st_size / (1024 * 1024)
        print(f"渲染完成！成片已导出：{FINAL_MP4}（{size_mb:.2f} MB）")
        return 0

    print("警告：渲染脚本已结束，但未在 /content/output/final.mp4 找到成片，请检查渲染脚本输出路径。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
'''


def should_skip(rel_parts: tuple[str, ...], file_path: Path) -> bool:
    if any(part in EXCLUDE_DIR_NAMES for part in rel_parts):
        return True
    if file_path.suffix.lower() == ".zip":
        return True
    return False


def main() -> int:
    configure_utf8_console()

    parser = argparse.ArgumentParser(
        description="打包项目核心目录和思源黑体到 03_build/colab_bundle.zip，并生成 run_colab.py"
    )
    parser.add_argument("--project", required=True, help="项目根目录路径")
    parser.add_argument("--config", default=None, help="可选：自定义 config.json 路径")
    args = parser.parse_args()

    cfg, config_path = load_config(args.config)
    workspace_root = get_workspace_root(cfg, config_path)
    fonts_dir, font_regular, font_bold = get_fonts_paths(cfg, workspace_root)

    project_dir = Path(args.project).expanduser().resolve()
    if not project_dir.is_dir():
        print(f"错误：找不到项目目录：{project_dir}", file=sys.stderr)
        return 1

    font_files: list[Path] = []
    for f in (font_regular, font_bold):
        if f.is_file():
            font_files.append(f)
    if not font_files and fonts_dir.is_dir():
        font_files = sorted(fonts_dir.glob("*.otf")) + sorted(fonts_dir.glob("*.ttf"))

    if len(font_files) < 2:
        print(
            f"错误：未在 {fonts_dir} 找到完整的思源黑体文件（需包含 {font_regular.name} 与 {font_bold.name}）。",
            file=sys.stderr,
        )
        return 1

    build_dir = project_dir / "03_build"
    build_dir.mkdir(parents=True, exist_ok=True)
    bundle_path = build_dir / "colab_bundle.zip"
    runner_path = build_dir / "run_colab.py"

    runner_code = (
        RUN_COLAB_TEMPLATE
        .replace("__FONT_REGULAR_NAME__", font_regular.name)
        .replace("__FONT_BOLD_NAME__", font_bold.name)
    )
    runner_path.write_text(runner_code, encoding="utf-8")

    file_count = 0
    with zipfile.ZipFile(bundle_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for sub in INCLUDE_DIRS:
            sub_dir = project_dir / sub
            if not sub_dir.is_dir():
                continue
            for p in sub_dir.rglob("*"):
                if not p.is_file():
                    continue
                if p.resolve() == bundle_path.resolve():
                    continue
                rel = p.relative_to(project_dir)
                if should_skip(rel.parts, p):
                    continue
                zf.write(p, arcname=rel.as_posix())
                file_count += 1

        seen_names = set()
        for font_file in font_files:
            if font_file.name in seen_names:
                continue
            seen_names.add(font_file.name)
            zf.write(font_file, arcname=f"fonts/{font_file.name}")
            file_count += 1

    size_mb = bundle_path.stat().st_size / (1024 * 1024)
    print(f"打包完成（共 {file_count} 个文件，{size_mb:.2f} MB）：{bundle_path}")
    print(f"一键启动脚本已生成：{runner_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
