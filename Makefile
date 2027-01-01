ifeq ($(strip $(PVSNESLIB_HOME)),)
$(error Set PVSNESLIB_HOME to your PVSnesLib folder. See README.md)
endif

export ROMNAME := garbagetruck
# Effects must come first.
AUDIOFILES := res/effects.it res/song.it
export SOUNDBANK := res/soundbank
SMCONVFLAGS := -s -o $(SOUNDBANK) -V -b 5 -f
# The header title must be exactly 21 characters, padded with spaces.
ROMTITLE := GARBAGE TRUCK        # end of title

ROMBANKS := 16
ROMSIZE := 09

include ${PVSNESLIB_HOME}/devkitsnes/snes_rules

.PHONY: all clean test assets
all: $(SOUNDBANK).obj $(ROMNAME).sfc

src/sound.ps: $(SOUNDBANK).asm

# Redraw the pictures and sound. The results are checked in, so this is
# only needed after changing tools/art.py or tools/audio.py.
assets:
	python3 tools/art.py
	python3 tools/audio.py

test:
	python3 tests/test_game.py

clean: cleanBuildRes cleanRom cleanAudio
	rm -f src/*.ps src/*.asp
