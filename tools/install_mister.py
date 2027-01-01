#!/usr/bin/env python3
"""Put the game and its Zaparoo menu artwork on a MiSTer over the network.

    python3 tools/install_mister.py root@192.168.1.50

Needs only ssh on this computer. Asks for the MiSTer's password unless you have
a key set up. Options:
    --games DIR   games folder on the MiSTer (default /media/fat/games)
    --no-scan     copy only; do not ask Zaparoo to refresh

An existing gamelist.xml keeps all its other games, and a copy of it is saved
as gamelist.xml.before-garbage-truck the first time. To install on a folder of
this computer instead (an SD card in a reader), give its games folder:
    python3 tools/install_mister.py --local /Volumes/MiSTer_Data/games
"""
import argparse
import io
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import time

NAME = "Garbage Truck"


def merge_gamelist(old, entry):
    """Add the game's entry to a gamelist, replacing an earlier one of its own.
    Everything else stays exactly as it was."""
    if old is None or not old.strip():
        return '<?xml version="1.0"?>\n<gameList>\n' + entry + "</gameList>\n"
    ours = re.compile(r"[ \t]*<game\b[^>]*>(?:(?!</game>).)*?<path>\s*(?:\./)?" + re.escape(NAME) + r"\.sfc\s*</path>.*?</game>[ \t]*\r?\n?", re.S)
    text = ours.sub("", old)
    if re.search(r"<gameList\s*/>", text):
        return re.sub(r"<gameList\s*/>", lambda m: "<gameList>\n" + entry + "</gameList>", text, count=1)
    i = text.rfind("</gameList>")
    if i < 0:
        raise ValueError("gamelist.xml has no </gameList>; left it alone")
    if i and text[i - 1] != "\n":
        entry = "\n" + entry
    return text[:i] + entry + text[i:]


def install(src, games):
    """Copy the bundle in folder src into a games folder on this machine."""
    if not os.path.isdir(games):
        sys.exit("No such games folder: " + games)
    snes = os.path.join(games, "SNES")
    for d, _, files in os.walk(os.path.join(src, "games", "SNES")):
        to = os.path.join(snes, os.path.relpath(d, os.path.join(src, "games", "SNES")))
        os.makedirs(to, exist_ok=True)
        for f in files:
            shutil.copyfile(os.path.join(d, f), os.path.join(to, f))
    path = os.path.join(snes, "gamelist.xml")
    old = None
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as f:
            old = f.read()
        if not os.path.exists(path + ".before-garbage-truck"):
            shutil.copyfile(path, path + ".before-garbage-truck")
    with open(os.path.join(src, "gamelist-entry.xml"), encoding="utf-8") as f:
        new = merge_gamelist(old, f.read())
    with open(path + ".new", "w", encoding="utf-8", newline="") as f:
        f.write(new)
    os.replace(path + ".new", path)
    print("Installed to " + snes)


def scan(cmd):
    """Ask Zaparoo to find the game, then to read its details and pictures."""
    def api(call):
        p = subprocess.run([cmd, "-api", call], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return p.returncode == 0, p.stdout.decode(errors="replace").strip()
    if not os.path.exists(cmd):
        print("Zaparoo is not at " + cmd + "; refresh its media database yourself.")
        return
    ok, out = api('media.generate:{"systems":["SNES"]}')
    if not ok:
        print("Zaparoo did not start a refresh: " + out)
        return
    print("Zaparoo is refreshing its SNES list...")
    for _ in range(120):                               # refused until the refresh is over
        time.sleep(3)
        ok, out = api('media.scrape:{"scraperId":"gamelist.xml","systems":["SNES"]}')
        if ok:
            print("Done: Zaparoo is reading the artwork now.")
            return
    print("Could not start reading the artwork: " + out)
    print("In Zaparoo, run the gamelist.xml scraper for SNES.")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("host", nargs="?")
    a.add_argument("--games", default="/media/fat/games")
    a.add_argument("--local", metavar="DIR")
    a.add_argument("--no-scan", action="store_true")
    a.add_argument("--unpacked", metavar="DIR", help=argparse.SUPPRESS)   # running on the MiSTer
    o = a.parse_args()
    src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mister")
    if o.unpacked:
        install(o.unpacked, o.games)
        if not o.no_scan:
            scan("/media/fat/Scripts/zaparoo.sh")
    elif o.local:
        install(src, o.local)
    elif o.host:
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as t:
            t.add(src, "mister")
            t.add(os.path.abspath(__file__), "install.py")
        run = "python3 $d/install.py --unpacked $d/mister --games " + shlex.quote(o.games) + (" --no-scan" if o.no_scan else "")
        cmd = "d=$(mktemp -d) && tar xzf - -C $d && " + run + "; r=$?; rm -rf \"$d\"; exit $r"
        sys.exit(subprocess.run(["ssh", o.host, cmd], input=buf.getvalue()).returncode)
    else:
        a.error("give the MiSTer's address, for example root@192.168.1.50")


if __name__ == "__main__":
    main()
