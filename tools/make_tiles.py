"""Draw the ribbon icons as tiles: a white Tabler glyph on a rounded tile in the panel's color (D101).

Run with CPython 3 (needs cairosvg and Pillow) from the repo root:
  python tools/make_tiles.py <tabler outline svg folder> [extension folder] [preview.png]
The Tabler folder is `icons/outline` from the @tabler/icons npm package (MIT).
Writes icon.png and icon.dark.png (the same tile reads on Revit's light and dark themes) for
every button listed in BUTTONS that exists under the extension's tab. Replaces the outline icons
of D97 (mockups/build_mock.py still draws the old outline style; it is a mockup only).
"""
import io
import os
import sys

import cairosvg
from PIL import Image, ImageDraw

# Panel colors: dark enough that a white glyph passes WCAG AA on them.
COLORS = {
    "Beta": "#475569",    # slate: not a tool
    "Deploy": "#185FA5",  # blue
    "Setup": "#3B6D11",   # green
    "Review": "#534AB7",  # violet
}

# button folder name -> (Tabler icon, panel color)
BUTTONS = {
    "About": ("info-circle", "Beta"),
    "Deploy Models": ("cloud-upload", "Deploy"),
    "Deploy to Folder": ("folder-up", "Deploy"),
    "Resume Job": ("player-play", "Deploy"),
    "Translation Copy": ("language", "Deploy"),
    "Link Models": ("link", "Deploy"),
    "Relink Active": ("refresh", "Deploy"),
    "Shared Parameters": ("list-details", "Setup"),
    "Parameter Groups": ("arrows-exchange", "Setup"),
    "Project Info": ("info-square", "Setup"),
    "SP File Editor": ("file-text", "Setup"),
    "COBie Data": ("database", "Setup"),
    "View Templates": ("template", "Setup"),
    "Linked Model Worksets": ("stack-2", "Setup"),
    "Family Batch": ("components", "Setup"),
    "Titleblocks": ("layout-board", "Setup"),
    "Upgrade Files": ("arrow-big-up-lines", "Setup"),
    "Upgrade QA": ("git-compare", "Setup"),
    "Standards Audit": ("clipboard-check", "Review"),
    "Build Dashboard": ("chart-bar", "Review"),
    "Links and Coordinates": ("map-pin", "Review"),
    "Warnings": ("alert-triangle", "Review"),
    "Batch Export": ("file-export", "Review"),
    "Model Review": ("checklist", "Review"),  # lab (FirmToolsLab.extension)
}

SIZE = 96       # pyRevit scales down for the ribbon (32 large, 16 stacked)
GLYPH = 0.70    # glyph share of the tile
RADIUS = 0.12   # corner radius share of the tile


def tile(svg_dir, name, color):
    src = io.open(os.path.join(svg_dir, name + ".svg"), encoding="utf-8").read()
    src = src.replace("currentColor", "#FFFFFF")
    g = int(SIZE * GLYPH)
    png = cairosvg.svg2png(bytestring=src.encode("utf-8"), output_width=g, output_height=g)
    glyph = Image.open(io.BytesIO(png)).convert("RGBA")
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, SIZE - 1, SIZE - 1], radius=int(SIZE * RADIUS), fill=color)
    img.alpha_composite(glyph, ((SIZE - g) // 2, (SIZE - g) // 2))
    return img


def main(argv):
    svg_dir = argv[1]
    ext = argv[2] if len(argv) > 2 else "FirmToolsBeta.extension"
    preview = argv[3] if len(argv) > 3 else None
    found = {}
    for root, dirs, _ in os.walk(ext):
        for d in dirs:
            if d.endswith(".pushbutton") and d[:-len(".pushbutton")] in BUTTONS:
                found[d[:-len(".pushbutton")]] = os.path.join(root, d)
    missing = sorted(set(BUTTONS) - set(found))
    tiles = []
    for name in sorted(found):
        icon, panel = BUTTONS[name]
        img = tile(svg_dir, icon, COLORS[panel])
        for fname in ("icon.png", "icon.dark.png"):
            img.save(os.path.join(found[name], fname))
        tiles.append(img)
    print("wrote {0} buttons".format(len(found)))
    if missing:
        print("not found: " + ", ".join(missing))
    if preview and tiles:
        s = 32
        sheet = Image.new("RGBA", ((s + 8) * len(tiles) + 8, (s + 8) * 2 + 8), (0, 0, 0, 0))
        d = ImageDraw.Draw(sheet)
        d.rectangle([0, 0, sheet.width, s + 12], fill=(240, 240, 240, 255))
        d.rectangle([0, s + 12, sheet.width, sheet.height], fill=(59, 68, 83, 255))
        for i, t in enumerate(tiles):
            small = t.resize((s, s), Image.LANCZOS)
            sheet.alpha_composite(small, (8 + i * (s + 8), 6))
            sheet.alpha_composite(small, (8 + i * (s + 8), s + 18))
        sheet.save(preview)


if __name__ == "__main__":
    main(sys.argv)
