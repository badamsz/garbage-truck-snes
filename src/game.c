/* Garbage truck game logic.
 *
 * The truck always faces right. Right drives, left backs up with a beep.
 * Nothing here can be lost: every state moves on with any big button. */
#include "game.h"

#define TRUCK_Y 124
#define HOPPER 75       /* where a bin is tipped, from the truck's left edge */
#define TRUCK_MIN 20
#define TRUCK_MAX (PIT_X + 92)
#define CAM_MAX (WORLD_W - 256)
#define CAM_LEAD 56

#define NEAR 48         /* "close enough" distance to a bin, either side */
#define V_MAX 30        /* speeds are in 1/16 pixel per frame */
#define V_SLOW 14       /* past a full bin */
#define V_BACK -18

#define BIN_Y 174
#define BIN_TOP 92
#define CLAW_HOME 146

/* arm timeline, in frames */
#define A_REACH 24
#define A_UP 64
#define A_TIP 82
#define A_HOLD 136
#define A_UNTIP 148
#define A_DOWN 184
#define A_END 212

#define TIP_MAX 160
#define NPART 20
#define IDLE_HINT 240   /* show the arrow after 4 quiet seconds */

#define BTN_MAIN (KEY_A | KEY_B | KEY_X | KEY_Y)
#define BTN_HORN (KEY_L | KEY_R)

#define PAL(n) ((n) << 9)

/* shared with engine.asm */
s16 sprX, sprY;
u16 sprAttr, oamIdx;
u16 vbReady, boxPend, boxOffset, colVramR, colSrcR, colVramL, colSrcL;
s16 camX, skyX, logoY;
u16 bright;

u16 state, frame;

s16 truckX, truckV, truckSub;
u16 hubPh, hubSub;
s16 binX[NBINS];
u16 binDone[NBINS];
u16 binCount;
s16 nearBin;            /* index of the full bin in reach, or -1 */
u16 pickT, honkTimer, hudPop;
u16 idle;
s16 tip;                /* how far the box is raised, 0..TIP_MAX */
s16 pileH, pileMax;
u16 tipT, partyT, rounds;
u16 boxFrame;
s16 camCol;
u16 carOn, carPal, carWait;
s16 carX;
u16 waveT, beepT, chugT;
s16 kidX[NKIDS];

/* particles: position in 1/16 pixel (world x, screen y) */
u16 pLife[NPART], pX[NPART], pFr[NPART], pGrav[NPART];
s16 pY[NPART], pVX[NPART], pVY[NPART], pFloor[NPART];
u16 pNext;

static u16 seed;
static u16 held, down;

static u16 rnd(void)
{
    u16 b = seed & 1;
    seed >>= 1;
    if (b)
        seed ^= 0xB400;
    return seed;
}

static void part(u16 x, s16 y, s16 vx, s16 vy, u16 fr, u16 life, u16 grav, s16 floor)
{
    u16 i = pNext;
    pX[i] = x << 4;
    pY[i] = y << 4;
    pVX[i] = vx;
    pVY[i] = vy;
    pFr[i] = fr;
    pLife[i] = life;
    pGrav[i] = grav;
    pFloor[i] = floor;
    i++;
    if (i == NPART)
        i = 0;
    pNext = i;
}

static void starBurst(s16 x, s16 y)
{
    part(x, y, -24, -32, FR_STAR, 36, 2, 300);
    part(x, y, 24, -32, FR_STAR, 36, 2, 300);
    part(x, y, -12, -48, FR_STAR_S, 36, 2, 300);
    part(x, y, 12, -48, FR_STAR_S, 36, 2, 300);
}

static void partUpdate(void)
{
    u16 i;
    for (i = 0; i < NPART; i++)
    {
        if (pLife[i] == 0)
            continue;
        pLife[i]--;
        pX[i] += pVX[i];
        pY[i] += pVY[i];
        pVY[i] += pGrav[i];
        if (pVY[i] > 0 && (pY[i] >> 4) > pFloor[i])
            pLife[i] = 0;
    }
}

/* ------------------------------------------------------------- camera */
static void queueColumn(s16 col, u16 right)
{
    u16 src, vr;
    if (col < 0 || col >= WORLD_COLS)
        return;
    src = (u16)col << 6;
    vr = VR_BG1MAP + (col & 31);
    if (col & 32)
        vr += 0x400;
    if (right)
    {
        colSrcR = src;
        colVramR = vr;
    }
    else
    {
        colSrcL = src;
        colVramL = vr;
    }
}

static void camPlace(void)
{
    camX = truckX - CAM_LEAD;
    if (camX < 0)
        camX = 0;
    if (camX > CAM_MAX)
        camX = CAM_MAX;
    skyX = camX >> 3;
}

static void camUpdate(void)
{
    s16 c;
    camPlace();
    c = camX >> 3;
    if (c > camCol)
        queueColumn(c + 40, 1);
    else if (c < camCol)
        queueColumn(c - 8, 0);
    camCol = c;
}

/* -------------------------------------------------------------- setup */
/* Memory holds random values at power-on and the library does not clear all
 * of it, so everything that gameReset leaves alone is set here. */
void gameBoot(void)
{
    frame = 0;
    rounds = 0;
    sprAttr = 0;
    oamIdx = 0;
    vbReady = 0;
    colVramR = 0;
    colVramL = 0;
    held = 0;
    down = 0;
}

void gameReset(void)
{
    u16 i;
    s16 c;
    seed = 0xACE1 + frame;
    if (seed == 0)
        seed = 1;
    truckX = TRUCK_MIN;
    truckV = 0;
    truckSub = 0;
    c = BIN_FIRST;
    for (i = 0; i < NBINS; i++)
    {
        binX[i] = c;
        binDone[i] = 0;
        c += BIN_STEP;
    }
    c = KID_FIRST;
    for (i = 0; i < NKIDS; i++)
    {
        kidX[i] = c;
        c += KID_STEP;
    }
    for (i = 0; i < NPART; i++)
        pLife[i] = 0;
    pNext = 0;
    hubPh = 0;
    hubSub = 0;
    honkTimer = 0;
    waveT = 0;
    beepT = 0;
    chugT = 0;
    hudPop = 0;
    carWait = 0;
    pileMax = 0;
    binCount = 0;
    nearBin = -1;
    pickT = 0;
    tip = 0;
    pileH = 0;
    tipT = 0;
    partyT = 0;
    carOn = 0;
    idle = IDLE_HINT;
    boxFrame = 0;
    boxOffset = 0;
    boxPend = 1;
    camPlace();
    camCol = camX >> 3;
    for (c = camCol - 8; c < camCol + 41; c++)
    {
        if (c >= 0)
            loadColumn((u16)c << 6, (c & 32) ? VR_BG1MAP + 0x400 + (c & 31) : VR_BG1MAP + (c & 31));
    }
    logoY = -1;
    bright = 15;
    state = ST_DRIVE;
}

/* -------------------------------------------------------------- truck */
static void rollWheels(s16 d)
{
    hubSub += d;
    while ((s16)hubSub >= 6)
    {
        hubSub -= 6;
        hubPh++;
    }
    while ((s16)hubSub < 0)
    {
        hubSub += 6;
        hubPh--;
    }
}

static void truckMove(void)
{
    s16 old = truckX;
    truckSub += truckV;
    while (truckSub >= 16)
    {
        truckSub -= 16;
        truckX++;
    }
    while (truckSub < 0)
    {
        truckSub += 16;
        truckX--;
    }
    if (truckX < TRUCK_MIN)
    {
        truckX = TRUCK_MIN;
        truckV = 0;
        truckSub = 0;
    }
    if (truckX > TRUCK_MAX)
    {
        truckX = TRUCK_MAX;
        truckV = 0;
        truckSub = 0;
    }
    rollWheels(truckX - old);
}

static void findNear(void)
{
    u16 i;
    s16 d;
    nearBin = -1;
    for (i = 0; i < NBINS; i++)
    {
        if (binDone[i])
            continue;
        d = binX[i] - truckX - HOPPER;
        if (d > -NEAR && d < NEAR)
            nearBin = i;
    }
}

static void driveUpdate(void)
{
    s16 top;
    findNear();
    top = V_MAX;
    if (nearBin >= 0)
        top = V_SLOW;
    if (held & KEY_RIGHT)
    {
        idle = 0;
        if (truckV < top)
            truckV++;
        if (truckV > top)
            truckV -= 2;
    }
    else if (held & KEY_LEFT)
    {
        idle = 0;
        if (truckV > V_BACK)
            truckV -= 2;
        if (beepT == 0 && truckX > TRUCK_MIN)
        {
            sfx(SFX_BEEP);
            beepT = 34;
        }
    }
    else
    {
        if (truckV > 1)
            truckV -= 2;
        else if (truckV < -1)
            truckV += 2;
        else
            truckV = 0;
        if (idle < IDLE_HINT)
            idle++;
    }
    truckMove();

    if (truckV > 6)
    {
        if (chugT == 0)
        {
            sfx(SFX_CHUG);
            chugT = 16;
            if (nearBin < 0)    /* exhaust */
                part(truckX - 8, 166, -4, -6, FR_PUFF, 14, 0, 300);
        }
    }

    if (nearBin >= 0 && (held & BTN_MAIN))
    {
        state = ST_PICK;
        pickT = 0;
        truckV = 0;
        idle = 0;
    }
    else if (truckX > TRUCK_MAX - 32)
    {
        state = ST_TIP;
        truckV = 0;
        tipT = 0;
        pileMax = 14 + binCount + binCount;
    }
}

/* ---------------------------------------------------------------- arm */
static void pickUpdate(void)
{
    s16 d;
    u16 x;
    d = binX[nearBin] - HOPPER - truckX;
    if (d)
    {   /* line the truck up first */
        if (d > 2)
            d = 2;
        if (d < -2)
            d = -2;
        truckX += d;
        rollWheels(d);
        return;
    }
    d = carX - truckX;
    if (carOn && pickT == 0 && d > -66 && d < 134)
        return;     /* let a passing car clear the truck before the arm moves */
    x = binX[nearBin];
    pickT++;
    if (pickT == 1 || pickT == A_REACH + 1 || pickT == A_UNTIP)
        sfx(SFX_WHIRR);
    if (pickT == A_REACH)
        sfx(SFX_CLUNK);
    if (pickT >= A_TIP && pickT < A_TIP + 40 && (pickT & 7) == 0)
    {
        part(x - 10 + (rnd() & 7), BIN_TOP + 14, (s16)(rnd() & 15) - 8, 8, FR_TRASH0 + (((pickT >> 3) + nearBin) & 3), 60, 3, 128);
        sfx(SFX_POP);
    }
    if (pickT == A_TIP + 46)
    {
        sfx(SFX_CRUNCH);
        part(x - 20, 106, -12, -6, FR_PUFF, 20, 0, 300);
        part(x + 4, 106, 12, -6, FR_PUFF, 20, 0, 300);
    }
    if (pickT == A_DOWN)
    {
        binDone[nearBin] = 1;
        binCount++;
        hudPop = 24;
        sfx(SFX_DING);
        starBurst(x - 8, BIN_Y - 32);
    }
    if (pickT >= A_END)
    {
        state = ST_DRIVE;
        nearBin = -1;
    }
}

/* --------------------------------------------------------------- dump */
static void setBox(void)
{
    u16 f;
    f = tip >> 5;
    if (f > 4)
        f = 4;
    if (f != boxFrame)
    {
        boxFrame = f;
        boxOffset = f << 12;
        boxPend = 1;
    }
}

static void tipUpdate(void)
{
    if (truckX < TRUCK_MAX)
    {
        truckX++;
        rollWheels(1);
        return;
    }
    tipT++;
    if (tip < TIP_MAX)
    {
        if (held & BTN_MAIN)
        {
            tip++;
            if ((tip & 31) == 1)
                sfx(SFX_WHIRR);
        }
    }
    setBox();
    if (tip >= 80 && pileH < pileMax && (tip >= TIP_MAX || (held & BTN_MAIN)))
    {
        if ((tipT & 7) == 0)
        {
            part(truckX - 8, 160, -10 - (s16)(rnd() & 31), -12, FR_TRASH0 + ((tipT >> 3) % 5), 60, 3, 170 - pileH);
            sfx(SFX_POP);
        }
        if ((tipT & 7) == 4)
            pileH++;
    }
    if (tip >= TIP_MAX && pileH >= pileMax)
    {
        state = ST_PARTY;
        partyT = 0;
        rounds++;
        musicParty();
        sfx(SFX_YAY);
        starBurst(truckX + 56, 110);
    }
}

static void partyUpdate(void)
{
    u16 r;
    partyT++;
    if (tip > 0)
    {
        tip -= 2;
        setBox();
    }
    if ((partyT & 7) == 0)
    {
        r = rnd();
        part(camX + (r & 0xFF), -14, (s16)((r >> 8) & 15) - 8, 12 + ((r >> 12) & 7), FR_CONF0 + (partyT >> 3) % 3, 200, 0, 224);
    }
    if ((partyT & 63) == 32)
    {
        r = rnd();
        starBurst(camX + 24 + (r & 127) + (r >> 10), 40 + ((r >> 7) & 31));
        sfx(SFX_POP);
    }
    /* A fresh press, and only once everyone has enjoyed the party. */
    if (partyT > 180 && (down & (BTN_MAIN | KEY_START)))
        state = ST_FADE;
    if (partyT > 60000)
        partyT = 200;
}

static void fadeUpdate(void)
{
    if (frame & 1)
        return;
    if (bright > 0 && bright < 16)
    {
        bright--;
        if (bright == 0)
            bright = 0x80;
        return;
    }
    /* The screen is off now: build the next round. */
    gameReset();
    musicStreet();
}

/* ------------------------------------------------------------ traffic */
static void carUpdate(void)
{
    s16 nx;
    if (!carOn)
    {
        if (state == ST_DRIVE && camX > 64 && camX < CAM_MAX - 400 && (rnd() & 255) == 7)
        {
            carOn = 1;
            carX = camX + 264;
            carPal = PAL(rounds + binCount + (rnd() & 1));
            while (carPal > PAL(2))
                carPal -= PAL(3);
        }
        return;
    }
    nx = carX - 2;
    if (state == ST_PICK)
        nx -= 2;
    carWait = 0;
    if (state == ST_PICK && carX >= truckX + 134 && nx < truckX + 138)
    {
        carWait = 1;    /* be polite: wait for the garbage truck */
        return;
    }
    carX = nx;
    if (carX < camX - 72 || carX > camX + 400 || state == ST_TIP)
        carOn = 0;
}

/* -------------------------------------------------------------- frame */
void gameUpdate(void)
{
    held = padsCurrent(0);
    down = padsDown(0);

    if (honkTimer)
        honkTimer--;
    if (waveT)
        waveT--;
    if (beepT)
        beepT--;
    if (chugT)
        chugT--;
    if (hudPop)
        hudPop--;

    if ((down & BTN_HORN) && state != ST_FADE)
    {
        sfx(SFX_HORN);
        honkTimer = 32;
        waveT = 120;
        if (state != ST_PICK)
            part(truckX + 126, 130, 10, -14, FR_NOTE, 40, 0, 300);
    }

    if (state == ST_TITLE)
    {
        if (down & (BTN_MAIN | KEY_START))
        {
            state = ST_DRIVE;
            sfx(SFX_HORN);
            honkTimer = 32;
        }
    }
    else
    {
        if (logoY < 160)
            logoY += 4;
        if (state == ST_DRIVE)
            driveUpdate();
        else if (state == ST_PICK)
            pickUpdate();
        else if (state == ST_TIP)
            tipUpdate();
        else if (state == ST_PARTY)
            partyUpdate();
        else
            fadeUpdate();
    }
    carUpdate();
    partUpdate();
    camUpdate();
}

/* ------------------------------------------------------------ drawing */
static void at(s16 x, s16 y, u16 fr)
{
    sprX = x;
    sprY = y;
    sprDraw(fr);
}

static void drawButton(s16 x, s16 y)
{
    at(x, y, (frame & 16) ? FR_BTN1 : FR_BTN0);
}

static void drawBins(s16 tx)
{
    u16 i, t;
    s16 x, y, cl;
    for (i = 0; i < NBINS; i++)
    {
        x = binX[i] - camX - 16;
        if (x < -40 || x > 260)
            continue;
        if (state == ST_PICK && i == nearBin)
        {
            t = pickT;
            y = BIN_Y;
            cl = BIN_Y + 10;
            if (t < A_REACH)
                cl = CLAW_HOME + t + (t >> 1) + (t >> 4);
            else if (t < A_UP)
                y = BIN_Y - ((t - A_REACH) << 1);
            else if (t < A_UNTIP)
                y = BIN_Y - ((A_UP - A_REACH) << 1);
            else if (t < A_DOWN)
                y = BIN_Y - ((A_UP - A_REACH) << 1) + ((t - A_UNTIP) << 1);
            else
                cl = BIN_Y + 10 - ((t - A_DOWN) << 1);
            if (y > BIN_Y)
                y = BIN_Y;
            if (t >= A_REACH && t < A_DOWN)
                cl = y + 10;
            if (cl < CLAW_HOME && y == BIN_Y)
                cl = CLAW_HOME;
            if (t >= A_TIP + 12 && t < A_HOLD && (t & 4))
                y++;                /* shake the last bits out */
            if (t >= A_UP && t < A_UP + 6)
                at(x, y, FR_BIN_T1);
            else if (t >= A_UP + 6 && t < A_UP + 12)
                at(x, y, FR_BIN_T2);
            else if (t >= A_UP + 12 && t < A_HOLD)
                at(x, y, FR_BIN_T3);
            else if (t >= A_HOLD && t < A_HOLD + 6)
                at(x, y, FR_BIN_T2);
            else if (t >= A_HOLD + 6 && t < A_UNTIP)
                at(x, y, FR_BIN_T1);
            else
                at(x, y, FR_BIN);
            at(x, cl, FR_CLAW);
            if (t < A_UP)
                at(x + 8, y - 9, FR_TRASH0);
            /* mast: stacked from the claw back to the truck, never on the
             * same lines as the claw, to keep sprite tiles per line down */
            if (cl > CLAW_HOME)
            {
                for (y = cl - 16; y > CLAW_HOME - 16; y -= 16)
                    at(x + 8, y, FR_MAST);
            }
            else
            {
                for (y = cl + 16; y < CLAW_HOME + 8; y += 16)
                    at(x + 8, y, FR_MAST);
            }
            continue;
        }
        if (i == nearBin && state == ST_DRIVE)
        {
            drawButton(x + 32, BIN_Y + 6);
            y = BIN_Y;
            if (frame & 8)
                y--;
            at(x, y, (frame & 8) ? FR_BIN_WIG : FR_BIN_WIG_L);
            at(x + 8, y - 10, FR_TRASH0);
        }
        else
        {
            at(x, BIN_Y, FR_BIN);
            if (!binDone[i])
                at(x + 8, BIN_Y - 9, FR_TRASH0);
        }
    }
}

static void drawHud(void)
{
    u16 i;
    s16 x;
    x = 36;
    for (i = 0; i < NBINS; i++)
    {
        sprAttr = (i < binCount) ? PAL(1) : PAL(6);
        at(x, (hudPop && i == binCount - 1 && (hudPop & 4)) ? 6 : 10, FR_HUDBIN);
        x += 24;
    }
    sprAttr = 0;
}

static void drawParticles(void)
{
    u16 i;
    for (i = 0; i < NPART; i++)
    {
        if (pLife[i])
            at((s16)(pX[i] >> 4) - camX, pY[i] >> 4, pFr[i]);
    }
}

static void drawKids(void)
{
    u16 i, f;
    s16 x, y;
    f = FR_KID0;
    y = 104;
    if (waveT)
        f = (frame & 8) ? FR_KID1 : FR_KID2;
    for (i = 0; i < NKIDS; i++)
    {
        x = kidX[i] - camX;
        if (x > -16 && x < 256)
            at(x, y, f);
    }
    if (state == ST_PARTY || (state == ST_FADE && partyT))
    {
        for (i = 0; i < 3; i++)
        {
            x = (frame + (i << 3)) & 31;
            y = (x < 16) ? 104 - (x >> 1) : 96 + ((x - 16) >> 1);
            at(32 + (i << 6) + (i << 4), y, (frame & 8) ? FR_KID1 : FR_KID2);
        }
    }
}

void gameDraw(void)
{
    s16 tx, hop, d;
    u16 roomy;
    tx = truckX - camX;
    d = carX - truckX;
    roomy = (!carOn || (state != ST_PICK && (d < -64 || d > 136)));

    sprAttr = 0;
    if (state == ST_TITLE)
        drawButton(112, 192);
    else
        drawHud();
    if (state == ST_TIP && tip < TIP_MAX && truckX >= TRUCK_MAX)
        drawButton(tx + 52, 84);
    if (state == ST_PARTY && partyT > 180)
        drawButton(112, 192);
    if (state == ST_DRIVE && idle >= IDLE_HINT && nearBin < 0)
        at(tx + 132 + ((frame >> 3) & 3) + ((frame >> 3) & 3), 92, FR_ARROW);
    drawParticles();

    /* lights: honking, backing up or working */
    if (roomy && ((honkTimer & 4) || (beepT > 17) || ((state == ST_PICK || state == ST_TIP) && (frame & 16))))
        at(tx + 89, TRUCK_Y - 7, FR_GLOW);
    if (roomy && (honkTimer & 4) && (state == ST_DRIVE || state == ST_TITLE))
        at(tx + 107, TRUCK_Y + 31, FR_GLOW);

    drawBins(tx);

    hop = TRUCK_Y;
    if (state == ST_PARTY && tip <= 0 && (partyT & 16))
        hop -= 2;
    at(tx + 16, hop + 44, FR_HUB0 + (hubPh & 3));
    at(tx + 95, hop + 44, FR_HUB0 + (hubPh & 3));
    at(tx, hop, FR_CAB);
    at(tx, hop, FR_BOX0 + boxFrame);

    if (pileH)
        at(PIT_X - camX, 181 - pileH, FR_PILE);
    if (carOn)
    {
        /* Skip the half that the truck covers: the console can only show
         * 34 sprite tiles on a line. */
        sprAttr = carPal;
        if (d < 2 || d > 92)
            at(carX - camX, 132, FR_CAR_A);
        if (d < -30 || d > 60)
            at(carX - camX, 132, FR_CAR_B);
        sprAttr = 0;
    }
    drawKids();
}
