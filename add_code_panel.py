#!/usr/bin/env python3
"""
add_code_panel.py - joins the frames of coco_krishna.py into a reel.

The film is on top, 1080 x 1200. Below it a black code editor types the
very function of coco_krishna.py that directs the scene of that moment.
There is no sound and no caption, so both can be added later.

    pip install pillow imageio-ffmpeg numpy
    python add_code_panel.py                 coco_krishna.mp4, 1080 x 1920
    python add_code_panel.py --film-only     only the film, 1080 x 1200
"""
import argparse
import glob
import io
import keyword
import os
import subprocess
import sys
import tokenize

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = "coco_krishna.py"
FPS, W, H, FILM = 24, 1080, 1920, 1200
PARTS = (("shot_river", 0.0), ("shot_enter", 2.35), ("shot_wake", 5.88),
         ("shot_bloom", 9.41), ("shot_flute", 11.76), ("shot_lotus", 15.29),
         ("shot_makhan", 17.65), ("shot_smile", 22.35), ("shot_raas", 24.71),
         ("shot_hug", 27.06), ("shot_gift", 30.59), ("shot_dawn", 35.29),
         ("hide", 40.0))                          # function, starts at


def find_font(size):
    """A monospaced font from Windows, macOS or Linux."""
    for name in ("consola.ttf", "DejaVuSansMono.ttf",
                 "/System/Library/Fonts/Menlo.ttc",
                 "LiberationMono-Regular.ttf", "UbuntuMono-R.ttf", "cour.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    sys.exit("No monospaced font found. Please install DejaVu Sans Mono.")


class Editor:
    """Shows the Blender script as if somebody was typing it."""

    COLOURS = dict(word=(197, 134, 192), name=(156, 220, 254),
                   call=(220, 220, 170), text=(206, 145, 120),
                   number=(181, 206, 168), note=(106, 153, 85),
                   plain=(212, 212, 212), own=(86, 156, 214))

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.font, self.small = find_font(20), find_font(19)
        self.step = self.font.getlength("M" * 100) / 100
        self.line_h, self.gutter = 29, 104
        self.top, self.bottom = 116, h - 42
        self.rows = (self.bottom - self.top) // self.line_h
        with open(os.path.join(HERE, SCRIPT), encoding="utf-8") as f:
            self.source = f.read()
        self.lines = self.source.split("\n")
        self.colours, self.cache = self.highlight(), {}
        self.plan, self.frame = self.make_plan(), self.furniture()

    def highlight(self):
        """One colour for every character, from Python's own tokenizer."""
        out = [[self.COLOURS["plain"]] * len(s) for s in self.lines]
        tokens = list(tokenize.generate_tokens(
            io.StringIO(self.source).readline))
        for i, tok in enumerate(tokens):
            kind, s = tok.type, tok.string
            after = tokens[i + 1].string if i + 1 < len(tokens) else ""
            if kind == tokenize.COMMENT:
                c = "note"
            elif kind == tokenize.NUMBER:
                c = "number"
            elif "STRING" in tokenize.tok_name[kind]:
                c = "text"
            elif kind == tokenize.NAME:
                c = "own" if s in ("self", "def", "class", "None", "True",
                                   "False", "lambda") else \
                    "word" if keyword.iskeyword(s) else \
                    "call" if after == "(" else "name"
            else:
                continue
            (r0, c0), (r1, c1) = tok.start, tok.end
            for r in range(r0, r1 + 1):
                a = c0 if r == r0 else 0
                b = c1 if r == r1 else len(self.lines[r - 1])
                out[r - 1][a:b] = [self.COLOURS[c]] * (b - a)
        return out

    def make_plan(self):
        """When each line is typed: every shot gets its own function."""
        at = [next(n for n, s in enumerate(self.lines)
                   if s.startswith(f"    def {name}(")) for name, _ in PARTS]
        plan = []
        for k in range(len(PARTS) - 1):
            block = range(at[k], at[k + 1])
            cost = [len(self.lines[n].strip()) + 5 for n in block]
            t = PARTS[k][1]
            scale = (PARTS[k + 1][1] - t - .05) / sum(cost)
            for n, c in zip(block, cost):
                plan.append((n, t, t + c * scale * .94))
                t += c * scale
        return plan

    def strip(self, n):
        """A finished, coloured line of code as a small picture."""
        if n not in self.cache:
            im = Image.new("RGB", (self.w - self.gutter, self.line_h))
            d = ImageDraw.Draw(im)
            s, c, i = self.lines[n], self.colours[n], 0
            while i < len(s):
                j = i
                while j < len(s) and c[j] == c[i]:
                    j += 1
                d.text((i * self.step, 4), s[i:j], c[i], self.font)
                i = j
            self.cache[n] = im
        return self.cache[n]

    def furniture(self):
        """Tabs, path and status bar; they never change."""
        im = Image.new("RGB", (self.w, self.h))
        d = ImageDraw.Draw(im)

        def write(x, y, s, c):
            d.text((x, y), s, c, self.small, "lm")

        d.rectangle((0, 0, self.w, 68), fill=(18, 18, 18))
        d.rectangle((0, 0, 312, 68), fill=(0, 0, 0))
        d.rectangle((0, 0, 312, 3), fill=(0, 122, 204))
        write(24, 36, "Py", (86, 156, 214))
        write(62, 36, SCRIPT, (255, 255, 255))
        write(272, 36, "x", (160, 160, 160))
        write(340, 36, "add_code_panel.py", (130, 130, 130))
        for x in (312, 566):
            d.line((x, 0, x, 68), fill=(44, 44, 44))
        d.line((0, 68, self.w, 68), fill=(44, 44, 44))
        write(24, 93, f"coco > {SCRIPT} > Film", (130, 130, 130))
        d.rectangle((0, self.bottom, self.w, self.h), fill=(0, 122, 204))
        y = (self.bottom + self.h) / 2
        for x, s in ((24, "main*"), (130, "0 errors"), (600, "Spaces: 4"),
                     (760, "UTF-8"), (880, "Blender Python")):
            write(x, y, s, (255, 255, 255))
        return im

    def draw(self, t):
        im = self.frame.copy()
        d = ImageDraw.Draw(im)
        now = max(i for i, p in enumerate(self.plan) if p[1] <= t + 1e-9)
        n, start, end = self.plan[now]
        text = self.lines[n]
        lead = len(text) - len(text.lstrip())
        done = min(1.0, (t - start) / max(1e-6, end - start))
        typed = lead + round((len(text) - lead) * done)
        first = max(0, n - self.rows + 2)
        for row, i in enumerate(range(first, n + 1)):
            y, here = self.top + row * self.line_h, i == n
            if here:
                d.rectangle((self.gutter - 8, y, self.w, y + self.line_h - 1),
                            outline=(46, 46, 46))
            d.text((self.gutter - 26, y + 4), str(i + 1), (210, 210, 210)
                   if here else (110, 118, 129), self.font, "ra")
            if not here:
                im.paste(self.strip(i), (self.gutter, y))
                continue
            wide = int(typed * self.step)
            if wide:
                im.paste(self.strip(i).crop((0, 2, wide, self.line_h - 2)),
                         (self.gutter, y + 2))
            x = self.gutter + wide
            d.rectangle((x + 1, y + 3, x + 3, y + self.line_h - 4),
                        fill=(255, 255, 255))
        return im


def main():
    ap = argparse.ArgumentParser(description="Film above, code below.")
    ap.add_argument("--film-only", action="store_true")
    ap.add_argument("--out", default="coco_krishna.mp4")
    args = ap.parse_args()
    frames = sorted(glob.glob(os.path.join(HERE, "frames", "f_*.png")))
    if not frames:
        sys.exit("No frames yet. Run coco_krishna.py first.")
    tall = FILM if args.film_only else H
    pipe = subprocess.Popen(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f",
         "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{tall}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", args.out],
        stdin=subprocess.PIPE)
    editor = None if args.film_only else Editor(W, H - FILM)
    for n, name in enumerate(frames):
        with Image.open(name) as im:
            film = im.convert("RGB")
        if film.size != (W, FILM):
            film = film.resize((W, FILM), Image.LANCZOS)
        page = Image.new("RGB", (W, tall))
        page.paste(film, (0, 0))
        if editor:
            page.paste(editor.draw(n / FPS), (0, FILM))
        pipe.stdin.write(page.tobytes())
        print(f"\rframe {n + 1}/{len(frames)}", end="", flush=True)
    pipe.stdin.close()
    if pipe.wait():
        sys.exit("\nffmpeg could not write the video.")
    print(f"\nSaved {args.out}")


if __name__ == "__main__":
    main()
