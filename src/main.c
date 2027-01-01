#include "game.h"

static void videoInit(void)
{
    setScreenOff();
    dmaClearVram();
    dmaCopyVram(&obj_pic, VR_OBJ, 16384);
    dmaCopyVram(&box_pic, VR_OBJ, 4096);
    dmaCopyCGram(&obj_pal, 128, 256);

    setMode(BG_MODE1, BG3_MODE1_PRIORITY_HIGH);
    bgSetGfxPtr(0, VR_BG1);
    bgSetGfxPtr(1, VR_BG2);
    bgSetGfxPtr(2, VR_BG3);
    bgSetMapPtr(0, VR_BG1MAP, SC_64x32);
    bgSetMapPtr(1, VR_BG2MAP, SC_64x32);
    bgSetMapPtr(2, VR_BG3MAP, SC_32x32);
    oamInitGfxAttr(VR_OBJ, OBJ_SIZE16_L32);
    /* Maps are drawn one line down by the hardware; line them up. */
    bgSetScroll(0, 0, 0xFFFF);
    bgSetScroll(1, 0, 0xFFFF);
}

int main(void)
{
    gameBoot();
    soundInit();
    videoInit();
    gameReset(ST_TITLE);
    nmiSet(vblankTransfer);

    while (1)
    {
        gameUpdate();
        gameDraw();
        sprEnd();
        vbReady = 1;
        spcProcess();
        WaitForVBlank();
        frame++;
    }
    return 0;
}
