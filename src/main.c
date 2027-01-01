#include "game.h"

static void videoInit(void)
{
    setScreenOff();
    dmaClearVram();
    dmaCopyVram(&bg1_pic, VR_BG1, BG1_SIZE);
    dmaCopyVram(&bg2_pic, VR_BG2, BG2_SIZE);
    dmaCopyVram(&bg3_pic, VR_BG3, BG3_SIZE);
    dmaCopyVram(&bg2_map, VR_BG2MAP, 4096);
    dmaCopyVram(&bg3_map, VR_BG3MAP, 2048);
    dmaCopyVram(&obj_pic, VR_OBJ, 16384);
    dmaCopyVram(&box_pic, VR_OBJ, 4096);
    dmaCopyCGram(&bg_pal, 0, 256);
    dmaCopyCGram(&obj_pal, 128, 256);

    setMode(BG_MODE1, BG3_MODE1_PRIORITY_HIGH);
    bgSetGfxPtr(0, VR_BG1);
    bgSetGfxPtr(1, VR_BG2);
    bgSetGfxPtr(2, VR_BG3);
    bgSetMapPtr(0, VR_BG1MAP, SC_64x32);
    bgSetMapPtr(1, VR_BG2MAP, SC_64x32);
    bgSetMapPtr(2, VR_BG3MAP, SC_32x64);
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
    gameReset();
    state = ST_TITLE;
    musicStreet();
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
