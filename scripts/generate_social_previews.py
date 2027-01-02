#!/usr/bin/env python3
"""Generate crisp 1280x640 Precision Editorial GitHub Social Preview PNG banners."""

from __future__ import annotations

import json
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "github-stack" / "repos-manifest.json"
OUT_DIR = ROOT / "github-stack" / "social-previews"

WIDTH, HEIGHT = 1280, 640

FONT_SANS_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
FONT_SANS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]
FONT_MONO_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
]
FONT_MONO = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
]


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def draw_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    label: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    *,
    bg: str,
    border: str,
    fg: str,
) -> int:
    bbox = draw.textbbox((0, 0), label, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 16, 9
    w = tw + pad_x * 2
    h = th + pad_y * 2
    draw.rounded_rectangle((x, y, x + w, y + h), radius=8, fill=bg, outline=border, width=1)
    draw.text((x + pad_x, y + pad_y - 1), label, font=font, fill=fg)
    return x + w + 12


def render_banner(repo: dict[str, object], owner: str) -> Path:
    name = str(repo["name"])
    kind = str(repo["kind"])
    desc = str(repo["description"])
    benchmark = str(repo.get("benchmark", "7 FastAPI Services · 17 Domains"))
    coverage = str(repo.get("coverage", "93–97% branch cov"))

    img = Image.new("RGB", (WIDTH, HEIGHT), "#090d14")
    draw = ImageDraw.Draw(img)

    # Subtle outer frame and clean inset accent bar.
    draw.rounded_rectangle((36, 36, WIDTH - 36, HEIGHT - 36), radius=18, fill="#0f1520", outline="#223047", width=2)
    draw.rounded_rectangle((88, 36, WIDTH - 88, 42), radius=3, fill="#5ce1e6" if kind == "standalone" else "#0f62fe")

    f_eyebrow = load_font(FONT_MONO_BOLD, 20)
    f_title = load_font(FONT_SANS_BOLD, 54 if len(name) < 28 else 44)
    f_desc = load_font(FONT_SANS, 25)
    f_stat = load_font(FONT_MONO_BOLD, 22)
    f_pill = load_font(FONT_MONO, 18)
    f_footer = load_font(FONT_MONO, 21)

    eyebrow = "STANDALONE PRODUCTION REPOSITORY" if kind == "standalone" else "VERCEL HUB · 17-DOMAIN ARCHITECTURE"
    draw.text((88, 92), eyebrow, font=f_eyebrow, fill="#5ce1e6")

    draw.text((88, 146), name, font=f_title, fill="#f3f6fb")

    wrapped = textwrap.wrap(desc, width=72)[:2]
    y_desc = 236
    for line in wrapped:
        draw.text((88, y_desc), line, font=f_desc, fill="#a2b2c9")
        y_desc += 36

    # Metric bar
    draw.rounded_rectangle((88, 344, WIDTH - 88, 424), radius=12, fill="#141d2d", outline="#26354d", width=1)
    draw.text((116, 370), benchmark, font=f_stat, fill="#f3f6fb")
    cov_bbox = draw.textbbox((0, 0), coverage, font=f_stat)
    cov_w = cov_bbox[2] - cov_bbox[0]
    draw.text((WIDTH - 116 - cov_w, 370), coverage, font=f_stat, fill="#3ddc97")

    # Tech pills
    px = 88
    pills = ["Python 3.11+", "FastAPI", "Docker", "mypy --strict"]
    if name == "ue5-gamedev-qa-framework":
        pills = ["Python 3.11+", "UE5 C++", "UEFN Verse", "Docker"]
    elif name == "tanzeel-portfolio-vault":
        pills = ["Vercel", "Python 3.11+", "FastAPI", "7 Workbenches"]
    for label in pills:
        px = draw_pill(draw, px, 456, label, f_pill, bg="#111a28", border="#30415c", fg="#cbd5e1")

    # Footer separator and GitHub slug
    draw.line((88, 530, WIDTH - 88, 530), fill="#223047", width=1)
    draw.text((88, 552), f"github.com/{owner}/{name}", font=f_footer, fill="#8fa2bd")
    draw.text((WIDTH - 230, 552), "MIT · v3.0.0", font=f_footer, fill="#5ce1e6")

    out_path = OUT_DIR / f"{name}.png"
    img.save(out_path, format="PNG", optimize=True)
    return out_path


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    owner = str(manifest["owner"])
    generated: list[Path] = []
    for repo in manifest["repos"]:
        if repo["kind"] == "profile":
            continue
        generated.append(render_banner(repo, owner))

    for p in generated:
        with Image.open(p) as im:
            assert im.size == (WIDTH, HEIGHT), f"{p.name}: expected {(WIDTH, HEIGHT)}, got {im.size}"
        print(f"OK {p.relative_to(ROOT)} ({WIDTH}x{HEIGHT}, {p.stat().st_size // 1024} KiB)")
    print(f"Generated {len(generated)} social preview banners.")


if __name__ == "__main__":
    main()
