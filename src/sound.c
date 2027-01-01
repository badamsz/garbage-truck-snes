/* Sound effects and music, on top of PVSnesLib's SNESMOD player. */
#include "sound.h"
#include "../res/soundbank.h"

extern char SOUNDBANK__0, SOUNDBANK__1;    /* over 32 KB, so two banks */

/* places in the song (see make_song in tools/audio.py) */
#define SONG_STREET 0
#define SONG_PARTY 6
#define SONG_COZY 8

#define FX_PITCH 3      /* samples are 12 kHz */

/* volume 0..15 */
static const u8 fxVol[NSFX] = {13, 7, 7, 13, 12, 9, 11, 5, 12, 6, 13, 7};

void soundInit(void)
{
    u16 i;
    spcBoot();
    spcSetBank(&SOUNDBANK__1);  /* last bank first */
    spcSetBank(&SOUNDBANK__0);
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

void musicCozy(void)
{
    spcPlay(SONG_COZY);
    spcSetModuleVolume(150);
}

void musicParty(void)
{
    spcPlay(SONG_PARTY);
    spcSetModuleVolume(190);
}
