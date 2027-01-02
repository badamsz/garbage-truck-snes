# Garbage Truck

<p align="center"><img src="docs/img/box.png" width="608" alt="Box art: a big green garbage truck with a smiling star, and a happy blue bin"></p>

A SNES game for a 4-5 year old. Drive the truck, empty eight bins, tip the load
out at the recycling centre, have a party, go on to the next street. You can't
lose, and there is nothing to read.

<p align="center"><a href="https://badamsz.github.io/garbage-truck-snes/"><img src="docs/img/play.gif" width="512" alt="The truck drives up to a bin, and its arm lifts the bin and empties it. Click to play."></a></p>

<p align="center"><b><a href="https://badamsz.github.io/garbage-truck-snes/">▶ Play it in your browser</a></b></p>

`garbagetruck.sfc` is the finished game.

| | |
|---|---|
| ![Title screen](docs/img/title.png) | ![Picture menu: street, truck color, stars](docs/img/menu.png) |
| ![Spring rain](docs/img/spring.png) | ![Emptying a bin in the fall wind](docs/img/fall.png) |
| ![Front loader lifting a dumpster](docs/img/front-loader.png) | ![Rear loader and its helper](docs/img/rear-loader.png) |
| ![Winter: the can got knocked over](docs/img/winter-knock.png) | ![Night in the city](docs/img/night.png) |
| ![Pushing trash into the pit](docs/img/tipping-floor.png) | ![The party, with three stars](docs/img/party.png) |

## Playing

| Button | What it does |
|---|---|
| Right | drive |
| Left | back up (beep, beep); brakes harder while rolling forward |
| A, B, X or Y near a bin | the arm empties it |
| A, B, X or Y at the dump, held | tip out the load |
| L or R | honk and flash the lights; children wave |
| Start, held for a second and a half | back to the menu |

Pressing Start twice from the title just plays. In the menu, Up and Down pick a
row and Left and Right change it:

- **Street:** spring, summer, fall, winter or night. The next one comes up by
  itself after each party.
- **Truck:** side loader, front loader or rear loader.
- **Paint pot:** six truck colors.
- **Stars:** how hard it is.

| | 1 star | 2 stars | 3 stars |
|---|---|---|---|
| Lining up with a bin | anywhere near it | close, and slowly | very close, nearly stopped |
| Truck slows beside bins | yes | a little | no |
| Holding the button | works | press each time | press each time |
| Weather | gentle | stronger | strongest |

**The trucks** each stop in a different place:

- **Side loader:** the grabber behind the cab takes bins beside the truck.
- **Front loader:** stop just behind a dumpster. The forks lift it over the cab.
- **Rear loader:** pull past the bin. The helper hops off the back step, empties
  it and climbs back on.

**Tipping floor:** after the dump, push the heaps into the pit with the wheel
loader. Right or any big button pushes, Left backs up, Up and Down change lane.
It's optional: Start skips to the party, which also comes by itself after 15
quiet seconds. It doesn't affect the stars.

**Weather:** rain makes the road slippery, snow more so (and slower to pull away
on), and fall gusts push the truck along or hold it back.

**Oops:** at two and three stars, a grab that isn't lined up knocks the can over.
It hops back up, still full, so try again. An arrow shows which way to creep, and
the red button appears when a grab will work. A round without a knock earns three
stars; there is always at least one.

## On a MiSTer, with Zaparoo artwork

`mister/` holds the game with box art, screenshots, logo, background and
description for the Zaparoo menu. From a computer on the same network:

    python3 tools/install_mister.py root@<the MiSTer's address>

It adds the game to an existing `gamelist.xml` without touching other games, then
asks Zaparoo to refresh. By hand instead: copy `mister/games` onto the SD card,
update Zaparoo's media database, and run its media folder scraper for SNES (that
brings the pictures, not the description).

If an earlier `garbagetruck.sfc` is in `games/SNES/`, remove it or the game is
listed twice.

### NFC cards

| | | |
|---|---|---|
| ![Green side loader card](docs/card/side-loader-front.png) | ![Blue front loader card](docs/card/front-loader-front.png) | ![Purple rear loader card](docs/card/rear-loader-front.png) |

[`docs/card/cards.pdf`](docs/card/cards.pdf) has fronts and backs for three
bank-card-size cards, on a Letter page that also prints on A4. Print at 100%, on
sticker paper for a blank card. For a card printer or a print shop, use the PNGs
in `docs/card/`; they include 3 mm of bleed. Then write this to the card with the
Zaparoo app:

```
@SNES/Garbage Truck
```

All three start the same game; the truck is still chosen in the menu.
`python3 tools/card.py` redraws them.

## On a cartridge

1 MB (8 Mbit) LoROM, SlowROM, NTSC, no save RAM, no add-on chip. The file has
no copier header. It has not been tried on a cartridge yet, so try it on a flash
cartridge before burning a chip.

For one cartridge that holds only this game and can be written again, use a flash
board such as MouseBiteLabs'
[LoROM Flash](https://github.com/MouseBiteLabs/Super-Nintendo-Cartridges/tree/main/LoROM%20Flash):
one M29F160 chip, its "Group A" parts, no battery. Write `garbage-truck.sfc` to it
through the cartridge edge with an
[Open Source Cartridge Reader](https://github.com/sanni/cartreader) or an
[insideGadgets SNESxFlasher](https://shop.insidegadgets.com/product/snesxflasher/).

### Label and case

<img src="docs/case/label-side-loader.png" width="400" alt="Cartridge label with the green side loader"> <img src="docs/case/cover.png" width="800" alt="Case cover: screenshots on the back, title on the spine, green truck on the front">

- [labels.pdf](docs/case/labels.pdf): three labels for North American cartridge
  shells, 83.2 x 44 mm with a strip that folds over the top. Print on sticker paper.
- [cover.pdf](docs/case/cover.pdf): cover for Stone Age Gamer's BitBox case for
  SNES, on Legal paper.

Print both at 100%, and try them on plain paper first. `python3 tools/caseart.py`
redraws them. Its lettering is Press Start 2P, under the
[SIL Open Font License](tools/fonts/PressStart2P-OFL.txt).

## Building

Needs [PVSnesLib](https://github.com/alekmaul/pvsneslib) 4.8.0.

    export PVSNESLIB_HOME=/path/to/pvsneslib
    make

Art and sound are generated by `tools/art.py` and `tools/audio.py` (Python 3,
Pillow, numpy). Results are checked in; run `make assets` after changing them.
`build/preview/` then has a PNG of every picture.

After a rebuild, `python3 tools/zaparoo.py` refreshes `mister/` and the pictures
on this page. It needs the bsnes test core described below.
`python3 tools/preview.py` records the moving one at the top.

`python3 tools/webpage.py` puts the new game into `docs/index.html`, the page
behind the Play link. It's made from `web/page.html` and is a single file, so it
also works when opened from a disk. GitHub Pages serves it from `docs/` on
`main`. `node tests/test_web.js` plays a round with each truck in its emulator,
and `node tests/test_page.js` tries the page itself in Chromium.

## Testing

`make test` plays the game in two emulator cores (bsnes and Snes9x, built as
libretro cores) and checks the results. Point `BSNES_CORE` and `SNES9X_CORE` at
the `.so` files. bsnes needs `tools/bsnes-memory.patch`, which lets the tests
read the game's memory.

`python3 tests/test_install.py` checks the MiSTer installer.

## Good to know when changing things

- The console shows at most 34 sprite tiles on a line. The truck uses most of
  that, and a test fails if anything goes over.
- Work RAM holds random values at power-on and PVSnesLib does not clear all of
  it. Give every new variable a value in `gameBoot` or `gameReset`.

## License

[MIT](LICENSE). Two parts belong to others: `web/snesjs/` is
[SnesJs](https://github.com/angelo-wf/SnesJs) by angelo_wf, also MIT, and
`tools/bsnes-memory.patch` changes bsnes, so it follows bsnes's GPLv3.
