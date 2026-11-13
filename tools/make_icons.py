"""Draw pyRevit button icons (icon.png + icon.dark.png) in the Edo palette.

Run from the repo root (needs Pillow):
  python tools/make_icons.py "FormaDeploy.extension/Forma Deploy.tab/Deploy.panel" preview.png
  python tools/make_icons.py "ModelAudit.extension/Model Audit.tab/Standards.panel" preview.png
  python tools/make_icons.py "ModelSetup.extension/Model Setup.tab/Parameters.panel" preview.png
"""
import os
import sys

from PIL import Image, ImageDraw

PANEL = sys.argv[1]
S = 4            # supersample
N = 96           # output size
W = N * S
BENI = (196, 80, 26, 255)
INK_LIGHT = (44, 38, 32, 255)     # Charcoal, for the light ribbon
INK_DARK = (245, 240, 232, 255)   # Washi, for the dark ribbon
LW = 7 * S       # stroke width


def p(*xy):
    return [v * S for v in xy]


def line(d, pts, c, w=LW):
    d.line(p(*pts), fill=c, width=w, joint="curve")
    r = w // 2
    for i in range(0, len(pts), 2):
        x, y = pts[i] * S, pts[i + 1] * S
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)


def arc(d, box, a0, a1, c, w=LW):
    d.arc(p(*box), a0, a1, fill=c, width=w)


def deploy(d, ink):
    # cloud outline + Beni up arrow
    arc(d, (14, 38, 46, 70), 90, 270, ink)
    arc(d, (26, 18, 66, 58), 180, 340, ink)
    arc(d, (52, 32, 84, 70), 280, 90, ink)
    line(d, (30, 70, 40, 70), ink)
    line(d, (56, 70, 68, 70), ink)
    line(d, (48, 84, 48, 46), BENI)
    line(d, (36, 58, 48, 46, 60, 58), BENI)


def resume(d, ink):
    # circular arrow + Beni play triangle
    arc(d, (12, 12, 84, 84), 200, 500 - 40, ink)
    line(d, (14, 30, 18, 44, 31, 38), ink)
    d.polygon(p(40, 32, 40, 64, 64, 48), fill=BENI)


def chain(d, cx, cy, ang, c):
    # one rounded link drawn as two arcs + two lines, along a 45-degree axis
    import math
    L, R = 16, 11
    dx, dy = math.cos(ang), math.sin(ang)
    nx, ny = -dy, dx
    a = (cx - dx * L, cy - dy * L)
    b = (cx + dx * L, cy + dy * L)
    deg = math.degrees(ang)
    arc(d, (a[0] - R, a[1] - R, a[0] + R, a[1] + R), deg + 90, deg + 270, c)
    arc(d, (b[0] - R, b[1] - R, b[0] + R, b[1] + R), deg - 90, deg + 90, c)
    line(d, (a[0] + nx * R, a[1] + ny * R, b[0] + nx * R, b[1] + ny * R), c)
    line(d, (a[0] - nx * R, a[1] - ny * R, b[0] - nx * R, b[1] - ny * R), c)


def relink(d, ink):
    import math
    chain(d, 34, 62, math.radians(-45), ink)
    chain(d, 62, 34, math.radians(-45), BENI)


def health(d, ink):
    # frame + Beni pulse line
    d.rectangle(p(12, 18, 84, 78), outline=ink, width=LW)
    line(d, (12, 52, 32, 52, 40, 34, 52, 66, 60, 48, 84, 48), BENI)


def link_models(d, ink):
    # three nodes, all connected; one Beni
    pts = [(48, 18), (18, 74), (78, 74)]
    for i in range(3):
        for j in range(i + 1, 3):
            line(d, pts[i] + pts[j], ink)
    for k, (x, y) in enumerate(pts):
        c = BENI if k == 0 else ink
        r = 12
        d.ellipse(p(x - r, y - r, x + r, y + r), fill=c)


def create(d, ink):
    # stacked model layers + Beni plus
    for i, y in enumerate((30, 48, 66)):
        d.polygon(p(10, y, 42, y - 14, 74, y, 42, y + 14), outline=ink, width=LW)
    line(d, (76, 14, 76, 42), BENI)
    line(d, (62, 28, 90, 28), BENI)


def audit(d, ink):
    # clipboard with checklist rows + Beni tick
    d.rounded_rectangle(p(18, 14, 78, 86), radius=6 * S, outline=ink, width=LW)
    line(d, (38, 14, 58, 14), ink, LW + 2 * S)
    for y in (36, 52, 68):
        line(d, (44, y, 66, y), ink)
    line(d, (26, 52, 31, 58, 38, 46), BENI)


def build_dashboard(d, ink):
    # bar chart, one Beni bar
    line(d, (14, 84, 84, 84), ink)
    for x, top, c in ((24, 56, ink), (42, 30, BENI), (60, 46, ink), (76, 64, ink)):
        line(d, (x, 76, x, top), c, LW + 3 * S)


def upgrade_files(d, ink):
    # file with a folded corner + Beni up arrow
    d.polygon(p(16, 10, 56, 10, 72, 26, 72, 86, 16, 86), outline=ink, width=LW)
    line(d, (56, 10, 56, 26, 72, 26), ink)
    line(d, (44, 76, 44, 40), BENI)
    line(d, (31, 53, 44, 40, 57, 53), BENI)


def shared_parameters(d, ink):
    # luggage tag (a parameter label) + Beni plus
    d.polygon(p(10, 30, 26, 14, 66, 14, 66, 62, 26, 62), outline=ink, width=LW)
    r = 5
    d.ellipse(p(26 - r, 38 - r, 26 + r, 38 + r), fill=ink)
    line(d, (40, 30, 56, 30), ink)
    line(d, (40, 46, 52, 46), ink)
    line(d, (72, 58, 72, 86), BENI)
    line(d, (58, 72, 86, 72), BENI)


ICONS = {
    "Shared Parameters": shared_parameters,
    "Deploy Models": deploy,
    "Resume Job": resume,
    "Relink Active": relink,
    "Link Health": health,
    "Link Models": link_models,
    "Create Models": create,
    "Upgrade Files": upgrade_files,
    "Standards Audit": audit,
    "Build Dashboard": build_dashboard,
}
# Only the buttons that exist in the panel given on the command line.
ICONS = dict((k, v) for k, v in ICONS.items()
             if os.path.isdir(os.path.join(PANEL, k + ".pushbutton")))

sheet = Image.new("RGBA", (N * len(ICONS) + 16 * (len(ICONS) + 1), N * 2 + 48), (0, 0, 0, 0))
sd = ImageDraw.Draw(sheet)
sd.rectangle([0, 0, sheet.width, N + 24], fill=(245, 240, 232, 255))
sd.rectangle([0, N + 24, sheet.width, sheet.height], fill=(44, 38, 32, 255))
for k, (name, fn) in enumerate(ICONS.items()):
    for ink, fname, row in ((INK_LIGHT, "icon.png", 0), (INK_DARK, "icon.dark.png", 1)):
        img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        fn(ImageDraw.Draw(img), ink)
        img = img.resize((N, N), Image.LANCZOS)
        img.save(os.path.join(PANEL, name + ".pushbutton", fname))
        sheet.alpha_composite(img, (16 + k * (N + 16), 12 + row * (N + 24)))
sheet.save(sys.argv[2])
print("ok")
