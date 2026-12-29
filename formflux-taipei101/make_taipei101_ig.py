"""Composite the Taipei 101 render with a VS Code-style code panel (IG cut).

The bottom ~30% of the frame is a VS Code window: activity bar, editor
tabs, breadcrumbs, Dark+ syntax colours, minimap and the blue status bar.
Code scrolls through the function behind each stage of the animation;
the current-line highlight and the status-bar Ln follow along.
Runs as-is on Windows (paths are relative to this file).
"""
import os
import pathlib
import re
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).parent
SRC = pathlib.Path(os.environ.get(
    "TAIPEI101_SRC", ROOT / "out" / "formflux_taipei101.mp4"))
OUT = pathlib.Path(os.environ.get(
    "TAIPEI101_OUT", ROOT / "out" / "formflux_taipei101_ig.mp4"))
W, H, FPS, DUR = 1080, 1920, 30, 15.0
PANEL_Y = 1344                    # panel top: bottom ~30% of the frame
STATUS_Y = H - 38                 # blue status bar
ACT_W = 58                        # activity bar width
TAB_H = 56
CRUMB_H = 38
CODE_TOP = PANEL_Y + TAB_H + CRUMB_H
LINE_H = 37
VISIBLE = (STATUS_Y - CODE_TOP) // LINE_H     # 12 lines
MINIMAP_X = 1002

CUES = [
    (0.0, "episodes/taipei101.py", "build_tower"),
    (2.2, "episodes/taipei101.py", "light_segments"),
    (4.6, "episodes/taipei101.py", "window_lights"),
    (5.6, "engine/sampling.py", "lay_text"),
    (6.8, "episodes/taipei101.py", "launch_fireworks"),
    (9.6, "episodes/taipei101.py", "firework_pose"),
    (12.1, "episodes/taipei101.py", "celebrate"),
    (13.6, "engine/renderer.py", "render_frame"),
]

MONO = ROOT / "fonts" / "DejaVuSansMono.ttf"
if not MONO.exists():
    MONO = ROOT / "fonts" / "DejaVuSansMono-Bold.ttf"


def sans_font(size):
    """UI font: Segoe UI on Windows, DejaVu Sans on Linux, else mono."""
    for path in ("C:/Windows/Fonts/segoeui.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if pathlib.Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.truetype(str(MONO), size)


F_TAB = sans_font(26)
F_CRUMB = sans_font(24)
F_STATUS = sans_font(24)
F_CODE = ImageFont.truetype(str(MONO), 27)
CHAR_W = ImageFont.truetype(str(MONO), 27).getlength("M")

# VS Code Dark+ palette.
EDITOR_BG = (30, 30, 30, 255)        # #1e1e1e
TAB_BAR_BG = (37, 37, 38, 255)       # #252526
TAB_INACTIVE = (45, 45, 45, 255)     # #2d2d2d
ACTIVITY_BG = (51, 51, 51, 255)      # #333333
STATUS_BG = (0, 122, 204, 255)       # #007acc
ACCENT = (0, 122, 204)
TEXT = (212, 212, 212)               # #d4d4d4
TAB_TEXT = (255, 255, 255)
TAB_DIM = (150, 150, 150)
CRUMB = (169, 169, 169)
LINE_NO = (133, 133, 133)            # #858585
LINE_NO_CUR = (198, 198, 198)
HIGHLIGHT = (40, 40, 40)             # current line
ICON = (150, 150, 150)
ICON_ACTIVE = (255, 255, 255)

KW_PURPLE = (197, 134, 192)          # #c586c0 def/for/if/return...
KW_BLUE = (86, 156, 214)             # #569cd6 True/False/None/self
FUNC = (220, 220, 170)               # #dcdcaa function calls
STRING = (206, 145, 120)             # #ce9178
NUMBER = (181, 206, 168)             # #b5cea8
COMMENT = (106, 153, 85)             # #6a9955

PURPLE_WORDS = {"def", "class", "return", "for", "while", "if", "elif",
                "else", "import", "from", "as", "with", "lambda", "in",
                "is", "not", "and", "or", "yield", "raise", "try",
                "except", "finally", "pass", "break", "continue", "global"}
BLUE_WORDS = {"True", "False", "None", "self", "cls"}


def function_lines(relpath, name):
    lines = (ROOT / relpath).read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(lines)
                 if re.match(rf"\s*def {name}\(", l))
    indent = len(lines[start]) - len(lines[start].lstrip())
    out = []
    for i in range(start, len(lines)):
        line = lines[i]
        if i > start and line.strip() and \
                len(line) - len(line.lstrip()) <= indent and \
                not line.lstrip().startswith((")", "]", "}")):
            break
        out.append((i + 1, line[indent:].rstrip()))
    return out


SNIPPETS = [(start, path, name, function_lines(path, name))
            for start, path, name in CUES]

TOKEN_RE = re.compile(r"""
    (?P<comment>\#.*$)
  | (?P<string>""" + '"""' + r".*?(?:" + '"""' + r"|$)|'''.*?(?:'''|$)"
    r"""|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')
  | (?P<number>\b\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?\b)
  | (?P<name>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<other>\s+|.)
""", re.VERBOSE)


def draw_code(draw, x, y, text, in_string):
    """One line with Dark+ colours. Returns triple-quote state for next."""
    pos = x
    limit = MINIMAP_X - 8
    if in_string:
        end = text.find(in_string)
        chunk = text if end < 0 else text[:end + 3]
        draw.text((pos, y), chunk, font=F_CODE, fill=STRING)
        pos += CHAR_W * len(chunk)
        if end < 0:
            return in_string
        text = text[end + 3:]
        in_string = None
    for match in TOKEN_RE.finditer(text):
        token = match.group()
        kind = match.lastgroup
        if kind == "name":
            nxt = text[match.end():match.end() + 1]
            if token in PURPLE_WORDS:
                colour = KW_PURPLE
            elif token in BLUE_WORDS:
                colour = KW_BLUE
            elif nxt == "(":
                colour = FUNC
            else:
                colour = TEXT
        elif kind == "string":
            colour = STRING
            for quote in ('"""', "'''"):
                if token.startswith(quote) and \
                        not (len(token) >= 6 and token.endswith(quote)):
                    in_string = quote
        elif kind == "number":
            colour = NUMBER
        elif kind == "comment":
            colour = COMMENT
        else:
            colour = TEXT
        if pos > limit:
            break
        draw.text((pos, y), token, font=F_CODE, fill=colour)
        pos += CHAR_W * len(token)
    return in_string


def py_icon(d, cx, cy):
    """Little blue/yellow Python logo."""
    d.rounded_rectangle([cx - 13, cy - 13, cx + 3, cy + 5], 5,
                        fill=(55, 118, 171))
    d.rounded_rectangle([cx - 3, cy - 5, cx + 13, cy + 13], 5,
                        fill=(255, 212, 59))


def draw_tab(d, x, label, active):
    width = 330 if active else 235
    bg = EDITOR_BG if active else TAB_INACTIVE
    d.rectangle([x, PANEL_Y, x + width, PANEL_Y + TAB_H], fill=bg)
    if active:
        d.rectangle([x, PANEL_Y, x + width, PANEL_Y + 3], fill=ACCENT)
    py_icon(d, x + 34, PANEL_Y + TAB_H // 2)
    d.text((x + 60, PANEL_Y + 13), label, font=F_TAB,
           fill=TAB_TEXT if active else TAB_DIM)
    cx = x + width - 28
    cy = PANEL_Y + TAB_H // 2
    col = TAB_TEXT if active else TAB_DIM
    d.line([cx - 7, cy - 7, cx + 7, cy + 7], fill=col, width=2)
    d.line([cx - 7, cy + 7, cx + 7, cy - 7], fill=col, width=2)
    return x + width


def draw_activity_bar(d):
    d.rectangle([0, PANEL_Y, ACT_W, STATUS_Y], fill=ACTIVITY_BG)
    cx = ACT_W // 2
    # Files (active): two overlapping pages + blue left bar.
    y = PANEL_Y + 34
    d.rectangle([0, y - 26, 4, y + 26], fill=ACCENT)
    d.rectangle([cx - 6, y - 16, cx + 14, y + 16], outline=ICON_ACTIVE,
                width=3)
    d.rectangle([cx - 14, y - 16, cx + 6, y + 16], fill=ACTIVITY_BG,
                outline=ICON_ACTIVE, width=3)
    # Search: magnifier.
    y += 86
    d.ellipse([cx - 14, y - 16, cx + 8, y + 6], outline=ICON, width=3)
    d.line([cx + 6, y + 4, cx + 16, y + 16], fill=ICON, width=4)
    # Source control: branch nodes.
    y += 86
    d.ellipse([cx - 14, y - 18, cx - 4, y - 8], outline=ICON, width=3)
    d.ellipse([cx - 14, y + 8, cx - 4, y + 18], outline=ICON, width=3)
    d.ellipse([cx + 6, y - 18, cx + 16, y - 8], outline=ICON, width=3)
    d.line([cx - 9, y - 8, cx - 9, y + 8], fill=ICON, width=3)
    d.line([cx - 9, y + 2, cx + 11, y - 8], fill=ICON, width=3)
    # Run: play triangle.
    y += 86
    d.polygon([(cx - 11, y - 16), (cx - 11, y + 16), (cx + 15, y)],
              outline=ICON, width=3)
    # Extensions: four squares.
    y += 86
    for dx, dy in ((-16, -16), (2, -16), (-16, 2), (2, 2)):
        d.rectangle([cx + dx, y + dy, cx + dx + 14, y + dy + 14],
                    outline=ICON, width=3)


def draw_minimap(d, lines, first):
    """Deterministic coloured bars standing in for the minimap."""
    colours = [KW_BLUE, FUNC, STRING, NUMBER, COMMENT, (140, 140, 140)]
    top = CODE_TOP + 6
    row_h = 9
    for i, (_, text) in enumerate(lines):
        y = top + i * row_h
        if y > STATUS_Y - 12:
            break
        stripped = text.lstrip()
        if not stripped:
            continue
        indent = len(text) - len(stripped)
        x = MINIMAP_X + 6 + min(indent, 16)
        width = min(len(stripped) * 1.6, W - x - 6)
        colour = colours[sum(map(ord, stripped)) % len(colours)]
        d.rectangle([x, y, x + width, y + 4], fill=colour)
    # Viewport box around the visible rows.
    vy = top + first * row_h
    d.rectangle([MINIMAP_X + 2, vy - 3,
                 W - 3, vy + VISIBLE * row_h],
                outline=(90, 90, 90), width=2)


def panel_frame(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cue = SNIPPETS[0]
    for item in SNIPPETS:
        if t >= item[0]:
            cue = item
    start, path, name, lines = cue
    ends = [c[0] for c in SNIPPETS[1:]] + [DUR]
    end = ends[SNIPPETS.index(cue)]
    progress = min(max((t - start) / (end - start), 0.0), 1.0)

    # Editor background + tab bar.
    d.rectangle([0, PANEL_Y, W, STATUS_Y], fill=EDITOR_BG)
    d.rectangle([ACT_W, PANEL_Y, W, PANEL_Y + TAB_H], fill=TAB_BAR_BG)
    filename = path.rsplit("/", 1)[-1]
    other = "render.py" if filename == "taipei101.py" else "taipei101.py"
    x = draw_tab(d, ACT_W, filename, True)
    draw_tab(d, x + 2, other, False)
    # Window controls (Windows): minimise / maximise / close.
    cy = PANEL_Y + TAB_H // 2
    for i, kind in enumerate(("min", "max", "close")):
        cx = W - 150 + i * 56
        if kind == "min":
            d.line([cx - 9, cy, cx + 9, cy], fill=TAB_DIM, width=2)
        elif kind == "max":
            d.rectangle([cx - 8, cy - 8, cx + 8, cy + 8],
                        outline=TAB_DIM, width=2)
        else:
            d.line([cx - 8, cy - 8, cx + 8, cy + 8], fill=TAB_DIM, width=2)
            d.line([cx - 8, cy + 8, cx + 8, cy - 8], fill=TAB_DIM, width=2)

    # Breadcrumbs: folder > file > function.
    folder = path.rsplit("/", 1)[0]
    d.text((ACT_W + 18, PANEL_Y + TAB_H + 5),
           f"{folder}  >  {filename}  >  {name}",
           font=F_CRUMB, fill=CRUMB)

    # Scrolling code with current-line highlight, drawn on its own
    # layer so partial rows clip at the breadcrumbs / status bar.
    code_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(code_img)
    current_f = progress * max(len(lines) - 1, 0)
    current = int(round(current_f))
    max_scroll = max(len(lines) - VISIBLE, 0)
    scroll = min(max(current_f - (VISIBLE - 4), 0.0), max_scroll)
    first = int(scroll)
    frac = scroll - first
    # Triple-quote state must be tracked from the snippet start.
    in_string = None
    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    for idx in range(first):
        in_string = draw_code(probe, -4000, 0, lines[idx][1], in_string)
    for row in range(VISIBLE + 1):
        idx = first + row
        if idx >= len(lines):
            break
        y = CODE_TOP + (row - frac) * LINE_H
        if y < CODE_TOP - LINE_H or y > STATUS_Y - 10:
            continue
        number, text = lines[idx]
        if idx == current:
            cd.rectangle([ACT_W, y - 2, MINIMAP_X, y + LINE_H - 4],
                         fill=HIGHLIGHT)
            cd.rectangle([ACT_W, y - 2, MINIMAP_X, y - 1],
                         fill=(70, 70, 70))
            cd.rectangle([ACT_W, y + LINE_H - 5, MINIMAP_X,
                          y + LINE_H - 4], fill=(70, 70, 70))
        num = str(number)
        cd.text((ACT_W + 72 - cd.textlength(num, font=F_CODE), y + 2),
                num, font=F_CODE,
                fill=LINE_NO_CUR if idx == current else LINE_NO)
        in_string = draw_code(cd, ACT_W + 96, y + 2, text, in_string)
    img.paste(code_img.crop((0, CODE_TOP, W, STATUS_Y)),
              (0, CODE_TOP), code_img.crop((0, CODE_TOP, W, STATUS_Y)))
    d = ImageDraw.Draw(img)

    draw_activity_bar(d)
    draw_minimap(d, lines, first)

    # Blue status bar.
    d.rectangle([0, STATUS_Y, W, H], fill=STATUS_BG)
    sy = STATUS_Y + 6
    # Branch icon.
    bx = 26
    d.ellipse([bx, sy + 3, bx + 8, sy + 11], outline=(255, 255, 255),
              width=2)
    d.ellipse([bx, sy + 15, bx + 8, sy + 23], outline=(255, 255, 255),
              width=2)
    d.ellipse([bx + 12, sy + 3, bx + 20, sy + 11],
              outline=(255, 255, 255), width=2)
    d.line([bx + 4, sy + 11, bx + 4, sy + 15], fill=(255, 255, 255),
           width=2)
    d.line([bx + 4, sy + 13, bx + 16, sy + 11], fill=(255, 255, 255),
           width=2)
    d.text((58, sy), "main*", font=F_STATUS, fill=(255, 255, 255))
    d.text((170, sy), "⊘ 0   △ 0", font=F_STATUS, fill=(255, 255, 255))
    right = (f"Ln {lines[current][0]}, Col 1    Spaces: 4    "
             f"UTF-8    Python 3.12")
    d.text((W - 22 - d.textlength(right, font=F_STATUS), sy), right,
           font=F_STATUS, fill=(255, 255, 255))
    return img


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-i", str(SRC),
           "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-",
           "-filter_complex",
           # Tower scaled large and shifted up so the whole building
           # sits above the panel, base just touching its top edge.
           "[0:v]scale=920:1636[fg];"
           "color=black:s=1080x1920:r=30:d=15[bg0];"
           "[bg0][fg]overlay=80:-100[bg];"
           "[bg][1:v]overlay=0:0,format=yuv420p[v]",
           "-map", "[v]", "-c:v", "libx264", "-crf", "18",
           "-preset", "medium", "-movflags", "+faststart", str(OUT)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for frame in range(int(DUR * FPS)):
        proc.stdin.write(panel_frame(frame / FPS).tobytes())
    proc.stdin.close()
    proc.wait()
    print(OUT, proc.returncode)


if __name__ == "__main__":
    main()
