[简体中文](README.md) | English

# Auto Video Editor — Cross-Platform AI Video Workflow

> [!CAUTION]
> **Free & Open-Source Notice — Anti-Resale Warning**
> This project is **100% free and open source** under the **PolyForm Noncommercial License 1.0.0**. Any form of commercial sale, resale, paid repackaging, or inclusion in paid courses is strictly prohibited!
> If you paid for this project on any marketplace, social platform, or chat group, please **request a full refund immediately** and report the seller.
> Official free repository: `https://github.com/2815005231-code/auto-video-editor`
>
> *Individual creators are completely welcome to download and use this workflow free of charge for personal, non-commercial video creation.*

A cross-platform (Windows / macOS / Linux) AI video production workflow built around a **Two-Side Collaboration** model: an AI brain handles planning and step-by-step direction, while your local AI coding agent executes scripts, organizes assets, generates voiceovers, runs quality gates, and renders videos automatically.

---

## Architecture & Highlights

- **Two-Side Collaboration**:
  - **Brain (Gemini)**: Loads `skills/auto-video-editor/SKILL.md` to align creative goals, lock scripts and storyboards in `00_docs/`, output a clear checklist, and dispatch one step at a time.
  - **Hands (Local AI Agent)**: Runs cross-platform Python scripts in `scripts/` via Antigravity, Claude Code, Cursor, Codex, etc., reporting every file path in plain language.
- **Three Production Modes (A / B / C)**:
  - **Mode A**: Tutorials & explainers powered by **Remotion**.
  - **Mode B**: AI visual shorts & promos powered by **Python + FFmpeg** (with anti-jitter safeguards).
  - **Mode C**: Hybrid Remotion cards/subtitles + FFmpeg clip assembly.
- **Method-B Asset Intake**: Drop raw web downloads into `01_raw_assets/` without renaming; `intake_assets.py` sorts by modification time and generates a numbered contact sheet for a 10-second visual confirmation.
- **Free Local `edge-tts` (1.2x)**: Generates voiceovers locally with `zh-CN-XiaoxiaoNeural` at `1.2x` speed (or automatically adopts user-supplied WAV audio at pitch-preserved `1.2x`), with BGM sidechain ducking and `-14.0 LUFS` loudness normalization.
- **Noto Sans CJK SC Font Lock**: Automatically downloads `NotoSansSC-Regular.otf` and `NotoSansSC-Bold.otf` and loads them by explicit path to eliminate missing-glyph squares.
- **Hybrid Colab / Local-Only Rendering**: Supports `hybrid_colab_first` (local preview + `colab_bundle.zip` & `run_colab.py`) and `local_only`.
- **4 Local QA Gates**: Verifies fonts, SRT character limits (`<= 14` for `16:9`, `<= 11` for `9:16`) & encoding, contact sheet + safe-zone red-box preview, and `-14.0 LUFS` audio loudness.

---

## One-Sentence Auto-Deployment

### 1. Local AI Agent (Antigravity / Claude Code / Cursor / Codex)

Copy and send this prompt to your local AI Agent:

```text
Please read AGENT_INSTALL.md from https://github.com/2815005231-code/auto-video-editor and follow every step to automatically deploy this AI video editing workflow on my machine, explaining each step in plain language.
```

### 2. Brain Side (Gemini Skill)

Import [`skills/auto-video-editor/SKILL.md`](skills/auto-video-editor/SKILL.md) into Gemini as a personal skill (or point Gemini to this repository to install the skill), then say **"Start Auto Video Editor"** to begin.

---

## License & Attribution

- Licensed under the **PolyForm Noncommercial License 1.0.0** — see [LICENSE](LICENSE) for full terms.
- **Copyright (c) 2026 Clark (2815005231-code)**
- Official Repository: `https://github.com/2815005231-code/auto-video-editor`
