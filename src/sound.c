/* Sound effects and music, on top of PVSnesLib's SNESMOD player. */
#include "sound.h"
#include "../res/soundbank.h"

extern char SOUNDBANK__;

/* places in the song (see make_song in tools/audio.py) */
#define SONG_STREET 0
#define SONG_PARTY 6

#define FX_PITCH 3      /* samples are 12 kHz */

/* volume 0..15 */
static const u8 fxVol[NSFX] = {13, 7, 7, 13, 12, 9, 11, 5, 12};

void soundInit(void)
{
    u16 i;
    spcBoot();
    spcSetBank(&SOUNDBANK__);
    spcStop();
    spcLoad(MOD_SONG);
    for (i = 0; i < NSFX; i++)
        spcLoadEffect(i);
    spcSetModuleVolume(150);
}

void sfx(u16 n)
{
    spcEffect(FX_PITCH, n, (fxVol[n] << 4) + 8);
}

void musicStreet(void)
{
    spcPlay(SONG_STREET);
    spcSetModuleVolume(150);
}

void musicParty(void)
{
    spcPlay(SONG_PARTY);
    spcSetModuleVolume(190);
}
