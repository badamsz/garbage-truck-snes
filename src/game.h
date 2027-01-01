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
#define ST_MENU 6
#define ST_KNOCK 7 /* oops: the can got tipped over */
#define ST_FLOOR 8 /* pushing trash into the pit with the wheel loader */

/* engine.asm */
void sprDraw(u16 frame);
void sprEnd(void);
void loadSet(u16 n);          /* a street, OVER_ picture or SET_TRUCK + n; screen off */
void setStreetMap(u16 street);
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
extern u16 vbReady, boxPend, boxPose, frmBase, colVramR, colSrcR, colVramL, colSrcL;
extern u16 palPend, palOffset, mapOff, mapBank, layers, menuOn;
extern s16 camX, skyX, overX, overY;
extern u16 bright;

extern u16 state, frame;

void gameBoot(void);   /* once, at power-on */
void gameReset(u16 to); /* set up a street and go to ST_TITLE, ST_MENU, ST_DRIVE,
                         * ST_FLOOR or ST_PARTY; the screen must be off */
void gameUpdate(void);
void gameDraw(void);
#endif
