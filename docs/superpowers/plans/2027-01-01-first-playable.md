# Garbage Truck First Playable Implementation Plan

> Executed natively in one session (user said "run with it"). Steps use checkboxes.

**Goal:** One sunny street with the whole loop (title, 8 bins, dump, celebration, next round), with sound, as a plain LoROM `.sfc`.

**Architecture:** Python generators make all art and audio from code; PVSnesLib C game logic plus one small assembly sprite routine; tests run the ROM in two emulator cores through a Python libretro harness, pressing buttons and reading game variables by symbol name.

**Tech Stack:** PVSnesLib 4.8.0, Python 3 + Pillow + numpy, bsnes and snes9x libretro cores.

**Spec:** docs/superpowers/specs/2027-01-01-garbage-truck-game-design.md

## Global Constraints
- LoROM, no add-on chips, no SRAM, valid checksum, NTSC.
- VRAM/CGRAM/OAM written only in vblank or forced blank; at most 32 sprites and 34 sprite tiles per line.
- No way to lose or get stuck. No reading needed.
- Any of A/B/X/Y acts; L/R honk any time; Start (or A/B/X/Y) begins.

## Calls made here
- Left is *reverse*, with a beep-beep. The truck never turns round, so the arm stays on the bin side.
- Pressing the button near a bin while still rolling works: the truck brakes and lines itself up.
- Near an uncollected bin the truck slows, so bins are hard to overshoot.
- The dump works with any number of bins collected, so a skipped bin never blocks the ending.
- Cars use the far lane and wait while the arm is working. Nothing can collide.

## Review Focus (each gets a test)
1. Button mashing (all buttons, random) never hangs, and the round can still be finished.
2. Skipping every bin: the dump still works.
3. Letting go of the button while tipping: progress keeps, never goes back.
4. Driving into either end of the street: the truck stops and the camera does not wrap.
5. Holding a button from one stage into the next does not skip the celebration.

## Files
| File | Job |
|---|---|
| `tools/art.py`, `tools/pix.py` | draw art; convert to SNES tiles, maps, palettes, sprite tables |
| `tools/audio.py` | synthesize samples, write `.it` effects and song |
| `tools/emu.py` | libretro harness: run, press, read symbols, screenshot, record |
| `src/main.c` | boot, main loop, vblank transfers |
| `src/game.c`, `src/game.h` | truck, bins, dump, celebration, car, drawing |
| `src/sprites.asm` | `sprBegin/sprDraw/sprEnd` metasprite writer |
| `tests/test_game.py` | emulator tests |

## Tasks
### Task 1: Harness, boot and header
- [ ] Test: ROM runs 120 frames in both cores; header title, map mode 0x20, type 0x00, SRAM 0, checksum + complement = 0xFFFF and checksum matches the bytes.
- [ ] Implement harness and minimal ROM; pass; commit.

### Task 2: Art
- [ ] Test: generator asserts limits (768 street tiles, 256 backdrop tiles, 512 sprite tiles, 7 palettes). Look at the output images.
- [ ] Implement; commit.

### Task 3: Driving, bins and honking
- [ ] Tests: right moves truck; left reverses; both street ends clamp; pressing each of A/B/X/Y near a bin collects it; pressing away from a bin honks nothing and breaks nothing; L/R set `honkTimer`.
- [ ] Implement; pass; commit.

### Task 4: Dump, celebration, next round
- [ ] Tests: full round reaches `ST_PARTY`; release mid-tip keeps `tip`; zero bins still completes; held button does not skip party; next round resets all 8 bins.
- [ ] Implement; pass; commit.

### Task 5: Sound
- [ ] Test: audio is non-silent at title, honk raises level, no clipping at full volume.
- [ ] Implement; pass; commit.

### Task 6: Hardware safety and handover
- [ ] Tests: `lag_frame_counter` stays 0 through a round; sprite line limits hold on every sampled frame; 3-minute random mash survives; both cores agree on state.
- [ ] README with build, MiSTer and cartridge steps; commit.
