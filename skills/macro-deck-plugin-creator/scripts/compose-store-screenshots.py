#!/usr/bin/env python3
"""Compose 1920x1080 Macro Deck Store screenshots from real UI captures.

Usage: compose-store-screenshots.py <spec.json> <output-dir>

The spec is a list of slides:
  {"name": "01-deck", "title": "...", "subtitle": "...",
   "panels": [{"image": "raw/deck.png", "crop": [x0, y0, x1, y1], "width": 1200}],
   "layout": "row" | "column"}

Each panel is cropped from a real capture and rendered at the given CSS width (never more than
1.5x its crop, so the UI stays sharp). Rendering uses headless Chrome, Chromium or Edge.
"""
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

WIDTH, HEIGHT = 1920, 1080
MAX_UPSCALE = 1.5

PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
html, body {{ margin: 0; width: {w}px; height: {h}px; overflow: hidden; }}
body {{
  background:
    radial-gradient(ellipse 70% 55% at 50% 78%, rgba(62, 66, 78, 0.55), transparent 70%),
    linear-gradient(180deg, #343740 0%, #292b33 50%, #1e2026 100%);
  font-family: system-ui, "Segoe UI Variable Display", "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  color: #fff; display: flex; flex-direction: column; align-items: center;
}}
h1 {{ margin: 72px 0 0; font-size: 68px; font-weight: 600; letter-spacing: -1px; }}
p {{ margin: 14px 0 0; font-size: 29px; color: #9a9ea8; letter-spacing: -0.2px; max-width: 1500px;
     text-align: center; }}
.stage {{ flex: 1; display: flex; align-items: center; justify-content: center; gap: {gap}px;
          flex-direction: {direction}; padding-bottom: 40px; }}
.panel {{ display: flex; flex-direction: column; align-items: center; gap: 18px; }}
.panel img {{ display: block; border-radius: {radius}px; box-shadow: 0 30px 80px rgba(0, 0, 0, 0.55),
              0 0 0 1px rgba(255, 255, 255, 0.06); }}
.caption {{ font-size: 24px; color: #c9ccd3; }}
</style></head><body>
<h1>{title}</h1><p>{subtitle}</p>
<div class="stage">{panels}</div>
</body></html>"""


def find_browser():
    for candidate in (
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "google-chrome", "chromium", "chromium-browser", "msedge",
    ):
        if os.path.isabs(candidate) and os.path.exists(candidate):
            return candidate
        if not os.path.isabs(candidate) and shutil.which(candidate):
            return shutil.which(candidate)
    sys.exit("No Chrome, Chromium or Edge found.")


def render(slide, base, work, out_dir, browser):
    panels = []
    for index, panel in enumerate(slide["panels"]):
        image = Image.open(os.path.join(base, panel["image"])).convert("RGB")
        if "crop" in panel:
            image = image.crop(tuple(panel["crop"]))
        width = min(panel.get("width", image.width), int(image.width * MAX_UPSCALE))
        crop_path = os.path.join(work, f"{slide['name']}-{index}.png")
        image.save(crop_path)
        caption = f'<div class="caption">{html.escape(panel["caption"])}</div>' if panel.get("caption") else ""
        panels.append(f'<div class="panel"><img src="file://{crop_path}" style="width:{width}px">{caption}</div>')

    page = PAGE.format(
        w=WIDTH, h=HEIGHT,
        title=html.escape(slide["title"]), subtitle=html.escape(slide.get("subtitle", "")),
        panels="".join(panels), gap=slide.get("gap", 56),
        direction="column" if slide.get("layout") == "column" else "row",
        radius=slide.get("radius", 24))
    page_path = os.path.join(work, f"{slide['name']}.html")
    with open(page_path, "w", encoding="utf-8") as handle:
        handle.write(page)

    out_path = os.path.join(out_dir, f"{slide['name']}.png")
    subprocess.run([
        browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
        "--force-device-scale-factor=1", f"--window-size={WIDTH},{HEIGHT}",
        f"--screenshot={out_path}", f"file://{page_path}",
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    with Image.open(out_path) as result:
        if result.size != (WIDTH, HEIGHT):
            sys.exit(f"{out_path} is {result.size}, expected {WIDTH}x{HEIGHT}.")
    print(out_path)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    spec_path, out_dir = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    os.makedirs(out_dir, exist_ok=True)
    with open(spec_path, encoding="utf-8") as handle:
        slides = json.load(handle)
    browser = find_browser()
    with tempfile.TemporaryDirectory() as work:
        for slide in slides:
            render(slide, os.path.dirname(spec_path), work, out_dir, browser)


if __name__ == "__main__":
    main()
