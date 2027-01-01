"""Checks for tools/install_mister.py. Needs nothing but Python."""
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from install_mister import merge_gamelist

ENTRY = open(os.path.join(ROOT, "mister", "gamelist-entry.xml")).read()
OTHER = '<?xml version="1.0"?>\r\n<gameList>\r\n\t<game id="7"><path>./Other Garbage Truck.sfc</path><name>A &amp; B</name></game>\r\n\t<game><path>./Z.sfc</path></game>\r\n</gameList>\r\n'


def paths(x):
    return [g.findtext("path") for g in ET.fromstring(x.encode()).findall("game")]


us = "./Garbage Truck.sfc"
assert paths(merge_gamelist(None, ENTRY)) == [us]
assert paths(merge_gamelist("<gameList/>", ENTRY)) == [us]
once = merge_gamelist(OTHER, ENTRY)
assert paths(once) == ["./Other Garbage Truck.sfc", "./Z.sfc", us]
assert OTHER[:OTHER.rfind("</gameList>")] in once, "other games are untouched"
assert merge_gamelist(once, ENTRY) == once, "installing twice changes nothing"
try:
    merge_gamelist("<gameList><game>", ENTRY)
    raise SystemExit("a broken list must be refused")
except ValueError:
    pass

with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + "/SNES")
    open(d + "/SNES/gamelist.xml", "w", newline="").write(OTHER)
    for _ in range(2):
        subprocess.run([sys.executable, ROOT + "/tools/install_mister.py", "--local", d], check=True, stdout=subprocess.DEVNULL)
    assert open(d + "/SNES/gamelist.xml.before-garbage-truck", newline="").read() == OTHER
    g = ET.parse(d + "/SNES/gamelist.xml").getroot().findall("game")[-1]
    for k in ("path", "image", "boxart2d", "screenshot", "titleshot", "wheel", "fanart"):
        assert os.path.exists(os.path.join(d, "SNES", g.findtext(k))), k
    assert open(d + "/SNES/Garbage Truck.sfc", "rb").read() == open(ROOT + "/garbagetruck.sfc", "rb").read(), "run tools/zaparoo.py after building"
print("install checks passed")
