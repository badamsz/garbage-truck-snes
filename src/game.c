/* Garbage truck game logic.
 *
 * The truck always faces right. Right drives, left backs up with a beep.
 * Nothing here can be lost: every state moves on with any big button. */
#include "game.h"

#define TRUCK_Y 124
#define TRUCK_MIN 20
#define TRUCK_MAX (PIT_X + 92)
#define CAM_MAX (WORLD_W - 256)

#define NEAR 48         /* "close enough" distance to a bin, either side */
#define V_BACK -18      /* speeds are in 1/16 pixel per frame */
#define MENU_HOLD 90    /* hold Start this long to leave a round */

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
#define SPILL 5         /* gravity of trash that stays on the ground */

/* How each street drives, for one, two and three stars of difficulty.
 * Order: spring (wet), summer, fall, winter (icy), night.
 * Grip is in eighths of a speed step per frame: 16 stops a truck at full
 * speed in about 15 frames, 4 takes four times as long. */
static const u8 brakeTab[15] = {13, 16, 14, 9, 16, 10, 16, 13, 6, 16, 7, 14, 10, 4, 14};
static const u8 accelTab[15] = {8, 8, 8, 6, 8, 7, 8, 8, 5, 8, 7, 8, 8, 4, 8};
static const u8 gustTab[3] = {3, 6, 9};
static const u8 reachTab[3] = {NEAR, 18, 9};    /* how well lined up a grab must be */
static const u8 grabVTab[3] = {99, 12, 5};      /* and how slow */
static const u8 slowTab[3] = {14, 22, 30};      /* top speed beside a full bin */

/* Per truck: side loader, front loader, rear loader. */
static const s16 reachXTab[3] = {75, LOAD_X, -26};  /* where a bin must be, from the truck's left edge */
static const s16 leadTab[3] = {56, 40, 80};         /* truck's place on the screen */
static const s16 stopTab[3] = {134, 182, 134};      /* where a car waits while it works */
static const s16 liftX[NLIFT] = LIFT_X;             /* dumpster on the turning arm */
static const s16 liftY[NLIFT] = LIFT_Y;
#define POSE_LIFT 5     /* first arm picture, after the five of the tipping box */
#define POSE_OUT 5      /* side loader: its grabber is not folded on the truck */

/* shared with engine.asm */
s16 sprX, sprY;
u16 sprAttr, oamIdx;
u16 vbReady, boxPend, boxPose, frmBase, colVramR, colSrcR, colVramL, colSrcL;
u16 palPend, palOffset, mapOff, mapBank, layers, menuOn;
s16 camX, skyX, overX, overY;
u16 bright;

u16 state, frame;
u16 street, color, diff;    /* the three menu choices */
u16 truck;              /* TRUCK_SIDE, TRUCK_FRONT or TRUCK_REAR */
s16 reachX, camLead;
u16 menuRow, fadeTo, tune;
u16 brakeQ, accelQ, brakeAcc, accelAcc;
s16 vMax, vSlow, gustMax, gustV;
u16 gustT, skidT, startT;
u16 raining;            /* the overlay layer is showing weather */
u16 lined;              /* a grab right now would work */
u16 knockT, knocks, knockRight, stars;
s16 wx, wy;             /* weather drift */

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

/* tipping floor: the loader and the trash, positions of their top left corners */
#define NTRASH 12
s16 ldX, ldY, ldV, ldSub;   /* ldSub: 1/16 pixels left over */
s16 trX[NTRASH], trY[NTRASH];
u16 trOn[NTRASH];           /* 1 on the floor, 2.. falling, 0 gone */
u16 trLeft, floorT, floorEnd;
u16 floorQuiet;             /* frames since anything useful happened */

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
    if (carOn)
        return;     /* a car needs the room (sprites per line) */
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
        {
            if (pGrav[i] == SPILL)
            {   /* spilled trash lies where it lands */
                pVX[i] = 0;
                pVY[i] = 0;
                pGrav[i] = 0;
            }
            else
                pLife[i] = 0;
        }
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
    camX = truckX - camLead;
    if (camX < 0)
        camX = 0;
    if (camX > CAM_MAX)
        camX = CAM_MAX;
    skyX = camX >> 3;
}

/* The overlay layer repeats every 256 pixels, so scrolling it gives endless
 * rain, leaves or snow without using any sprites. */
static void weatherUpdate(void)
{
    if (!raining)
        return;
    if (street == STREET_SPRING)
    {
        wx += 2;
        wy -= 5;
    }
    else if (street == STREET_FALL)
    {
        if (frame & 1)
            wy--;
        wx--;
        wx -= gustV >> 1;
    }
    else
    {
        if (frame & 1)
            wy--;
        if ((frame & 3) == 0)
            wx++;
    }
    overX = camX + wx;
    overY = wy;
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
    street = STREET_SUMMER;
    color = 0;
    diff = 0;
    truck = TRUCK_SIDE;
    menuRow = 0;
    fadeTo = ST_MENU;
    menuOn = 0;
    tune = 99;
    boxPend = 0;
    palPend = 0;
    layers = 0x13;
    sprAttr = 0;
    oamIdx = 0;
    vbReady = 0;
    colVramR = 0;
    colVramL = 0;
    held = 0;
    down = 0;
}

static void floorStart(void)
{
    u16 i, n;
    n = 4 + binCount;
    trLeft = n;
    for (i = 0; i < NTRASH; i++)
    {
        trOn[i] = (i < n);
        trX[i] = 80 + (i >> 2) * 14 + (i & 3) * 30;     /* rows of four, each row a lane */
        if (i > 3 && i < 8)
            trX[i] -= 4;
        trY[i] = 128 + (i >> 2) * 30 + (rnd() & 7);
    }
    ldX = 8;
    ldY = 100;      /* in line with the first lane */
    ldV = 0;
    ldSub = 0;
    floorT = 0;
    floorQuiet = 0;
    floorEnd = 0;
}

static void partyStart(void)
{
    partyT = 0;
    pileH = trLeft ? pileMax : 0;   /* what was not pushed is still there */
    rounds++;
    stars = 3;
    if (knocks)
        stars--;
    if (knocks > 3)
        stars--;
    tune = 99;
    musicParty();
    sfx(SFX_YAY);
    starBurst(truckX + 56, 110);
}

void gameReset(u16 to)
{
    u16 i;
    s16 c;
    seed = 0xACE1 + frame;
    if (seed == 0)
        seed = 1;
    reachX = reachXTab[truck];
    camLead = leadTab[truck];
    truckX = (to == ST_PARTY) ? TRUCK_MAX : TRUCK_MIN;
    truckV = 0;
    truckSub = 0;
    i = diff + (diff << 2) + street;
    brakeQ = brakeTab[i];
    accelQ = accelTab[i];
    brakeAcc = 0;
    accelAcc = 0;
    vMax = (street == STREET_WINTER) ? 26 : 30;
    vSlow = slowTab[diff];
    gustMax = gustTab[diff];
    gustV = 0;
    gustT = 0;
    skidT = 0;
    startT = 0;
    lined = 0;
    knockT = 0;
    stars = 0;
    wx = 0;
    wy = 0;
    c = BIN_FIRST;
    for (i = 0; i < NBINS; i++)
    {
        binX[i] = c;
        if (diff)
            binX[i] += (s16)(rnd() & 63) - 32;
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
    if (to != ST_FLOOR && to != ST_PARTY)
    {
        knocks = 0;
        pileMax = 0;
        binCount = 0;
        trLeft = 0;
    }
    nearBin = -1;
    pickT = 0;
    tip = 0;
    pileH = 0;
    tipT = 0;
    partyT = 0;
    carOn = 0;
    idle = IDLE_HINT;
    boxFrame = 0;
    boxPose = truck << 4;
    boxPend = (to != ST_FLOOR);
    i = (to == ST_FLOOR) ? 3 : truck;
    frmBase = i * NFRAMES;
    loadSet(SET_TRUCK + i);
    palOffset = color << 5;
    palPend = 1;
    i = (to == ST_FLOOR) ? PLACE_HALL : street;
    loadSet(i);
    setStreetMap(i);
    layers = 0x17;
    menuOn = (to == ST_MENU);
    raining = 0;
    overX = 0;
    overY = -1;
    if (to == ST_TITLE)
        loadSet(OVER_TITLE);
    else if (to == ST_MENU)
        loadSet(OVER_MENU);
    else if (to == ST_FLOOR)
        layers = 0x13;
    else
    {
        raining = 1;
        if (street == STREET_SPRING)
            loadSet(OVER_RAIN);
        else if (street == STREET_FALL)
            loadSet(OVER_LEAVES);
        else if (street == STREET_WINTER)
            loadSet(OVER_SNOW);
        else
        {
            raining = 0;
            layers = 0x13;
        }
    }
    camPlace();
    camCol = camX >> 3;
    for (c = camCol - 8; c < camCol + 41; c++)
    {
        if (c >= 0)
            loadColumn((u16)c << 6, (c & 32) ? VR_BG1MAP + 0x400 + (c & 31) : VR_BG1MAP + (c & 31));
    }
    bright = 1;
    state = to;
    if (to == ST_FLOOR)
        floorStart();
    if (to == ST_PARTY)
    {
        partyStart();
        return;
    }
    i = (street == STREET_WINTER || street == STREET_NIGHT);
    if (tune != i)
    {
        tune = i;
        if (i)
            musicCozy();
        else
            musicStreet();
    }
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

/* Lose speed at the given grip. */
static void slowDown(u16 q)
{
    brakeAcc += q;
    while (brakeAcc >= 8)
    {
        brakeAcc -= 8;
        if (truckV > 0)
            truckV--;
        else if (truckV < 0)
            truckV++;
    }
}

/* Gain speed: +1 forward, -1 backward. */
static void speedUp(s16 dir, u16 q)
{
    accelAcc += q;
    while (accelAcc >= 8)
    {
        accelAcc -= 8;
        truckV += dir;
    }
}

static void windUpdate(void)
{
    if (street != STREET_FALL)
        return;
    gustT++;
    if (gustT == 200)
    {
        gustV = (rnd() & 1) ? gustMax : -gustMax;
        sfx(SFX_WIND);
    }
    else if (gustT == 280)
        gustV = 0;
    else if (gustT > 280)
        gustT = rnd() & 127;
}

static void truckMove(void)
{
    s16 old = truckX;
    truckSub += truckV;
    /* Wind only shoves a parked truck at the hardest setting. */
    if (truckV || diff == 2)
        truckSub += gustV;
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
        d = binX[i] - truckX - reachX;
        if (d > -NEAR && d < NEAR)
            nearBin = i;
    }
}

static void driveUpdate(void)
{
    s16 top, d;
    u16 skid;
    findNear();
    windUpdate();
    top = vMax;
    if (nearBin >= 0)
        top = vSlow;
    skid = 0;
    if (held & KEY_RIGHT)
    {
        idle = 0;
        if (truckV < 0)
            slowDown(brakeQ + 6);
        else if (truckV > top)
            slowDown(brakeQ);
        else if (truckV < top)
            speedUp(1, accelQ);
    }
    else if (held & KEY_LEFT)
    {
        idle = 0;
        if (truckV > 0)
        {
            slowDown(brakeQ + 6);
            skid = (truckV > 10);
        }
        else
        {
            if (truckV > V_BACK)
                speedUp(-1, accelQ + accelQ);
            if (beepT == 0 && truckX > TRUCK_MIN)
            {
                sfx(SFX_BEEP);
                beepT = 34;
            }
        }
    }
    else
    {
        slowDown(brakeQ);
        skid = (truckV > 18);
        if (truckV == 0 && idle < IDLE_HINT)
            idle++;
    }
    if (skid && brakeQ < 12 && skidT == 0)
    {   /* slippery: splash or spray from the wheels */
        skidT = 24;
        sfx(SFX_SKID);
        part(truckX + 112, 170, 12, -8, FR_PUFF, 16, 1, 300);
    }
    truckMove();

    if (truckV > 6)
    {
        if (chugT == 0)
        {
            sfx(SFX_CHUG);
            chugT = 16;
            if (nearBin < 0)    /* exhaust */
            {
                if (truck == TRUCK_REAR)    /* away from the helper */
                    part(truckX + 84, 112, -12, -8, FR_PUFF, 14, 0, 300);
                else
                    part(truckX - 8, 166, -4, -6, FR_PUFF, 14, 0, 300);
            }
        }
    }

    lined = 0;
    if (nearBin >= 0)
    {
        d = binX[nearBin] - truckX - reachX;
        if (d <= (s16)reachTab[diff] && d >= -(s16)reachTab[diff] && truckV <= (s16)grabVTab[diff] && truckV >= -(s16)grabVTab[diff])
            lined = 1;
    }

    if (held & KEY_START)
        startT++;
    else
        startT = 0;

    if (startT >= MENU_HOLD)
    {
        state = ST_FADE;
        fadeTo = ST_MENU;
    }
    else if (nearBin >= 0 && ((down & BTN_MAIN) || (diff == 0 && (held & BTN_MAIN))))
    {
        truckV = 0;
        gustV = 0;
        idle = 0;
        pickT = 0;
        if (lined)
            state = ST_PICK;
        else
        {
            state = ST_KNOCK;
            knockT = 0;
            knockRight = (d >= 0);
            knocks++;
        }
    }
    else if (truckX > TRUCK_MAX - 32)
    {
        state = ST_TIP;
        truckV = 0;
        tipT = 0;
        gustV = 0;
        pileMax = 14 + binCount + binCount;
    }
}

/* Choose the streamed picture: 0-4 tipping the box, then the lift arm. */
static void setPose(u16 f)
{
    if (f != boxFrame)
    {
        boxFrame = f;
        boxPose = (truck << 4) + f;
        boxPend = 1;
    }
}

static void setBox(void)
{
    u16 f;
    f = tip >> 5;
    if (f > 4)
        f = 4;
    setPose(f);
}

/* ---------------------------------------------------------------- arm */
/* Front loader: which step of the lift, 0 (down) to NLIFT - 1 (over the top). */
static u16 liftStep(void)
{
    u16 k;
    if (pickT < A_REACH)
        return 0;
    if (pickT < A_UNTIP)
        k = (pickT - A_REACH) >> 2;
    else if (pickT < A_DOWN + 6)
        k = (A_DOWN + 6 - pickT) >> 2;
    else
        return 0;
    if (k > NLIFT - 1)
        k = NLIFT - 1;
    return k;
}

#define K_HIT 20
#define K_UP 110
#define K_END 132

/* A clumsy grab: the can goes over, spills, and hops up again still full. */
static void knockUpdate(void)
{
    u16 x;
    s16 v;
    knockT++;
    x = binX[nearBin];
    if (knockT == 1)
        sfx(truck == TRUCK_REAR ? SFX_POP : SFX_WHIRR);
    if (knockT == K_HIT)
    {
        sfx(SFX_CAN);
        v = knockRight ? 10 : -10;
        part(x - 8, BIN_Y, v + v + v, -34, FR_TRASH1, 92, SPILL, 197);
        part(x - 8, BIN_Y, v + v, -44, FR_TRASH2, 92, SPILL, 199);
        part(x - 8, BIN_Y, v, -30, FR_TRASH3, 92, SPILL, 196);
    }
    if (truck == TRUCK_FRONT)
        setPose((knockT > 6 && knockT < 44) ? POSE_LIFT : 0);
    if (truck == TRUCK_SIDE)
        setPose((knockT < K_HIT + 14) ? POSE_OUT : 0);
    if (knockT == K_UP)
        sfx(SFX_POP);
    if (knockT >= K_END)
        state = ST_DRIVE;
}

static void pickUpdate(void)
{
    s16 d;
    u16 x, fr;
    d = binX[nearBin] - reachX - truckX;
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
    if (carOn && pickT == 0 && d > -66 && d < stopTab[truck])
        return;     /* let a passing car clear the truck before the arm moves */
    x = binX[nearBin];
    pickT++;
    if (truck == TRUCK_FRONT)
        setPose((pickT > 8 && pickT < A_DOWN + 14) ? POSE_LIFT + liftStep() : 0);
    if (truck == TRUCK_SIDE)
        setPose((pickT < A_END - 3) ? POSE_OUT : 0);
    if (pickT == 1 || pickT == A_REACH + 1 || pickT == A_UNTIP)
        sfx((truck == TRUCK_REAR) ? SFX_POP : SFX_WHIRR);
    if (pickT == A_REACH)
        sfx(SFX_CLUNK);
    if (pickT >= A_TIP && pickT < A_TIP + 40 && (pickT & 7) == 0)
    {
        fr = FR_TRASH0 + (((pickT >> 3) + nearBin) & 3);
        if (truck == TRUCK_SIDE)
            part(x - 10 + (rnd() & 7), BIN_TOP + 14, (s16)(rnd() & 15) - 8, 8, fr, 60, 3, 128);
        else if (truck == TRUCK_FRONT)
            part(truckX + 58 + (rnd() & 7), 96, (s16)(rnd() & 7) - 4, 8, fr, 60, 3, 126);
        else
            part(truckX - 8, 138 + (rnd() & 7), 12, -6, fr, 20, 2, 156);
        sfx(SFX_POP);
    }
    if (pickT == A_TIP + 46)
    {
        sfx(SFX_CRUNCH);
        x = truckX + 67;
        if (truck == TRUCK_REAR)
            x = truckX + 12;
        part(x - 12, 106, -12, -6, FR_PUFF, 20, 0, 300);
        part(x + 12, 106, 12, -6, FR_PUFF, 20, 0, 300);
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
        /* the forks leave room for fewer pieces at once (sprites per line) */
        if ((tipT & 7) == 0 && (truck != TRUCK_FRONT || (tipT & 8)))
        {
            part(truckX - 8, 160, -10 - (s16)(rnd() & 31), -12, FR_TRASH0 + ((tipT >> 3) % 5), 60, 3, 170 - pileH);
            sfx(SFX_POP);
        }
        if ((tipT & 7) == 4)
            pileH++;
    }
    if (tip >= TIP_MAX && pileH >= pileMax)
    {
        state = ST_FADE;
        fadeTo = ST_FLOOR;
        sfx(SFX_DING);
    }
}

static void partyUpdate(void)
{
    u16 r, s;
    s16 y;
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
        /* ribbons, not stars: the stars in the sky are the score */
        s = camX + 24 + (r & 127) + (r >> 10);
        y = 40 + ((r >> 7) & 31);
        part(s, y, -24, -32, FR_CONF0, 36, 2, 300);
        part(s, y, 24, -32, FR_CONF1, 36, 2, 300);
        part(s, y, -12, -48, FR_CONF2, 36, 2, 300);
        part(s, y, 12, -48, FR_CONF0, 36, 2, 300);
        sfx(SFX_POP);
    }
    /* A fresh press, and only once everyone has enjoyed the party. */
    if (partyT > 180)
    {
        if (down & BTN_MAIN)
        {   /* on to the next street */
            state = ST_FADE;
            fadeTo = ST_DRIVE;
            street++;
            if (street == NSTREETS)
                street = 0;
        }
        else if (down & KEY_START)
        {
            state = ST_FADE;
            fadeTo = ST_MENU;
        }
    }
    if (partyT == 50 || partyT == 75 || partyT == 100)
    {
        if (partyT < 50 + 25 * stars)
            sfx(SFX_DING);
    }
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
    gameReset(fadeTo);
}

/* ------------------------------------------------------ tipping floor */
static void at(s16 x, s16 y, u16 fr)
{
    sprX = x;
    sprY = y;
    sprDraw(fr);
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

static void floorUpdate(void)
{
    u16 i, busy, load;
    s16 b, old, vy;
    floorT++;
    floorQuiet++;
    if (held & (KEY_LEFT | KEY_UP | KEY_DOWN))
        floorQuiet = 0;
    if (floorEnd)
    {
        floorEnd++;
        if (floorEnd > 50)
        {
            state = ST_FADE;
            fadeTo = ST_PARTY;
        }
        return;
    }
    busy = 0;
    if (held & (KEY_RIGHT | BTN_MAIN))
    {
        busy = 1;
        if (ldV < 28)
            ldV += 2;
    }
    else if (held & KEY_LEFT)
    {
        busy = 1;
        if (ldV > -24)
            ldV -= 2;
        if (beepT == 0 && ldX > 0)
        {
            sfx(SFX_BEEP);
            beepT = 34;
        }
    }
    else if (ldV > 0)
        ldV -= 2;
    else if (ldV < 0)
        ldV += 2;
    vy = 0;
    if (held & KEY_UP)
        vy = -1;
    else if (held & KEY_DOWN)
        vy = 1;
    if (vy)
    {
        busy = 1;
        if (frame & 1)
            vy += vy;
        ldY += vy;
        if (ldY < 96)
            ldY = 96;
        if (ldY > 166)
            ldY = 166;
    }
    if (busy)
        idle = 0;
    else if (idle < IDLE_HINT)
        idle++;
    if (ldV > 6 && chugT == 0)
    {
        sfx(SFX_CHUG);
        chugT = 18;
    }
    old = ldX;
    ldSub += ldV;
    while (ldSub >= 16)
    {
        ldSub -= 16;
        ldX++;
    }
    while (ldSub < 0)
    {
        ldSub += 16;
        ldX--;
    }
    if (ldX < 0)
    {
        ldX = 0;
        ldV = 0;
    }
    if (ldX > PIT_EDGE - 52)
    {
        ldX = PIT_EDGE - 52;
        ldV = 0;
    }
    rollWheels(ldX - old);

    b = ldX + 50;       /* just in front of the bucket */
    load = 0;
    for (i = 0; i < NTRASH; i++)
    {
        if (trOn[i] == 0)
            continue;
        if (trOn[i] > 1)
        {   /* over the edge */
            trOn[i]++;
            trX[i]++;       /* tumbles as a smaller piece */
            trY[i] += trOn[i] >> 2;
            if (trOn[i] > 20)
            {
                trOn[i] = 0;
                trLeft--;
                if (trLeft == 0)
                {
                    sfx(SFX_YAY);
                    floorEnd = 1;
                }
            }
            continue;
        }
        vy = trY[i] - ldY;
        if (trX[i] <= b && trX[i] > ldX + 26 && vy > 18 && vy < 46 && load < 4)
        {
            trX[i] = b;
            load++;     /* four at most: sprites per line */
        }
        if (trX[i] >= PIT_EDGE - 4)
        {
            trOn[i] = 2;
            trX[i] += 12;
            floorQuiet = 0;
            sfx(SFX_DING);
            part(trX[i] + 4, trY[i] - 6, 6, -20, FR_STAR_S, 24, 2, 300);
        }
    }
    /* Nobody has to play: Start skips it, and it ends by itself. */
    if ((down & KEY_START) || floorQuiet > 900 || floorT > 5400)
    {
        state = ST_FADE;
        fadeTo = ST_PARTY;
    }
}

static void drawTrash(u16 front)
{
    u16 i, n;
    s16 x;
    n = 0;
    for (i = 0; i < NTRASH; i++)
    {
        if (trOn[i] == 0 || (trY[i] > ldY + 31) != front)
            continue;
        x = trX[i];
        if (trOn[i] == 1 && x == ldX + 50)
        {   /* they bunch up in the bucket; three are enough to see (sprites per line) */
            n++;
            if (n > 3)
                continue;
            x += (i & 3) << 1;
        }
        at(x, trY[i], (trOn[i] == 1) ? FR_HEAP0 + i % 3 : FR_TRASH0 + i % 5);
    }
}

static void drawFloor(void)
{
    u16 i;
    if ((floorT < 200 && ldV == 0) || idle >= IDLE_HINT - 120)
    {   /* show where to push */
        for (i = 0; i < NTRASH; i++)
        {
            if (trOn[i] == 1)
            {
                at(trX[i] - 34 + ((frame >> 3) & 3), trY[i] - 8, FR_ARROW);
                break;
            }
        }
    }
    drawParticles();
    drawTrash(1);
    at(ldX + 4, ldY + 29, FR_HUB0 + (hubPh & 3));
    at(ldX + 29, ldY + 29, FR_HUB0 + (hubPh & 3));
    at(ldX, ldY, FR_LOADER);
    drawTrash(0);
    at(186, 82, (floorEnd && (frame & 8)) ? FR_HELP3 : FR_HELP0_L);
}

/* --------------------------------------------------------------- menu */
static void menuUpdate(void)
{
    s16 d;
    if (down & (BTN_MAIN | KEY_START))
    {
        sfx(SFX_HORN);
        state = ST_FADE;
        fadeTo = ST_DRIVE;
        return;
    }
    if ((down & KEY_DOWN) && menuRow < 3)
    {
        menuRow++;
        sfx(SFX_POP);
    }
    else if ((down & KEY_UP) && menuRow > 0)
    {
        menuRow--;
        sfx(SFX_POP);
    }
    d = 0;
    if (down & KEY_RIGHT)
        d = 1;
    else if (down & KEY_LEFT)
        d = -1;
    if (d == 0)
        return;
    sfx(SFX_POP);
    if (menuRow == 0)
    {
        d += street;
        if (d < 0 || d >= NSTREETS)
            return;
        street = d;
        state = ST_FADE;    /* show the new street behind the menu */
        fadeTo = ST_MENU;
    }
    else if (menuRow == 1)
    {
        d += truck;
        if (d < 0 || d > TRUCK_REAR)
            return;
        truck = d;
        state = ST_FADE;    /* its pictures load with the screen off */
        fadeTo = ST_MENU;
    }
    else if (menuRow == 2)
    {
        d += color;
        if (d < 0)
            d = NCOLORS - 1;
        if (d >= NCOLORS)
            d = 0;
        color = d;
        palOffset = color << 5;
        palPend = 1;
    }
    else
    {
        d += diff;
        if (d >= 0 && d < 3)
            diff = d;
    }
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
    if (state == ST_PICK || state == ST_KNOCK)
        nx -= 2;
    carWait = 0;
    if ((state == ST_PICK || state == ST_KNOCK) && carX >= truckX + stopTab[truck] && nx < truckX + stopTab[truck] + 4)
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
    if (skidT)
        skidT--;
    if (bright < 15 && state != ST_FADE)
        bright++;

    if ((down & BTN_HORN) && state != ST_FADE)
    {
        sfx(SFX_HORN);
        honkTimer = 32;
        waveT = 120;
        if (state != ST_PICK && state != ST_KNOCK)
            part(truckX + 126, 130, 10, -14, FR_NOTE, 40, 0, 300);
    }

    if (state == ST_TITLE)
    {
        if (down & (BTN_MAIN | KEY_START))
        {
            sfx(SFX_DING);
            state = ST_FADE;
            fadeTo = ST_MENU;
        }
    }
    else if (state == ST_MENU)
        menuUpdate();
    else if (state == ST_DRIVE)
        driveUpdate();
    else if (state == ST_PICK)
        pickUpdate();
    else if (state == ST_KNOCK)
        knockUpdate();
    else if (state == ST_TIP)
        tipUpdate();
    else if (state == ST_PARTY)
        partyUpdate();
    else if (state == ST_FLOOR)
        floorUpdate();
    else
        fadeUpdate();
    carUpdate();
    partUpdate();
    camUpdate();
    weatherUpdate();
}

/* ------------------------------------------------------------ drawing */
static void drawButton(s16 x, s16 y)
{
    at(x, y, (frame & 16) ? FR_BTN1 : FR_BTN0);
}

/* The mast is stacked from the claw back to the truck, never on the same
 * lines as the claw, to keep sprite tiles per line down. */
static void drawMast(s16 x, s16 cl)
{
    s16 y;
    if (cl > CLAW_HOME)
    {
        for (y = cl - 16; y > CLAW_HOME - 16; y -= 16)
            at(x, y, FR_MAST);
    }
    else
    {
        for (y = cl + 16; y < CLAW_HOME + 8; y += 16)
            at(x, y, FR_MAST);
    }
}

static void drawKnock(s16 x, s16 tx)
{
    s16 cl;
    u16 side = knockRight;      /* mirrored pictures follow the plain ones */
    if (knockT < K_HIT)
    {
        cl = CLAW_HOME + knockT + (knockT >> 1);
        at(x, BIN_Y, FR_BIN);
        at(x + 8, BIN_Y - 9, FR_TRASH0);
    }
    else
    {
        cl = CLAW_HOME + 30 - ((knockT - K_HIT) << 1);
        if (knockT < K_HIT + 6)
            at(x, BIN_Y + 2, FR_BIN_T1 + side);
        else if (knockT < K_UP)
            at(x, BIN_Y + 9, FR_BIN_T2 + side);
        else if (knockT < K_UP + 6)
            at(x, BIN_Y - 6, FR_BIN_T1 + side);
        else
            at(x, BIN_Y - ((K_END - knockT) >> 1), FR_BIN);
    }
    if (truck == TRUCK_SIDE && cl >= CLAW_HOME)
    {
        at(tx + reachX - 16, cl, FR_CLAW);
        drawMast(tx + reachX - 8, cl);
    }
}

/* Front loader: the dumpster rides on the arm. */
static void drawLoad(s16 tx)
{
    u16 k, f;
    s16 x, y;
    k = (pickT >= A_DOWN) ? 0 : liftStep();
    x = tx + liftX[k];
    y = TRUCK_Y + liftY[k];
    f = FR_BIN;
    if (k > 8)
        f = FR_BIN_T3;
    else if (k > 6)
        f = FR_BIN_T2;
    else if (k > 3)
        f = FR_BIN_T1;
    if (pickT >= A_TIP + 12 && pickT < A_HOLD && (pickT & 4))
        y++;
    if (k == 0 && pickT < A_TIP)    /* the bag drops in as it lifts */
        at(x + 8, y - 9, FR_TRASH0);
    at(x, y, f);
}

/* Rear loader: how far the helper has carried the bin, 0 to 40. */
static u16 carry(void)
{
    if (pickT < A_REACH)
        return 0;
    if (pickT < A_UP)
        return pickT - A_REACH;
    if (pickT < A_UNTIP)
        return 40;
    if (pickT < A_DOWN)
        return A_DOWN - pickT + 4;
    return 0;
}

static void drawRearBin(s16 x)
{
    u16 c, t;
    s16 y;
    t = pickT;
    c = carry();
    x += (c >> 2) + (c >> 3);
    y = BIN_Y - c;
    if (t >= A_TIP + 12 && t < A_HOLD && (t & 4))
        y++;
    if (t >= A_UP + 6 && t < A_HOLD + 6)
        at(x, y, FR_BIN_T2_L);
    else if (t >= A_UP && t < A_UNTIP)
        at(x, y, FR_BIN_T1_L);
    else
    {
        if (t < A_UP)
            at(x + 8, y - 9, FR_TRASH0);
        at(x, y, FR_BIN);
    }
}

#define STEP_X -13      /* the helper's place on the back step */
#define STEP_Y 140

static void drawHelper(s16 tx)
{
    s16 x, y, gx;
    u16 t, c, f;
    x = tx + STEP_X;
    y = STEP_Y;
    f = FR_HELP0;
    if (state == ST_TIP || state == ST_PARTY || (state == ST_FADE && truckX >= TRUCK_MAX))
    {   /* well clear of the tipping box */
        if (truckX >= TRUCK_MAX)
        {
            x = tx + 132;
            y = 139;    /* feet above the wheels' lines (sprites per line) */
            if (state == ST_PARTY && (frame & 8))
                f = FR_HELP3;
        }
    }
    else if (state == ST_PICK && pickT)
    {
        t = pickT;
        gx = tx - 54;
        if (t < A_REACH || t >= A_DOWN)
        {
            c = t;
            if (t >= A_DOWN)
                c = (t < A_END - A_REACH) ? A_REACH : A_END - t;
            /* c: 0 on the step, 24 behind the bin */
            x = x - c - (c >> 1) - (c >> 2);
            y = STEP_Y + c + (c >> 2);
            f = FR_HELP1 + ((t >> 2) & 1) + ((t >> 2) & 1);     /* HELP1 or HELP2 */
            if (t < A_REACH)
                f++;            /* mirrored: walking left */
        }
        else
        {
            c = carry();
            x = gx + (c >> 1) + (c >> 3);
            y = 170 - (c >> 2);
            f = (c > 8) ? FR_HELP3 : FR_HELP1;
        }
    }
    else if (state == ST_KNOCK)
    {
        gx = binX[nearBin] - camX - 8;
        gx += knockRight ? -22 : 22;    /* shoves it from the near side */
        c = knockT;
        if (c > K_END - 20)
            c = K_END - c;
        if (c >= 20)
        {
            x = gx;
            y = 170;
            f = (knockT < K_HIT + 8) ? FR_HELP1 : FR_HELP3;     /* oh no! */
            if (!knockRight)
                f++;
        }
        else
        {
            x += ((gx - x) * (s16)c) / 20;
            y += c + (c >> 1);
            f = FR_HELP1 + ((c >> 2) & 1) + ((c >> 2) & 1);
        }
    }
    at(x, y, f);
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
        if (state == ST_KNOCK && i == nearBin)
        {
            drawKnock(x, tx);
            continue;
        }
        if (state == ST_PICK && i == nearBin)
        {
            t = pickT;
            if (truck == TRUCK_FRONT)
            {
                drawLoad(tx);
                continue;
            }
            if (truck == TRUCK_REAR)
            {
                drawRearBin(x);
                continue;
            }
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
            drawMast(x + 8, cl);
            continue;
        }
        if (i == nearBin && state == ST_DRIVE)
        {
            if (lined)
                drawButton(x + 32, BIN_Y + 6);
            else    /* which way to creep */
                at(x + 32 + ((frame >> 3) & 3), BIN_Y + 6, (binX[i] - truckX - reachX > 0) ? FR_ARROW : FR_ARROW_L);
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

static void drawKids(void)
{
    u16 i, f;
    s16 x, y;
    f = FR_KID0;
    y = 100;    /* feet end above the car lane (sprites per line) */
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

static void drawFrame(s16 x, s16 y, s16 w)
{
    at(x, y, FR_CORNER);
    sprAttr = 0x4000;
    at(x + w - 16, y, FR_CORNER);
    sprAttr = 0x8000;
    at(x, y + 12, FR_CORNER);
    sprAttr = 0xC000;
    at(x + w - 16, y + 12, FR_CORNER);
    sprAttr = 0;
}

static void drawMenu(void)
{
    s16 y;
    y = MENU_Y0;
    if (menuRow == 1)
        y = MENU_Y1;
    else if (menuRow == 2)
        y = MENU_Y2;
    else if (menuRow == 3)
        y = MENU_Y3;
    at(8 + ((frame >> 3) & 3), y, FR_ARROW);
    drawFrame(MENU_X + (street << 5) + (street << 3), MENU_Y0 + 2, 32);
    drawFrame(MENU_X - 6 + (truck << 6), MENU_Y1 + 2, 62);
    drawFrame(MENU_X - 6 + (diff << 6), MENU_Y3 + 2, 60);
    drawButton(112, 192);
}

static void drawStars(void)
{
    u16 i, t;
    t = 50;
    for (i = 0; i < stars; i++)
    {
        if (partyT > t)
            at(88 + (i << 5), (partyT < t + 8) ? 40 : 44, FR_STAR);
        t += 25;
    }
}

void gameDraw(void)
{
    s16 tx, hop, d;
    u16 roomy;
    if (state == ST_FLOOR || (state == ST_FADE && frmBase == 3 * NFRAMES))
    {
        sprAttr = 0;
        drawFloor();
        return;
    }
    tx = truckX - camX;
    d = carX - truckX;
    roomy = (!carOn || (state != ST_PICK && state != ST_KNOCK && truck != TRUCK_FRONT && (d < -64 || d > 136)));

    sprAttr = 0;
    if (state == ST_TITLE)
        drawButton(112, 192);
    else if (state == ST_MENU)
        drawMenu();
    else if (state != ST_FADE || bright < 15)
    {
        if (layers == 0x13 || raining)
            drawHud();
    }
    if (state == ST_TIP && tip < TIP_MAX && truckX >= TRUCK_MAX)
        drawButton(tx + 52, 84);
    if (state == ST_PARTY && partyT > 180)
        drawButton(112, 192);
    if (state == ST_DRIVE && idle >= IDLE_HINT && nearBin < 0)
        at(tx + 132 + ((frame >> 3) & 3) + ((frame >> 3) & 3), 92, FR_ARROW);
    if (state == ST_PARTY)
        drawStars();
    drawParticles();

    /* lights: honking, backing up or working */
    if (roomy && ((honkTimer & 4) || (beepT > 17) || ((state == ST_PICK || state == ST_TIP) && (frame & 16))) && (truck != TRUCK_FRONT || boxFrame < POSE_LIFT))
        at(tx + 89, TRUCK_Y - 7, FR_GLOW);
    if (roomy && ((honkTimer & 4) || (street == STREET_NIGHT && nearBin < 0)) && (state == ST_DRIVE || state == ST_TITLE))
        at(tx + 107, TRUCK_Y + 31, FR_GLOW);

    drawBins(tx);
    if (truck == TRUCK_REAR)
        drawHelper(tx);

    hop = TRUCK_Y;
    if (state == ST_PARTY && tip <= 0 && (partyT & 16))
        hop -= 2;
    at(tx + 16, hop + 44, FR_HUB0 + (hubPh & 3));
    at(tx + 95, hop + 44, FR_HUB0 + (hubPh & 3));
    if (truck == TRUCK_FRONT)
        at(tx, hop, FR_ARM0 + boxFrame);
    at(tx, hop, (boxFrame >= POSE_LIFT) ? FR_CAB_UP : FR_CAB);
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
