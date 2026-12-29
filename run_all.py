#!/usr/bin/env python3
"""
run_all.py - one command for the whole Coco and Krishna ji reel.

    python run_all.py             install, render, join: the finished reel
    python run_all.py --test      one single picture, to see that it works
    python run_all.py --quick     a small and faster version of the reel

It needs Python 3.13 (64 bit), about 4 GB of free space and the internet
for the first start. Everything is installed in the folder env next to this
file, so nothing else on the computer changes.

It can be stopped with Ctrl+C at any time. The next start continues with
the first picture that is missing.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
import venv

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = os.path.join(HERE, "env")
PYTHON = os.path.join(ENV, "Scripts", "python.exe") if os.name == "nt" \
    else os.path.join(ENV, "bin", "python")
FRAMES = os.path.join(HERE, "frames")
SIZE_NOTE = os.path.join(FRAMES, "size.txt")
READY = os.path.join(ENV, "ready.txt")
PACKAGES = ("bpy==5.3.1", "numpy", "pillow", "imageio-ffmpeg")


def run(*command):
    """Runs one step and stops everything if that step fails."""
    done = subprocess.run([PYTHON, *command], cwd=HERE)
    if done.returncode:
        sys.exit(f"\nThis step failed: {' '.join(command)}")


def install():
    """Blender as a Python package, and three small helpers."""
    if os.path.exists(READY):
        return
    if sys.version_info[:2] != (3, 13):
        sys.exit("Python 3.13 is needed, this is Python "
                 f"{sys.version_info[0]}.{sys.version_info[1]}.\n"
                 "Get it from https://www.python.org/downloads/ and then\n"
                 "    Windows       py -3.13 run_all.py\n"
                 "    Mac, Linux    python3.13 run_all.py")
    print("STEP 1 of 3  Installing Blender for Python (only once)...",
          flush=True)
    venv.create(ENV, with_pip=True, clear=True)
    run("-m", "pip", "install", *PACKAGES)
    with open(READY, "w", encoding="utf-8") as f:
        f.write("\n".join(PACKAGES))


def prepare(size):
    """Old pictures are only kept if they fit to the new ones."""
    old = None
    if os.path.exists(SIZE_NOTE):
        with open(SIZE_NOTE, encoding="utf-8") as f:
            old = f.read().strip()
    if os.path.isdir(FRAMES) and old != str(size):
        shutil.rmtree(FRAMES)
    os.makedirs(FRAMES, exist_ok=True)
    with open(SIZE_NOTE, "w", encoding="utf-8") as f:
        f.write(str(size))
    pictures = glob.glob(os.path.join(FRAMES, "f_*.png"))
    if pictures:                      # the last one may be half written
        os.remove(max(pictures, key=os.path.getmtime))


def main():
    ap = argparse.ArgumentParser(description="Makes the whole reel.")
    ap.add_argument("--test", action="store_true", help="only one picture")
    ap.add_argument("--quick", action="store_true", help="small and faster")
    args = ap.parse_args()
    install()
    if args.test:
        run("coco_krishna.py", "--still", "13", "--percent", "70")
        print("\nIt works. Open still_13s.png")
        return
    size = 35 if args.quick else 70
    prepare(size)
    print("STEP 2 of 3  Making 960 pictures. This takes long...", flush=True)
    run("coco_krishna.py", "--percent", str(size))
    print("STEP 3 of 3  Joining the pictures...", flush=True)
    run("add_code_panel.py")
    print("\nReady. Open coco_krishna.mp4")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped. Start again to continue.")
