# Garbage truck game for SNES: design

Status: approved in conversation, 2027-01-01.

## Intent
A garbage truck game for a 4-5 year old, played on a MiSTer. The same ROM must
be suitable for flashing to a real cartridge. Assumed (not confirmed): the child
should be able to play alone, without an adult reading or rescuing them.

## Goals
- Side-view street; left/right drives a big, chunky truck.
- Stopping near a bin makes it wiggle. Any main button (A/B/X/Y) grabs, lifts,
  dumps and replaces it, with a crunch.
- A round is about 8 bins, then the dump, where holding a button tips out the
  load, then a celebration. About 3 minutes.
- L/R honk the horn and flash the lights at any time.
- Three streets (sunny neighborhood, snowy town, night city); choice of truck color.
- Original art and sound: bright colors, thick outlines, short cheerful tune.

## Non-goals
Saving, scores, two players, enhancement chips.

## Anti-goals
- Any way to lose or get stuck: no timers, lives or game over. Cars wait for the truck.
- Any required reading. Start is the only button needed to begin.
- Precision: stopping *near* a bin counts.

## Constraints
- Plain LoROM, no add-on chips, no SRAM, valid header and checksum.
- Must respect real hardware limits (VRAM writes only in blanking, sprite
  per-line limits, initialized registers and RAM), not just work in an emulator.
- NTSC, 60 Hz.

## Approaches
1. **C with PVSnesLib (picked).** Free, maintained, includes sprite, background
   and sound support. Slower code than assembly, but ample for this game.
2. Pure 65816 assembly. Most control and speed; slower to build and change, for
   performance this game does not need.
3. Visual game-maker tools. Quick start, but GUI-driven and harder to test or
   automate here.

## Milestones
1. First playable: one street, full collect-and-dump loop, sound. The child tries it.
2. After that feedback: other streets, truck colors, remaining polish.

## Testing
Emulator runs with scripted input and screenshots here; final check on the
user's MiSTer. Real-cartridge behavior is unverified until someone flashes one.

## Left to the builder
Art details, tune, exact distances and speeds, file layout.
