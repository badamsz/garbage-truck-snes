"""Build docs/index.html: the whole game and its emulator in one web page."""
import base64, gzip, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*p, mode="r"):
    with open(os.path.join(ROOT, *p), mode) as f:
        return f.read()


page = read("web", "page.html")
notice = "/*\nSnesJs, https://github.com/angelo-wf/SnesJs\n" + read("web", "snesjs", "LICENSE.txt") + "*/\n"
code = notice + "\n".join(read("web", "snesjs", n + ".js") for n in ("cart", "dsp", "spc", "apu", "pipu", "cpu", "snes"))
assert "</script" not in code
rom = base64.b64encode(gzip.compress(read("garbagetruck.sfc", mode="rb"), 9, mtime=0)).decode()
for mark, text in (("<!--EMULATOR-->", "<script>\n" + code + "\n</script>"), ("<!--ROM-->", rom)):
    assert page.count(mark) == 1, mark
    page = page.replace(mark, text)
with open(os.path.join(ROOT, "docs", "index.html"), "w") as f:
    f.write(page)
open(os.path.join(ROOT, "docs", ".nojekyll"), "w").close()
print("docs/index.html", len(page) // 1024, "KB")
