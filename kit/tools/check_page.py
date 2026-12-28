#!/usr/bin/env python3
"""Does the browser player run the ROM? A check in headless Chrome.

    python3 kit/tools/check_page.py [--out build/page] [--base URL]

Adapted from B3/S23's shared/tools/check_page.py. Run it from the cartridge's
folder. It serves that folder
on 127.0.0.1 only, for as long as the check takes, opens play/index.html in
headless Chrome, powers on, waits 6 seconds, and looks at a screenshot: the
first screen, a menu or a map, must be there. That proves the emulator runs the 128K 3E cartridge,
which it can only do when the page gives it the type.

A headless browser takes its screenshot when the page has loaded. So the
page is opened inside a frame, beside an image this server holds back for
the wanted number of seconds.

Needs Google Chrome, looked for in $CHROME and then in the usual place on
macOS. It is a check a person runs, not part of `make`.
"""
import argparse
import http.server
import os
import subprocess
import sys
import threading
import time

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.getcwd()               # run it from the cartridge's folder
PORT = 8765
BASE = ""                         # --base: check a published copy instead of this folder
W, H = 1000, 800
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
OUTER = """<!DOCTYPE html><html><body style="margin:0;background:#000">
<iframe src="{base}/play/index.html?{query}" style="width:{w}px;height:{h}px;border:0;display:block"></iframe>
<img src="/__slow?{wait}" width="1" height="1"></body></html>"""


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=REPO, **k)

    def do_GET(self):
        if self.path.startswith("/__slow?"):
            time.sleep(float(self.path.split("?")[1]))
            self.send_response(204)
            self.end_headers()
        elif self.path.startswith("/__outer?"):
            wait, query = self.path.split("?", 1)[1].split("&", 1)
            body = OUTER.format(base=BASE, query=query, wait=wait, w=W, h=H).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            super().do_GET()

    def log_message(self, *a):
        pass


def shot(path, wait, query):
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", f"--window-size={W},{H}",
                    "--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required",
                    f"--screenshot={path}", f"http://127.0.0.1:{PORT}/__outer?{wait}&{query}"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    return Image.open(path).convert("RGB")


def picture(img):
    """The emulator's picture: the box the player page draws it in, found as
    the pixels that are black. The page around it is a dark blue, never
    black, so this finds the box wherever the page puts it: centred with the
    switches under it, or beside a panel of controls."""
    r, g, b = img.split()
    brightest = ImageChops.lighter(ImageChops.lighter(r, g), b)
    box = brightest.point(lambda v: 255 if v <= 4 else 0).getbbox()
    return img.crop(box) if box else img


def lit(px):
    return max(px) > 70


def lit_share(img):
    data = list(img.getdata())
    return sum(1 for px in data if lit(px)) / len(data)


def coloured_share(img):
    """Of the lit pixels, the share that have a colour."""
    data = [px for px in img.getdata() if lit(px)]
    return sum(1 for px in data if max(px) - min(px) > 40) / max(1, len(data))


def tall_lines(img):
    """Columns of the picture lit over more than half their height."""
    w, h = img.size
    px = img.load()
    return [x for x in range(w) if sum(1 for y in range(h) if lit(px[x, y])) > h / 2]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=os.path.join(REPO, "build", "page"))
    ap.add_argument("--base", default="", help="e.g. https://hands-on-ai.retroverse.studio")
    args = ap.parse_args()
    global BASE
    BASE = args.base.rstrip("/")
    if not os.path.exists(CHROME):
        sys.exit(f"Chrome not found at {CHROME}. Set $CHROME.")
    os.makedirs(args.out, exist_ok=True)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    fails = 0

    def say(label, ok, detail=""):
        nonlocal fails
        fails += not ok
        print(f"  {'ok  ' if ok else 'FAIL'}  {label}{(' - ' + detail) if detail else ''}")

    print("check_page: play/index.html in headless Chrome")
    try:
        menu = picture(shot(os.path.join(args.out, "menu.png"), 6, "autostart=1"))
        share = lit_share(menu)
        say("powered on, the first screen shows: between 1% and 20% of the picture is lit", 0.01 < share < 0.20, f"{share:.1%}")
        say("it is in colour", coloured_share(menu) > 0.2, f"{coloured_share(menu):.0%} of lit pixels coloured")
    finally:
        server.shutdown()
    print(f"check_page: {'all pass' if not fails else str(fails) + ' FAILED'}. Screenshots are in {args.out}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
