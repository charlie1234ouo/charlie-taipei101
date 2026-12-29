"""Composite the Taipei 101 render with a scrolling code panel (IG cut)."""
import pathlib
import re
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).parent
SRC = ROOT / "out101" / "formflux_taipei101.mp4"
OUT = pathlib.Path.home() / "workspace/your_files/formflux-taipei101" \
    / "formflux_taipei101_ig.mp4"
W, H, FPS, DUR = 1080, 1920, 30, 15.0
PANEL = (42, 1386, 1038, 1886)          # x0, y0, x1, y1

CUES = [
    (0.0, "episodes/taipei101.py", "build_tower", "building tower"),
    (2.2, "episodes/taipei101.py", "light_segments", "lighting segments"),
    (4.6, "episodes/taipei101.py", "window_lights", "windows glowing"),
    (5.6, "engine/sampling.py", "lay_text", "typesetting surface"),
    (6.8, "episodes/taipei101.py", "launch_fireworks",
     "launching fireworks"),
    (9.6, "episodes/taipei101.py", "firework_pose", "fireworks bursting"),
    (12.1, "episodes/taipei101.py", "celebrate",
     "新年快樂 · happy new year 2027"),
    (13.6, "engine/renderer.py", "render_frame", "rendering"),
]

MONO = ROOT / "fonts" / "DejaVuSansMono-Bold.ttf"
CJK = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
F_TITLE = ImageFont.truetype(str(MONO), 30)
F_CODE = ImageFont.truetype(str(MONO), 27)
F_STATUS = ImageFont.truetype(str(MONO), 30)
F_CJK = ImageFont.truetype(CJK, 32)

KEYWORDS = {"def", "return", "for", "in", "if", "else", "import", "from",
            "class", "None", "True", "False", "np"}


def function_lines(relpath, name):
    lines = (ROOT / relpath).read_text().splitlines()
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


SNIPPETS = [(start, path, name, status, function_lines(path, name))
            for start, path, name, status in CUES]


def draw_code(draw, x, y, text):
    """One line of code with simple syntax colours."""
    pos = x
    for token in re.split(r"(\s+)", text):
        if not token:
            continue
        if token.strip() in KEYWORDS:
            colour = (255, 110, 120)
        elif token[:1] in "\"'":
            colour = (168, 216, 255)
        elif re.fullmatch(r"[\d._]+", token.strip()):
            colour = (130, 200, 255)
        elif token.rstrip("(").isidentifier() and "(" in token:
            colour = (200, 170, 255)
        else:
            colour = (222, 228, 238)
        draw.text((pos, y), token, font=F_CODE, fill=colour)
        pos += draw.textlength(token, font=F_CODE)


def panel_frame(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = PANEL
    d.rounded_rectangle(PANEL, 26, fill=(13, 17, 27, 255),
                        outline=(52, 64, 86, 255), width=2)
    cue = SNIPPETS[0]
    for item in SNIPPETS:
        if t >= item[0]:
            cue = item
    start, path, name, status, lines = cue
    ends = [c[0] for c in SNIPPETS[1:]] + [DUR]
    end = ends[SNIPPETS.index(cue)]
    progress = min(max((t - start) / (end - start), 0.0), 1.0)
    for i, colour in enumerate([(255, 95, 86), (255, 189, 46),
                                (39, 201, 63)]):
        cx = x0 + 34 + i * 40
        d.ellipse([cx - 11, y0 + 24, cx + 11, y0 + 46], fill=colour)
    d.text((x0 + 150, y0 + 18), f"{path}  >  {name}()",
           font=F_TITLE, fill=(235, 240, 248))
    d.line([x0, y0 + 66, x1, y0 + 66], fill=(42, 52, 72), width=2)
    visible = 8
    scroll = progress * max(len(lines) - visible, 0)
    first = int(scroll)
    frac = scroll - first
    line_h = 41
    top = y0 + 82
    for row in range(visible + 1):
        idx = first + row
        if idx >= len(lines):
            break
        y = top + (row - frac) * line_h
        if y < top - 6 or y > y1 - 118:
            continue
        number, text = lines[idx]
        if row == visible // 2:
            d.rectangle([x0 + 8, y - 3, x1 - 8, y + 36],
                        fill=(24, 38, 64))
            d.rectangle([x0 + 8, y - 3, x0 + 13, y + 36],
                        fill=(90, 170, 255))
        d.text((x0 + 30, y), f"{number:>4}", font=F_CODE,
               fill=(110, 122, 145))
        draw_code(d, x0 + 118, y, text[:52])
    d.line([x0, y1 - 76, x1, y1 - 76], fill=(42, 52, 72), width=2)
    dots = "." * (1 + int(t * 2) % 3)
    d.ellipse([x0 + 30, y1 - 54, x0 + 48, y1 - 36], fill=(80, 230, 120))
    font = F_CJK if any(ord(c) > 127 for c in status) else F_STATUS
    d.text((x0 + 64, y1 - 62), status + dots, font=font,
           fill=(140, 240, 160))
    clock = f"{t:04.1f} / {DUR:.1f}s"
    d.text((x1 - 30 - d.textlength(clock, font=F_STATUS), y1 - 60),
           clock, font=F_STATUS, fill=(150, 160, 180))
    d.rounded_rectangle([x0 + 30, y1 - 18, x1 - 30, y1 - 10], 4,
                        fill=(46, 56, 76))
    d.rounded_rectangle([x0 + 30, y1 - 18,
                         x0 + 30 + (x1 - x0 - 60) * t / DUR, y1 - 10],
                        4, fill=(255, 80, 140))
    return img


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-i", str(SRC),
           "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-",
           "-filter_complex",
           "[0:v]scale=864:1536,pad=1080:1920:108:0:black[bg];"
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
