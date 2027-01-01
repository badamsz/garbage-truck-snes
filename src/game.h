#ifndef GAME_H
#define GAME_H
#include <snes.h>
#include "gfx.h"
#include "sound.h"

#define NBINS 8

/* Game states */
#define ST_TITLE 0
#define ST_DRIVE 1
#define ST_PICK 2  /* arm is emptying a bin */
#define ST_TIP 3   /* at the dump, tipping out the load */
#define ST_PARTY 4
#define ST_FADE 5

/* engine.asm */
void sprDraw(u16 frame);
void sprEnd(void);
void loadColumn(u16 srcOffset, u16 vram);
void vblankTransfer(void);

/* VRAM layout, in words */
#define VR_OBJ 0x0000
#define VR_BG1 0x2000
#define VR_BG2 0x5000
#define VR_BG1MAP 0x6000
#define VR_BG2MAP 0x6800
#define VR_BG3 0x7000
#define VR_BG3MAP 0x7800

/* shared with engine.asm */
extern s16 sprX, sprY;
extern u16 sprAttr, oamIdx;
extern u16 vbReady, boxPend, boxOffset, colVramR, colSrcR, colVramL, colSrcL;
extern s16 camX, skyX, logoY;
extern u16 bright;

extern u16 state, frame;

void gameBoot(void);   /* once, at power-on */
void gameReset(void);  /* new round; screen must be off */
void gameUpdate(void);
void gameDraw(void);
#endif
