#ifndef SOUND_H
#define SOUND_H
#include <snes.h>

#define SFX_HORN 0
#define SFX_BEEP 1
#define SFX_WHIRR 2
#define SFX_CRUNCH 3
#define SFX_CLUNK 4
#define SFX_POP 5
#define SFX_DING 6
#define SFX_CHUG 7
#define SFX_YAY 8
#define SFX_SKID 9
#define SFX_CAN 10
#define SFX_WIND 11
#define NSFX 12

void soundInit(void);  /* slow; screen off */
void sfx(u16 n);
void musicStreet(void);
void musicCozy(void);   /* winter and night */
void musicParty(void);
#endif
