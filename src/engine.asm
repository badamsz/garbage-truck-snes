;; Sprite list writer and vblank transfers.
;; Variables are defined in game.c (bank $7E, so DB = $7E reaches them).
.include "hdr.asm"

.RAMSECTION ".engine_bss" BANK $7e SLOT 2
oamHi   dsb 512         ; one byte of size/x8 bits per 4-byte OAM slot
tmpX    dw
tmpY    dw
.ENDS

.SECTION ".engine_text" SUPERFREE
.ACCU 16
.INDEX 16
.16bit

; void sprDraw(u16 frame)
; Adds one picture at (sprX, sprY) to the sprite list; sprAttr is added to
; each piece's attributes (used to choose a palette).
sprDraw:
    php
    rep #$30
    phb
    phx
    phy
    pea $7e7e
    plb
    plb
    lda 10,s
    asl a
    tax
    lda.l sprFrames,x
    tax
    ldy.w oamIdx
@piece:
    lda.l sprData,x
    cmp.w #$8000
    beq @done
    cpy.w #512
    bcs @done
    adc.w sprX              ; carry is clear here
    sta.w tmpX
    clc
    adc.w #32
    cmp.w #288
    bcs @skip               ; off screen sideways
    lda.l sprData+2,x
    adc.w sprY
    sta.w tmpY
    clc
    adc.w #31
    cmp.w #255
    bcs @skip               ; off screen up or down
    lda.l sprData+4,x
    adc.w sprAttr
    sta.w oamMemory+2,y
    sep #$20
    lda.w tmpX
    sta.w oamMemory,y
    lda.w tmpY
    dea                     ; hardware shows sprites one line low
    sta.w oamMemory+1,y
    lda.w tmpX+1
    and.b #1
    ora.l sprData+6,x
    sta.w oamHi,y
    rep #$20
    iny
    iny
    iny
    iny
@skip:
    txa
    clc
    adc.w #8
    tax
    clc
    bra @piece
@done:
    sty.w oamIdx
    ply
    plx
    plb
    plp
    rtl

; void sprEnd(void)
; Hides unused slots, packs the high table, and rewinds for the next frame.
sprEnd:
    php
    rep #$30
    phb
    phx
    phy
    pea $7e7e
    plb
    plb
    ldx.w oamIdx
    lda.w #$F000            ; y = 240
-   cpx.w #512
    bcs +
    sta.w oamMemory,x
    stz.w oamHi,x
    inx
    inx
    inx
    inx
    bra -
+   stz.w oamIdx
    ldx.w #0
    ldy.w #0
    sep #$20
-   lda.w oamHi+12,x
    asl a
    asl a
    ora.w oamHi+8,x
    asl a
    asl a
    ora.w oamHi+4,x
    asl a
    asl a
    ora.w oamHi,x
    sta.w oamMemory+512,y
    rep #$20
    txa
    clc
    adc.w #16
    tax
    sep #$20
    iny
    cpy.w #32
    bne -
    ply
    plx
    plb
    plp
    rtl

; Copies one 32-tile street column. A = source offset in bg1_map, X = VRAM address.
colCopy:
    sta.l $4302
    txa
    sta.l $2116
    lda.w #64
    sta.l $4305
    lda.w #$1801
    sta.l $4300
    sep #$20
    lda.b #$81              ; step down a column
    sta.l $2115
    lda.b #:bg1_map
    sta.l $4304
    lda.b #1
    sta.l $420B
    rep #$20
    rts

; void loadColumn(u16 srcOffset, u16 vram) - forced blank only
loadColumn:
    php
    rep #$30
    phx
    lda 9,s
    tax
    lda 7,s
    clc
    adc.w #bg1_map
    jsr colCopy
    plx
    plp
    rtl

; Vblank handler. Called with 16-bit registers and DB = $7E.
vblankTransfer:
    lda.w vbReady
    bne +
    rtl                     ; the frame is not finished: change nothing
+   stz.w vbReady
    lda.w boxPend
    beq @nobox
    stz.w boxPend
    lda.w boxOffset
    clc
    adc.w #box_pic
    sta.l $4302
    lda.w #0
    sta.l $2116
    lda.w #4096
    sta.l $4305
    lda.w #$1801
    sta.l $4300
    sep #$20
    lda.b #$80
    sta.l $2115
    lda.b #:box_pic
    sta.l $4304
    lda.b #1
    sta.l $420B
    rep #$20
@nobox:
    ldx.w colVramR
    beq +
    stz.w colVramR
    lda.w colSrcR
    clc
    adc.w #bg1_map
    jsr colCopy
+   ldx.w colVramL
    beq +
    stz.w colVramL
    lda.w colSrcL
    clc
    adc.w #bg1_map
    jsr colCopy
+   sep #$20
    lda.w camX
    sta.l $210D
    lda.w camX+1
    sta.l $210D
    lda.w skyX
    sta.l $210F
    lda.w skyX+1
    sta.l $210F
    lda.w logoY
    sta.l $2112
    lda.w logoY+1
    sta.l $2112
    lda.w bright
    sta.l $2100
    rep #$20
    rtl

.ENDS
