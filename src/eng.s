; Giana Sisters 7800 engine - replaces VIC-II / SID / CIA with MARIA / POKEY / RIOT
.setcpu "6502"
.include "game.inc"
.import __RCODE_LOAD__,__RCODE_RUN__
BACKGRND=$20
P0C1=$21
WSYNC=$24
MSTAT=$28
DPPH=$2C
DPPL=$30
CHBASE=$34
OFFSET=$38
CTRL=$3C
INPT0=$08
INPT1=$09
INPT4=$0C
SWCHA=$280
SWCHB=$282
CTLSWB=$283
POKEY=$450
SHV=$1b00
SHS=$1b40
SB=$5C00          ; screen buffer
FB=SB+200         ; field base
CHR=$5400
MAP=$4000
MASTER=$6200
DLB=$6800
MTAB=$1a00
FROWS=20
REB=240            ; rebase distance: 6 rows
; --- arrays
RN=$1900
RSTART=$1920
REND=$1940
RMASK=$1960
P41=$1980
DIRTY=$19a0
DLEN=$19c0
NEED=$19e0
PRE=$1b80
M41=$1b60           ; palette mask of the 41st column
DELP=$1ba0          ; the first run of the row is off screen and must be deleted
DLL0=$1800
DLL1=$1880
DLLB=$1e00
; zero page - engine tick
.segment "ZEROPAGE"
.org $70
CURB:   .res 1
BUSY:   .res 1
PHASE:  .res 1
DIVC:   .res 1
FRAME:  .res 1
READY:  .res 1
BB:     .res 1      ; back buffer 0/1
SHIFT:  .res 1
SCR:    .res 2
SPLIT:  .res 1      ; number of text rows: 2,5,25
FINE:   .res 1
XOF:    .res 1
XOC:    .res 1
XV:     .res 1
XCHG:   .res 1
MP:     .res 2
DP:     .res 2
ROW:    .res 1
TMP:    .res 1
TMP2:   .res 1
K:      .res 1
W:      .res 1
SCP:    .res 2
SPX:    .res 1
SPP:    .res 1
SPI:    .res 1
SPD:    .res 1
SPZ:    .res 1
SLOT:   .res 1
SPH:    .res 1
SPL:    .res 1
BBIT:   .res 1
COLS:   .res 1
.org $ba
FA:     .res 1
FBK:    .res 1
MA:     .res 2
MC:     .res 2
MT:     .res 1
MU:     .res 1
LASTF:  .res 2      ; last XOF per buffer
LASTC:  .res 2
CBG:    .res 1
C22:    .res 1
C23:    .res 1
CG:     .res 1
CE1:    .res 1
CE2:    .res 1
K3LV:   .res 1
E1C:    .res 1
E2C:    .res 1
E1U:    .res 1
E2U:    .res 1
SFXQ:   .res 1
TXTP:   .res 1
PAUSED: .res 1
PPREV:  .res 1
DLLM:   .res 2
CTL1:   .res 1
AN0:    .res 2
AN1:    .res 1
RRROW:  .res 1
ZS0:    .res 1
ZS1:    .res 1
ZS2:    .res 1
ZS3:    .res 1
ZS4:    .res 1
ZS5:    .res 1
FSV:    .res 1
STPT:   .res 2
S0:     .res 1
S1:     .res 1
S2:     .res 1
S3:     .res 1
S4:     .res 1
S5:     .res 1
BGV:    .res 1
FPT:    .res 2
FPT2:   .res 2
DEBT:   .res 1
PREF:   .res 1      ; 1 = some row has a pre list
DIRF:   .res 1      ; 1 = some row may be dirty
SCF:    .res 1      ; 1 = this picture follows a coarse scroll
DROW:   .res 1      ; last dirty row rebuilt
DELF:   .res 1      ; 1 = some row has DELP set
XRET:   .res 2
ROTP:   .res 1      ; the game asked to rotate rows 2-4 by one character
REBP:   .res 1      ; the screen buffer must be moved back when the next picture is shown
ROTR:   .res 1      ; ... and the picture waiting to be shown needs it
PH:     .res 1      ; sprite chunk of the previous row
PL:     .res 1
WORK:   .res 1      ; 1 = the NMI worker is running
BLK:    .res 1      ; 1 = show the blank list until the next finished buffer
.reloc

.segment "ENG"
; ------------------------------------------------------------ NMI
nmi:    pha
        txa
        pha
        tya
        pha
        cld
        ldx PHASE
        inc PHASE
        txa
        beq @p0
        dex
        beq @p1
        jmp vbl
@p0:    lda BGV
        sta WSYNC
        sta BACKGRND
        lda #$43
        bne @w
@p1:    lda #$40
@w:     sta WSYNC
        sta CTRL
nmix:   pla
        tay
        pla
        tax
        pla
irq:    rti

vbl:    lda #0
        sta WSYNC
        sta BACKGRND
        sta PHASE
        inc FRAME
        lda READY
        bne @flip
        lda BLK
        beq @nos1
        lda #>DLLB
        sta DPPH
        lda #<DLLB
        sta DPPL
@nos1:  jmp @nos
@flip:  ldx BB              ; just-drawn buffer becomes visible
        lda dllhi,x
        sta DPPH
        lda dlllo,x
        sta DPPL
        lda BB
        eor #1
        sta BB
        lda ROTR            ; the lists point at the live screen: rotate it exactly when the
        beq :+              ; list with the matching fine scroll becomes visible
        jsr rotate
:       lda REBP
        beq :+
        jsr rebcopy
:       lda #0
        sta ROTR
        sta READY
        sta BLK
        ; palettes
        lda CBG
        sta BGV
        lda C22
        sta $21
        sta $25
        sta $2D
        sta $31
        ldx C23
        stx $22
        stx $26
        stx $2E
        stx $32
        ldy K3LV
        bne @k3
        lda coltab+10
        sta $29
        lda CE2
        sta $2A
        lda coltab+2
        sta $2B
        jmp @k4
@k3:    sta $29
        stx $2A
        lda coltab+3
        sta $2B
@k4:    lda CG
        sta $3A
        lda CE1
        sta $3E
@nos:
        ; ---- 50Hz divider (NTSC): skip logic+music on every 6th frame
        dec DIVC
        bpl @dv
        lda #DIVN
        sta DIVC
        lda DEBT            ; use the spare frame to recover a lost tick
        beq :+
        lda BUSY
        bne :+
        dec DEBT
        bpl @go
:       jmp nmix
@dv:    ; music
        lda CURB
        pha
        lda #2
        sta CURB
        sta $8000
        jsr snd_tick
        pla
        sta CURB
        sta $8000
        lda BUSY
        beq @go
        lda WORK            ; the worker below is late: it owes one more tick
        beq :+
        lda DEBT
        cmp #4
        bcs :+
        inc DEBT
:       jmp nmix
        ; worker: may last longer than one frame. Later NMIs interrupt it and only play music, flip
        ; buffers and count DEBT, so a late picture is dropped but never a step of the game.
@go:    inc BUSY
        inc WORK
        lda CURB
        pha
        lda #0
        sta CURB
        sta $8000
        jsr tick
        jsr render
@owed:  lda REBP            ; the screen buffer is about to move: wait
        bne @done
        lda DEBT
        beq @done
        dec DEBT
        jsr tick
        jmp @owed
@done:  pla
        sta CURB
        sta $8000
        dec WORK
        dec BUSY
        jmp nmix
rotate: ldy SB+80
        lda SB+120
        pha
        lda SB+160
        pha
        ldx #0
:       .repeat 3,I
        lda SB+81+I*40,x
        sta SB+80+I*40,x
        .endrepeat
        inx
        cpx #39
        bne :-
        sty SB+80+39
        pla
        sta SB+160+39
        pla
        sta SB+120+39
        rts
rebcopy:                    ; top half first: the beam is coming
        lda #0
        sta REBP
        ldx #39
:       .repeat 10,I
        lda FB+I*40+REB,x
        sta FB+I*40,x
        .endrepeat
        dex
        bpl :-
        ldx #39
:       .repeat 10,I
        lda FB+I*40+400+REB,x
        sta FB+I*40+400,x
        .endrepeat
        dex
        bpl :-
        rts
rotq:   inc ROTP            ; replaces the loop of the game at $1003
        jmp G_102e

tick:   jsr readjoy
        lda SHV+$1a
        and #1
        beq :+
        jmp logic
:       sta DEBT
tick0:  rts

; ------------------------------------------------------------ game logic, C64 raster order
logic:  lda G_20            ; level 0: the main program is between the title and the game
        beq tick0
        lda G_154b
        bne lgB
        lda G_0431
        cmp #$ff
        beq lgB
        jsr G_181a
        jsr spark
        jsr G_16a7
        jsr G_181a
        jsr spark
        jsr G_199d
        ldx G_0454
        lda G_9b50,x
        beq :+
        jsr markd
:       jmp lgB
spark:  ldx G_0450
        lda G_9b38,x
        beq :+
        jsr G_17ca
        jmp markd
:       rts
lgB:    clc
        lda G_0408
        adc #1
        and #3
        sta G_0408
        lda G_0469
        sec
        sbc G_0404
        and #7
        sta G_0468
        lda G_0404
        sta G_0469
        jsr G_20b5
        lda G_154b
        bne lgC
        lda G_0431
        bmi lgC
        lda G_046d
        bne lgC
        lda G_151b          ; title: only the scroller. The invisible Giana would fall and die
        beq :+              ; (no joy here: it would eat the button press the main program waits for)
        jsr G_0e79
        jmp lgC
:       jsr G_1cd8
        jsr G_9df4
        jsr G_19e5
        lda G_046d
        bne lgC
        jsr G_1d35
        jsr joy
        jsr G_1106
        jsr G_0e79
        jsr G_1046
lgC:    lda G_14
        cmp #$ff
        bne lgD
        lda G_151b
        cmp #$80
        bne :+
        inc G_21
:       jsr scroll
lgD:    jsr G_2162
        .repeat 17,I
        lda G_05f4+I
        sta SHV+I
        .endrepeat
        lda G_14
        bne @sk
        jsr G_14e7
        lda G_154b
        bne @r
        jmp anim
@sk:    lda #0
        sta G_14
@r:     rts

; ------------------------------------------------------------ coarse scroll: move the window, not the data
scroll: lda #$fe
        sta G_14
        inc G_21
        inc SHIFT
        inc SCR
        bne :+
        inc SCR+1
:       ; W = new right column
        lda SHIFT
        clc
        adc #39
        sta W
        ldx SHIFT           ; new column
        ldy G_21
        .repeat FROWS,I
        lda MAP+I*256,y
        sta FB+39+I*40,x
        .endrepeat
        lda SHIFT           ; position of a run that starts in the lost column
        asl
        asl
        sec
        sbc #4
        sta FPT2
        clc
        adc #4
        sta FPT2+1
        lda #>MAP
        sta MA+1
        lda #0
        sta MA
        ldx #1
        stx SCF
        ldx #5
@r:     ; trim left
        lda RN,x
        beq @nt
        lda maslo,x
        sta MP
        lda mashi,x
        sta MP+1
        lda DELP,x
        beq :+
        jsr trimdel
        lda RN,x
        beq @nt0
:       ldy #4
        lda FPT2
        cmp (MP),y
        bne @nt0
        dey                 ; the first run loses its left cell
        lda (MP),y
        and #$1f
        cmp #$1f
        bcc @trim
        sta DELP,x          ; it has only one: leave it off screen, render will delete it
        sta DELF
        bcs @nt0
@trim:  lda (MP),y          ; width-1 -> (field+1), carry is clear
        adc #1
        sta (MP),y
        ldy #0
        lda (MP),y
        adc #1
        sta (MP),y
        bcc :+
        ldy #2
        lda (MP),y
        adc #0
        sta (MP),y
:       ldy #4
        lda FPT2+1
        sta (MP),y
        lda RN,x
        cmp #5
        bne :+
        inc RSTART,x
:       lda NEED,x
        ora #$c0
        sta NEED,x
@nt0:
@nt:    lda M41,x           ; the 41st column enters the window
        cmp #$ff
        beq @blank
        sta K
        ldy RN,x            ; fast path: the last run grows by one cell, same palette
        beq @slow
        lda W
        clc
        sbc REND,x
        bne @slow           ; not contiguous
        lda W
        sec
        sbc RSTART,x
        cmp #32
        bcs @slow
        lda K
        and RMASK,x
        cmp RMASK,x
        bne @slow
        dey
        dey
        lda (MP),y
        sbc #1
        sta (MP),y
        lda W
        sta REND,x
        lda NEED,x
        ora #$c0
        sta NEED,x
        bne @blank
@slow:  lda K
        jsr addcell
@blank: ; 41st column
        ldy G_21
        iny
        lda (MA),y
        tay
        lda MTAB,y
        cmp M41,x
        beq @same           ; (if it is visible, the row is already marked)
        sta M41,x
        cmp #$ff
        beq :+
        tay
        lda mpal,y
:       sta P41,x
        lda NEED,x
        ora #$c0
        sta NEED,x
@same:  inc MA+1
        inx
        cpx #25
        beq :+
        jmp @r
:       ldx SHIFT           ; erase the cell that left the window
        lda #0
        sta FB-1,x
        cpx #REB
        bcc :+
        jmp rebase
:       rts

trimdel:                    ; the first run of row X had one cell: delete it
        lda #0
        sta DELP,x
        lda #3
        sta NEED,x
        lda RN,x
        sec
        sbc #5
        sta RN,x
        beq @rt
        sta TMP2
        ldy #5
        lda MP
        sta SPP
        ldy #0
@m:     tya
        clc
        adc #5
        tay
        lda (MP),y
        pha
        tya
        sec
        sbc #5
        tay
        pla
        sta (MP),y
        iny
        cpy TMP2
        bne @m
@rt:    rts

; add cell with palette mask A at world column W to row X
addcell:
        sta K
        ldy RN,x
        beq @new
        lda maslo,x
        sta MP
        lda mashi,x
        sta MP+1
        lda W
        sec
        sbc REND,x
        cmp #4
        bcs @new
        lda W
        sec
        sbc RSTART,x
        cmp #32
        bcs @new
        sta TMP
        lda K
        and RMASK,x
        beq @new
        sta RMASK,x
        dey
        dey
        sty TMP2
        tay
        lda TMP
        eor #$1f
        ora mpal,y
        ldy TMP2
        sta (MP),y
        lda W
        sta REND,x
        lda NEED,x
        ora #$c0
        sta NEED,x
        rts
@new:   ldy RN,x
        cpy #55
        bcs @full
        lda maslo,x
        sta MP
        lda mashi,x
        sta MP+1
        lda rowlo,x
        clc
        adc W
        sta (MP),y
        iny
        lda #$60
        sta (MP),y
        iny
        lda rowhi,x
        adc #0
        pha
        lda W               ; W is 8 bits: it wraps in the last screen of a level
        cmp SHIFT
        pla
        bcs :+
        adc #1
:       sta (MP),y
        iny
        sty TMP
        ldy K
        lda mpal,y
        ora #$1f
        ldy TMP
        sta (MP),y
        iny
        lda W
        asl
        asl
        sta (MP),y
        iny
        tya
        sta RN,x
        lda K
        sta RMASK,x
        lda W
        sta RSTART,x
        sta REND,x
        lda #3
        sta NEED,x
@full:  rts

; rebuild run list of field row X from the live screen
scanrow:
        lda #0
        sta RN,x
        sta DIRTY,x
        sta DELP,x
        lda #3
        sta NEED,x
        lda rowlo,x
        clc
        adc SHIFT
        sta SCP
        lda rowhi,x
        adc #0
        sta SCP+1
        lda SHIFT
        sta W
        ldy #0
@l:     lda (SCP),y
        tax
        lda MTAB,x
        cmp #$ff
        beq @n
        sty COLS
        ldx ROW
        jsr addcell
        ; fast extension of this run
        ldy COLS
        lda RMASK,x
        sta K
@f:     iny
        cpy #40
        bcs @e
        lda (SCP),y
        tax
        lda MTAB,x
        and K
        beq @brk
        cpx #0
        beq @brk
        sta K
        inc W
        ldx ROW
        lda W
        sec
        sbc RSTART,x
        cmp #31
        bcc @f
        iny                 ; run is full
        jsr endrun
        inc W
        cpy #40
        bcc @l
        rts
@brk:   jsr endrun
        inc W
        jmp @l
@e:     jmp endrun
@n:     iny
        inc W
        cpy #40
        bcc @l
        ldx ROW
        rts
endrun: ; close run: REND=W, width, mask
        sty COLS
        ldx ROW
        lda W
        sta REND,x
        sec
        sbc RSTART,x
        eor #$1f
        ldy K
        ora mpal,y
        pha
        tya
        sta RMASK,x
        ldy RN,x
        dey
        dey
        pla
        sta (MP),y
        ldy COLS
        rts

; full rescan of the field and 41st column
rescan: ldx #5
@l:     stx ROW
        jsr scanrow
        ldx ROW
        jsr col41
        inx
        cpx #25
        bne @l
        rts
col41:  lda #0
        sta MA
        txa
        clc
        adc #>MAP-5
        sta MA+1
        ldy G_21
        iny
        lda (MA),y
        tay
        lda MTAB,y
        sta M41,x
        cmp #$ff
        beq :+
        tay
        lda mpal,y
:       sta P41,x
        rts

; the window reached the end of the buffer (only the endless title scroller gets here): move the lists
; 6 rows back now, and the characters themselves (rebcopy) when the new lists become visible
rebase: inc REBP
        ldx #5
@r:     lda maslo,x
        sta MP
        lda mashi,x
        sta MP+1
        ldy #0
@l:     tya
        cmp RN,x
        bcs @e
        lda (MP),y
        sec
        sbc #REB
        sta (MP),y
        iny
        iny
        lda (MP),y
        sbc #0
        sta (MP),y
        iny
        iny
        lda (MP),y
        sec
        sbc #<(REB*4)
        sta (MP),y
        iny
        bne @l
@e:     lda RSTART,x
        sec
        sbc #REB
        sta RSTART,x
        lda REND,x
        sec
        sbc #REB
        sta REND,x
        lda #3
        sta NEED,x
        inx
        cpx #25
        bne @r
wreset: lda #0
        sta SHIFT
        lda #<SB
        sta SCR
        lda #>SB
        sta SCR+1
        rts

; game marks the block at (0e) dirty (was: compute colour RAM pointer)
markd:  sty S4
        lda G_0e
        sta G_10
        sec
        sbc SCR
        sta TMP
        lda G_0f
        sbc SCR+1
        cmp #5
        bcs @x
        lsr
        ror TMP
        lsr
        ror TMP
        lsr
        ror TMP
        ldy TMP             ; offset/8
        cpy #125
        bcs @x
        lda div5,y
        tay
        lda #1
        sta DIRTY,y
        sta DIRTY+1,y
        sta DIRTY+2,y
        sta DIRF
@x:     clc
        lda G_0f
        adc #$70            ; colour writes land in ROM space = ignored
        sta G_11
        ldy S4
        rts
; block colour test (was: lda (10),y / and #0f / cmp #08 / beq / cmp #0f)
blkcol: ldy #0
        lda (G_0e),y
        tay
        lda G_coltbl,y
        ldy #0
        and #$0f
        rts

; ------------------------------------------------------------ character animation
.segment "G0"               ; lives in a hole of bank 0 (only called by logic)
anim:   dec G_9d32
        bpl @go
        lda #7
        sta G_9d32
        rts
@go:    ldx G_9d32
        lda x8,x
        tay
        lda G_060d,y
        sec
        sbc #1
        sta G_060d,y
        bpl anim
        lda an_per,x
        sta G_060d,y
        lda G_060e,y
        sec
        sbc #1
        bpl :+
        lda an_cnt,x
:       sta G_060e,y
        sta TMP
        lda an_src_lo,x     ; src = base + frame*len
        sta AN0
        lda an_src_hi,x
        sta AN0+1
        ldy TMP
        beq @c0
@m:     lda AN0
        clc
        adc an_len,x
        sta AN0
        bcc :+
        inc AN0+1
:       dey
        bne @m
@c0:    lda an_len,x
        sta AN1
        lda an_code,x
        tax
        ldy #0
@c:     .repeat 8,I
        lda (AN0),y
        sta CHR+(7-I)*256,x
        iny
        .endrepeat
        inx
        cpy AN1
        bne @c
        .repeat 8,I
        lda CHR+I*256+$47
        sta CHR+I*256+$f2
        .endrepeat
        rts

; ------------------------------------------------------------ input
.segment "ENG"
joy:    lda JOYEN
        cmp #$60
        bne :+
        rts
:       jmp G_9f77           ; JOYP is refreshed by the NMI only
readjoy:
        lda SWCHA
        ; 7 R 6 L 5 D 4 U  ->  C64 0 U 1 D 2 L 3 R
        ldx #$ff
        asl
        bcs :+
        ldx #$f7
:       stx TMP
        ldx #$ff
        asl
        bcs :+
        ldx #$fb
:       pha
        txa
        and TMP
        sta TMP
        pla
        ldx #$ff
        asl
        bcs :+
        ldx #$fd
:       pha
        txa
        and TMP
        sta TMP
        pla
        asl
        bcs :+
        lda TMP
        and #$fe
        sta TMP
:       ; buttons
        ldy #$ff
        bit INPT0           ; right button = special weapon (C64: SPACE)
        bpl :+
        ldy #$ef
        bit INPT1
        bpl @nof
        bmi @fire
:       bit INPT1
        bmi @fire
        bit INPT4
        bmi @nof
@fire:  lda TMP
        and #$ef
        sta TMP
@nof:   sty KEYS
        lda TMP
        sta JOYP
        lda SWCHB
        lsr
        bcs :+
        jmp cold
:       lsr
        lda #$ff
        bcs :+
        lda #$f7            ; SELECT = two players
:       sta KEY1
        lda SWCHB
        and #8
        cmp PPREV
        beq @np
        sta PPREV
        cmp #0
        bne @np
        lda PAUSED
        eor #$ff
        sta PAUSED
@np:    lda #$ff
        bit PAUSED
        bpl :+
        lda #$7f
:       sta KEYP
        rts

; sprite/sprite collision register emulation (bank 0, called by the game)
.segment "G0"
;: enemies 4-7 and bullet 3
coll:   ldy #0
        lda SHV+$15
        lsr
        bcc @done
        ldx #14
@l:     lda SHV+$15
        and bitx2,x
        beq @n
        jsr dist0
        bcs :+
        tya
        ora bitx2,x
        ora #1
        tay
:       cpx #8
        bcc @n
        lda SHV+$15
        and #8
        beq @n
        jsr dist3
        bcs @n
        tya
        ora bitx2,x
        ora #8
        tay
@n:     dex
        dex
        cpx #6
        bcs @l
@done:  tya
        rts
dist0:  lda SHV,x
        sec
        sbc SHV
        sta TMP
        lda SHV+$10
        and bitx2,x
        beq :+
        lda #1
:       sta TMP2
        lda SHV+$10
        and #1
        eor #$ff            ; -(msb)-1
        adc TMP2
        bcs @pos
@pos:   sta TMP2
        lda SHV+1,x
        sec
        sbc SHV+1
        jmp dchk
dist3:  lda SHV,x
        sec
        sbc SHV+6
        sta TMP
        lda SHV+$10
        and bitx2,x
        beq :+
        lda #1
:       sta TMP2
        lda SHV+$10
        and #8
        beq :+
        lda #1
:       eor #$ff
        adc TMP2
        sta TMP2
        lda SHV+1,x
        sec
        sbc SHV+7
dchk:   bcs :+
        eor #$ff
        adc #1
:       cmp #16
        bcs @far
        lda TMP2
        beq @p
        cmp #$ff
        bne @far
        lda TMP
        eor #$ff
        cmp #17
        rts
@p:     lda TMP
        cmp #18
        rts
@far:   sec
        rts

; ------------------------------------------------------------ rendering
.segment "ENG"
render: lda SPLIT
        cmp #25
        bne :+
        lda #0
        sta XOF
        sta XOC
        jmp @x
:       lda G_0404
        jsr fx
        sta FINE
        lda SHIFT
        asl
        asl
        eor #$ff
        sec
        adc FINE
        sta XOF
        lda G_0405
        jsr fx
        sta XOC
        lda ROTP
        sta ROTR
        lda #0
        sta ROTP
        ; at most one row is rebuilt per picture, so that the work is spread out
        lda SCF
        beq @nsc
        dec SCF             ; the scroll itself was expensive: nothing else now
        jmp @x
@nsc:   lda DELF
        beq @ndl
        ldx #24
:       lda DELP,x
        bne @del
        dex
        cpx #5
        bcs :-
        lda #0
        sta DELF
        beq @ndl
@del:   lda maslo,x
        sta MP
        lda mashi,x
        sta MP+1
        jsr trimdel
@ndl:   lda DIRF
        beq @slow
        ldy #20             ; take turns, or a row that is marked all the time starves the rest
        ldx DROW
        bne @d
        ldx #25
@d:     dex
        cpx #5
        bcs :+
        ldx #24
:       lda DIRTY,x
        bne @dscan
        dey
        bne @d
        lda #0
        sta DIRF
@slow:  lda DEBT            ; nothing dirty: slow background refresh, if there is time
        bne @x
        lda FRAME
        and #7
        bne @x
        ldx RRROW
        inx
        cpx #25
        bcs :+
        cpx #5
        bcs :++
:       ldx #5
:       stx RRROW
        bne @scan
@dscan: stx DROW
@scan:  stx ROW
        jsr scanrow
@x:     ldx BB
        lda dbit,x
        sta BBIT
        jsr setbuf
        ldx BB
        lda DLLM,x
        cmp SPLIT
        beq :+
        jsr mkdll
:       ; colours
        ldx SHV+$21
        jsr ct
        sta CBG
        ldx SHV+$22
        jsr ct
        sta C22
        ldx SHV+$23
        jsr ct
        sta C23
        ldx #7
        lda SHV+$15
        lsr
        bcc :+
        ldx SHV+$27
:       jsr ct
        sta CG
        lda #0
        sta E1U
        sta E2U
        lda SPLIT
        cmp #5
        bne :+
        lda #5
        sta E1C
        inc E1U
        tax
        lda coltab,x
        sta CE1
:       ; clear pre lists
        lda PREF
        beq @np
        lda #0
        sta PREF
        ldx #24
:       sta PRE,x
        dex
        bpl :-
@np:    lda SHV+$1b
        and SHV+$15
        and #$f8
        beq @nb
        inc PREF
        ldx #7
@bs:    lda bitn,x
        and SHV+$1b
        and SHV+$15
        beq :+
        stx SLOT
        lda #0
        sta SPH
        jsr slotspr
        ldx SLOT
:       dex
        cpx #3
        bcs @bs
@nb:    ; background rows
        ldy BB
        lda #0
        sta XV
        sta XCHG
        ldx #0
        ldy #2
        jsr rows
        ldy BB
        lda XOC
        sta XV
        eor LASTC,y
        sta XCHG
        lda XOC
        sta LASTC,y
        ldy #5
        jsr rows
        ldy BB
        lda XOF
        sta XV
        eor LASTF,y
        sta XCHG
        lda XOF
        sta LASTF,y
        ldy #25
        jsr rows
        ; front sprites
        ldx #7
@fs:    lda bitn,x
        and SHV+$15
        beq :+
        lda bitn,x
        and SHV+$1b
        bne :+
        stx SLOT
        lda #1
        sta SPH
        jsr slotspr
        ldx SLOT
:       dex
        cpx #3
        bcs @fs
        lda SHV+$15
        lsr
        bcc @ng
        jsr giana
@ng:    inc READY
        rts
fx:     and #7
        sec
        sbc #7
        cmp #$80
        ror
        rts
ct:     txa
        and #15
        tax
        lda coltab,x
        rts
; sprite slot X: position, palette, image -> draw.  SPH=0 pre list, 1 front list
slotspr:
        lda G_0605,x
        sta SPI
        lda SHV+$27,x
        and #15
        cmp #7
        beq @g
        cmp #2
        beq @g2
        ldy E1U
        beq @e1
        cmp E1C
        beq @p7
        ldy K3LV
        bne @p7
        ldy E2U
        beq @e2
        cmp E2C
        beq @p2
        bne @p7
@e2:    sta E2C
        inc E2U
        tay
        lda coltab,y
        sta CE2
@p2:    lda #$40
        bne @pp
@e1:    sta E1C
        inc E1U
        tay
        lda coltab,y
        sta CE1
@p7:    lda #$e0
        bne @pp
@g2:
@g:     lda #$c0
@pp:    ora #$1d
        sta SPP
        txa
        asl
        tay
        lda SHV+$10
        and bitn,x
        jsr sprpos
        bcs @no
        jmp sprite
@no:    rts
; A=msb flag, Y=slot*2 -> SPX, SPZ (row), SPD (line in row). C=1 hidden
sprpos: beq :+
        lda #1
:       sta TMP2
        lda SHV,y
        sec
        sbc #31
        sta TMP
        lda TMP2
        sbc #0
        cmp #$80
        ror
        lda TMP
        ror
        sta SPX
        cmp #160
        bcc :+
        cmp #244
        bcc @hid
:       lda SHV+1,y
        sec
        sbc #50
        bcc @hid
        cmp #200
        bcs @hid
        pha
        and #7
        sta SPD
        pla
        lsr
        lsr
        lsr
        sta SPZ
        clc
        rts
@hid:   sec
        rts

giana:  ldy #0
        lda SHV+$10
        and #1
        jsr sprpos
        bcs @no
        lda #1
        sta SPH
        lda G_0605
        tay
        cmp #$60
        bcs @no
        cmp #$58
        bcs @norm
        ldx PUNKV
        cpx #3
        beq @norm
        iny
        iny
        sty SPI
        lda #$dd
        sta SPP
        pha
        jsr sprite
        pla
        lda G_0605
        sec
        sbc #$30
        jmp @b
@norm:  sty SPI
        lda #$dd
        sta SPP
        jsr sprite
        ldy G_0605
        iny
        tya
@b:     sta SPI
        lda #$bd
        sta SPP
        jmp sprite
@no:    rts

; build display list list for back buffer X
mkdll:  lda SPLIT
        sta DLLM,x
        lda dlllo,x
        sta MP
        lda dllhi,x
        sta MP+1
        ldy #0
.if PALTV                   ; 25 more blank lines on top
        lda #$0f
        jsr @blank
        lda #$08
        jsr @blank
.endif
        lda #$0f            ; 16 + 4 blank lines
        jsr @blank
        lda #$83
        jsr @blank
        ldx #0
@r:     cpx SPLIT
        bne :+
        lda #$81            ; 2-line gap with mode switch
        jsr @blank
:       lda #$27
        sta (MP),y
        iny
        lda BB
        bne @b1
        lda dl0hi,x
        sta (MP),y
        iny
        lda dl0lo,x
        jmp @c
@b1:    lda dl1hi,x
        sta (MP),y
        iny
        lda dl1lo,x
@c:     sta (MP),y
        iny
        inx
        cpx #25
        bne @r
        cpx SPLIT
        bne :+
        lda #$81
        jsr @blank
:       lda #$8f
        jsr @blank
        lda #$0f
        jsr @blank
        lda #$0f
        jsr @blank
        lda #$0f
        jsr @blank
        lda #$0f
@blank: sta (MP),y
        iny
        lda #>blankdl
        sta (MP),y
        iny
        lda #<blankdl
        sta (MP),y
        iny
        rts
blankdl: .byte 0,0

; ------------------------------------------------------------ services for the main program
blank:  inc BUSY
        lda #0
        sta READY
        sta ROTP
        sta ROTR
        sta REBP
        inc BLK
        lda SPLIT           ; (0 = booting, no NMI yet)
        beq @x
        lda FRAME           ; wait until the picture is really hidden
:       cmp FRAME
        beq :-
@x:     rts
; clear screen -> text mode
clear:  jsr blank
        lda #0
        tay
:       sta SB,y
        sta SB+$100,y
        sta SB+$200,y
        sta SB+$300,y
        sta SB+$400,y
        iny
        bne :-
        jsr wreset
        lda #25
        sta SPLIT
        lda #$c0
        sta TXTP
        ldx #0
        ldy #25
        jsr textrows
        dec BUSY
        ldy #0
        tya
        rts
; rows X..Y-1 as 40-column text
textrows:
        sty MT
@l:     lda maslo,x
        sta MA
        lda mashi,x
        sta MA+1
        ldy #0
        lda rowlo,x
        sta (MA),y
        ldy #5
        clc
        adc #20
        sta (MA),y
        ldy #2
        lda rowhi,x
        sta (MA),y
        ldy #7
        adc #0
        sta (MA),y
        lda #$60
        ldy #1
        sta (MA),y
        ldy #6
        sta (MA),y
        lda TXTP
        ora #12
        ldy #3
        sta (MA),y
        ldy #8
        sta (MA),y
        ldy #4
        lda #0
        sta (MA),y
        ldy #9
        lda #80
        sta (MA),y
        lda #10
        sta RN,x
        cpx #2
        bcc :+
        cpx #5
        bcs :+
        iny                 ; rows 2-4 wrap around: column 0 again after column 39
        lda rowlo,x
        sta (MA),y
        iny
        lda #$60
        sta (MA),y
        iny
        lda rowhi,x
        sta (MA),y
        iny
        lda TXTP
        ora #31
        sta (MA),y
        iny
        lda #160
        sta (MA),y
        lda #15
        sta RN,x
:       lda #$ff
        sta P41,x
        lda #0
        sta DIRTY,x
        sta DELP,x
        lda #3
        sta NEED,x
        inx
        cpx MT
        beq :+
        jmp @l
:       rts

; draw level window (was $0d28)
draw:   jsr blank
        lda #7
        sta G_0404
        sta G_0469
        jsr wreset
        ldx G_0456
        lda G_9fd0,x
        sta G_21
        lda #<FB
        sta MA
        lda #>FB
        sta MA+1
        lda #0
        sta MC
        lda #>MAP
        sta MC+1
        ldx #FROWS
@r:     lda #39
        sta MT
        lda G_21
        sta MU
@c:     ldy MU
        lda (MC),y
        ldy MT
        sta (MA),y
        dec MU
        dec MT
        bpl @c
        inc MC+1
        lda MA
        clc
        adc #40
        sta MA
        bcc :+
        inc MA+1
:       dex
        bne @r
        jsr modeset
        dec BUSY
        jmp G_0daf
modeset:
        lda G_151b
        beq @game
        lda #5
        sta SPLIT
        lda #$e0
        sta TXTP
        ldx #0
        ldy #5
        jsr textrows
        jmp rescan
@game:  lda #2
        sta SPLIT
        lda #$c0
        sta TXTP
        ldx #0
        ldy #2
        jsr textrows
        lda #$a0            ; clouds
        sta TXTP
        ldx #2
        ldy #5
        jsr textrows
        lda G_1e
        beq :+
        lda #0
        sta RN+2
        sta RN+3
        sta RN+4
:       jmp rescan

; swap window with columns 0-39 of the map (bonus rooms, was $1fb0)
swapr:  jsr blank
        lda #$ff
        sta G_0431
        lda SCR
        clc
        adc #200
        sta MA
        lda SCR+1
        adc #0
        sta MA+1
        lda #0
        sta MC
        lda #>MAP
        sta MC+1
        ldx #FROWS
@r:     ldy #39
@c:     lda (MA),y
        pha
        lda (MC),y
        sta (MA),y
        pla
        sta (MC),y
        dey
        bpl @c
        inc MC+1
        lda MA
        clc
        adc #40
        sta MA
        bcc :+
        inc MA+1
:       dex
        bne @r
        jsr modeset
        lda #0
        sta G_0431
        dec BUSY
        rts

; punk <-> normal Giana sprite set
punk:   lda PUNKV
        eor #1
        sta PUNKV
        rts

; print string: Y=row X=col, C=1 ptr in 04/05, C=0 string number A (was $9881)
print:  stx FA
        bcs @p
        asl
        tax
        lda G_9bd2,x
        sta G_04
        lda G_9bd3,x
        sta G_05
@p:     lda rowlo,y
        clc
        adc FA
        sta G_06
        lda rowhi,y
        adc #0
        sta G_07
        ldy #0
@l:     lda (G_04),y
        cmp #$ff
        beq @x
        sta (G_06),y
        iny
        bne @l
@x:     rts

; print BCD bytes: Y=row, A=col, X=count-1, (02)=src, most significant last in memory
pbcd:   sta FA
        lda rowlo,y
        clc
        adc FA
        sta G_04
        lda rowhi,y
        adc #0
        sta G_05
        txa
        tay
        ldx #0
@l:     lda (G_02),y
        sty FA
        pha
        lsr
        lsr
        lsr
        lsr
        ora #$30
        jsr @p
        pla
        and #15
        ora #$30
        jsr @p
        ldy FA
        dey
        bpl @l
        rts
@p:     pha
        txa
        tay
        pla
        sta (G_04),y
        inx
        rts

; level loader: unpack map, install charset and palette masks
load:   inc BUSY
        lda CURB
        pha
        lda #1
        sta CURB
        sta $8000
        jsr L_9936
        lda #3
        sta CURB
        sta $8000
        jsr c_loadset
        pla
        sta CURB
        sta $8000
        lda SPLIT
        cmp #25
        beq :+
        jsr modeset
:       dec BUSY
        rts

f_41c3: lda #<M_41c3
        ldx #>M_41c3
        jmp farm
f_41c9: php                 ; A,C are parameters
        inc BUSY
        sta FSV
        lda CURB
        pha
        lda #2
        sta CURB
        sta $8000
        pla
        sta FBK
        lda FSV
        plp
        jsr M_41c9
        lda FBK
        sta CURB
        sta $8000
        dec BUSY
        rts
farmx:  lda FBK
        sta CURB
        sta $8000
        rts
farm:   sta FPT             ; main program only (never from the NMI)
        stx FPT+1
        lda CURB
        sta FBK
        lda #2
        sta CURB
        sta $8000
        jsr @j
        jmp farmx
@j:     jmp (FPT)
f_41c6: sta SFXQ
        rts
hsmsg:  ldx #15
:       lda ntxt,x
        sta SB+$3c7,x
        dex
        bpl :-
        rts
ntxt:   .byte $05,$0e,$14,$05,$12,0,$19,$0f,$15,$12,0,$0e,$01,$0d,$05,0
hiscore:
        lda #<m_hiscore
        ldx #>m_hiscore
        jmp farm
; calls from bank 2 into bank 0 routines
toG:    sta FPT
        stx FPT+1
        lda #0
        sta CURB
        sta $8000
        jsr @j
        lda #2
        sta CURB
        sta $8000
        rts
@j:     jmp (FPT)

cold:   sei
        cld
        lda #$07
        sta $01             ; INPTCTRL: lock into 7800 mode
        lda #$7f
        sta CTRL
        ldx #$ff
        txs
        lda #3
        sta CURB
        sta $8000
        jmp c_boot
; ------------------------------------------------------------ tables
dlllo:  .byte <DLL0,<DLL1
dllhi:  .byte >DLL0,>DLL1
dbit:   .byte 1,2
bitn:   .byte 1,2,4,8,16,32,64,128
bitx2:  .byte 1,1,2,2,4,4,8,8,16,16,32,32,64,64,128,128
x8:     .byte 0,8,16,24,32,40,48,56
rowlo:  .repeat 25,I
        .byte <(SB+I*40)
        .endrepeat
rowhi:  .repeat 25,I
        .byte >(SB+I*40)
        .endrepeat
maslo:  .repeat 25,I
        .byte <(MASTER+I*60)
        .endrepeat
mashi:  .repeat 25,I
        .byte >(MASTER+I*60)
        .endrepeat
xltop:  .repeat 11,I
        ldy #(10-I)*5+4
        lda (MP),y
        clc
        adc XV
        sta (DP),y
        .endrepeat
        jmp (XRET)
xlent:  .repeat 51,I
        .byte (10-(I/5))*9
        .endrepeat
div5:   .repeat 125,I
        .byte I/5
        .endrepeat
mpal:   .repeat 65,I        ; mask -> palette<<5
        .if I & 1
        .byte 0
        .elseif I & 2
        .byte $20
        .elseif I & 4
        .byte $40
        .elseif I & 8
        .byte $60
        .elseif I & 16
        .byte $80
        .elseif I & 32
        .byte $a0
        .else
        .byte $c0
        .endif
        .endrepeat
coltab: .include "colors.inc"
an_per: .byte 2,2,3,1,1,2,1
an_cnt: .byte 7,5,3,3,5,3,5
an_len: .byte 32,48,24,24,32,48,8
an_code: .byte $a6,$46,$d0,$e7,$72,$ec,$f7
an_src_lo: .byte <AN_0,<AN_1,<AN_2,<AN_3,<AN_4,<AN_5,<AN_6
an_src_hi: .byte >AN_0,>AN_1,>AN_2,>AN_3,>AN_4,>AN_5,>AN_6

.segment "VEC"
        .byte $FF,$F7       ; region / start page
        .word nmi,cold,irq

; ============================================================ hot code, runs from cartridge RAM
; (copied there by c_boot). setbuf patches the operands with the addresses of the back buffer.
.segment "RCODE"
dl0lo:  .repeat 25,I
        .byte <(DLB+I*96)
        .endrepeat
dl0hi:  .repeat 25,I
        .byte >(DLB+I*96)
        .endrepeat
dl1lo:  .repeat 25,I
        .byte <(DLB+2400+I*96)
        .endrepeat
dl1hi:  .repeat 25,I
        .byte >(DLB+2400+I*96)
        .endrepeat
SPF0:   .res 25,1           ; per buffer: the row has sprites to remove
SPF1:   .res 25,1
LPRE0:  .res 25,0           ; per buffer: size of the pre list
LPRE1:  .res 25,0
BLEN:   .res 25,0           ; size of the list without sprites
.assert >dl0lo = >(BLEN+24), error, "buffer tables must share a page"
setbuf: ldx #0
        ldy BB
        beq :+
        ldx #50
:       txa
        clc
        adc #<dl0lo
        sta pA1+1
        sta pA2+1
        sta pA3+1
        sta pA4+1
        sta pA5+1
        adc #25
        sta pB1+1
        sta pB2+1
        sta pB3+1
        sta pB4+1
        sta pB5+1
        txa
        lsr
        adc #<SPF0
        sta pC1+1
        sta pC2+1
        sta pC3+1
        sta pC4+1
        sta pC5+1
        adc #50
        sta pD1+1
        sta pD2+1
        ldx #$41            ; NEED bits: 0/1 = copy the row to buffer 0/1, 6/7 = only its ends changed
        lda BB
        beq :+
        ldx #$82
:       stx pE1+1
        txa
        eor #$ff
        sta pE2+1
        sta pE3+1
        txa
        and #$c0
        sta pF1+1
        rts

; process rows X..Y-1
rows:   sty S4
rwr:    lda NEED,x
pE1:    and #1
        ora PRE,x
pD1:    ora LPRE0,x
        beq :+
pF1:    cmp #$40
        beq rwpat
        jmp rwfull
:       lda XCHG
        bne rwx
pC1:    lda SPF0,x
        beq rwq             ; the list is already right
pA1:    lda dl0lo,x
        sta DP
pB1:    lda dl0hi,x
        sta DP+1
rwt:    ldy BLEN,x          ; cut the old sprites off
        iny
        lda #0
        sta (DP),y
pC2:    sta SPF0,x
rwq:    lda BLEN,x
        sta DLEN,x
rwnxt:  inx
        cpx S4
        bne rwr
        rts
        ; only the horizontal position changed
rwx:
pA2:    lda dl0lo,x
        sta DP
pB2:    lda dl0hi,x
        sta DP+1
        ldy RN,x
        beq rc41
        lda #<rc41
        sta XRET
        lda #>rc41
        sta XRET+1
        lda maslo,x
        sta MP
        lda mashi,x
        sta MP+1
rwxu:   lda xlent-5,y       ; unrolled: 5 bytes per run, highest first
        clc
        adc #<xltop
        sta FPT2
        lda #>xltop
        adc #0
        sta FPT2+1
        jmp (FPT2)
rc41:   lda P41,x
        cmp #$ff
        beq pC3
        lda RN,x
        clc
        adc #4
        tay
        lda FINE
        clc
        adc #$a0
        sta (DP),y
pC3:    lda SPF0,x
        bne rwt
        beq rwq
        ; scrolled by one cell: only the first run and the width of the last one changed
rwpat:
pE3:    lda #1
        and NEED,x
        sta NEED,x
pA5:    lda dl0lo,x
        sta DP
pB5:    lda dl0hi,x
        sta DP+1
        lda maslo,x
        sta MP
        lda mashi,x
        sta MP+1
        ldy RN,x
        beq rwf41
        lda #<rwp41
        sta XRET
        lda #>rwp41
        sta XRET+1
        ldy #0
        lda (MP),y
        sta (DP),y
        ldy #2
        lda (MP),y
        sta (DP),y
        iny
        lda (MP),y
        sta (DP),y
        ldy RN,x
        dey
        dey
        lda (MP),y
        sta (DP),y
        iny
        iny
        jmp rwxu
rwp41:  ldy RN,x
        jmp rwf41
        ; the row changed: copy its master list
rwfull:
pE2:    lda #1
        and NEED,x
        sta NEED,x
        lda PRE,x
pD2:    sta LPRE0,x
        clc
pA3:    adc dl0lo,x
        sta DP
pB3:    lda dl0hi,x
        adc #0
        sta DP+1
        lda maslo,x
        sta MP
        lda mashi,x
        sta MP+1
        ldy RN,x
        sty TMP
        beq rwf41
        ldy #0
rwcp:   .repeat 4
        lda (MP),y
        sta (DP),y
        iny
        .endrepeat
        lda (MP),y
        clc
        adc XV
        sta (DP),y
        iny
        cpy TMP
        bcc rwcp
rwf41:  lda P41,x
        cmp #$ff
        beq rwfe
        pha
        lda G_21
        clc
        adc #1
        sta (DP),y
        iny
        lda #$60
        sta (DP),y
        iny
        txa
        clc
        adc #>MAP-5
        sta (DP),y
        iny
        pla
        ora #$1f
        sta (DP),y
        iny
        lda FINE
        clc
        adc #$a0
        sta (DP),y
        iny
rwfe:   tya                 ; DP is already past the pre list here
        sta BLEN,x
        clc
        adc PRE,x
        sta DLEN,x
        iny
        lda #0
        sta (DP),y
pC4:    sta SPF0,x
        jmp rwnxt

; draw image SPI at SPX, row SPZ, line SPD, palette+width SPP: 3 chunks over up to 4 rows
sprite: lda SPD
        sec
        sbc #8
        sta S2              ; page offset of the part that falls in the next row
        lda #0
        sta PH
        ldy SPI
        ldx SPZ
        lda chhi0,y
        sta S0
        lda chlo0,y
        sta S1
        jsr srow
        ldy SPI
        lda chhi1,y
        sta S0
        lda chlo1,y
        sta S1
        jsr srow
        ldy SPI
        lda chhi2,y
        sta S0
        lda chlo2,y
        sta S1
        jsr srow
        lda #0
        sta S0
srow:   lda S0
        ora PH
        beq @r
        cpx #25
        bcs @r
        cpx SPLIT
        bcc @r
        lda SPH
        beq @pre
        ldy DLEN,x
        cpy #87
        bcc pA4
@r:     jmp snext
@pre:   ldy PRE,x
        cpy #17
        bcs @r
pA4:    lda dl0lo,x
        sta DP
pB4:    lda dl0hi,x
        sta DP+1
        lda PH
        beq @cur
        lda PL
        sta (DP),y
        iny
        lda SPP
        sta (DP),y
        iny
        lda PH
        clc
        adc S2
        sta (DP),y
        iny
        lda SPX
        sta (DP),y
        iny
@cur:   lda S0
        beq @end
        lda S1
        sta (DP),y
        iny
        lda SPP
        sta (DP),y
        iny
        lda S0
        clc
        adc SPD
        sta (DP),y
        iny
        lda SPX
        sta (DP),y
        iny
@end:   tya
        ldy SPH
        beq srpre
        sta DLEN,x
        tay
        iny
        lda #0
        sta (DP),y
        lda #1
pC5:    sta SPF0,x
        bne snext
srpre:  sta PRE,x
snext:  inx
        lda S1
        sta PL
        lda SPD
        beq :+
        lda S0
:       sta PH
        rts

; ============================================================ bank 3: boot and character sets
.segment "CBANK"
c_boot: lda #0
        tax
:       sta $1800,x
        sta $1900,x
        sta $1a00,x
        sta $1b00,x
        sta $1c00,x
        sta $1d00,x
        sta $1e00,x
        sta $1f00,x
        sta $2200,x
        sta $2300,x
        sta $2400,x
        sta $2500,x
        sta $2600,x
        sta $2700,x
        inx
        bne :-
        ldx #$40
:       sta 0,x
        inx
        bne :-
        ; cart RAM
        sta MA
        lda #$40
        sta MA+1
        ldy #0
        ldx #$40
        tya
:       sta (MA),y
        iny
        bne :-
        inc MA+1
        dex
        bne :-
        ldx #0              ; code that runs from cartridge RAM
:       .repeat 5,I
        lda __RCODE_LOAD__+I*256,x
        sta __RCODE_RUN__+I*256,x
        .endrepeat
        inx
        bne :-
        lda #3
        sta CURB
        ldx #dllbe-dllb-1
:       lda dllb,x
        sta DLLB,x
        dex
        bpl :-
        ; initial values of variables that lived inside the C64 code
        ldx #0
:       lda init26,x
        sta $2600,x
        lda init26+$100,x
        sta $2700,x
        lda init1c,x
        sta $1c00,x
        lda init1d,x
        sta $1d00,x
        inx
        bne :-
        lda #$ff
        sta $27a9
        lda #$ad
        sta JOYEN
        lda #$ff
        sta SFXQ
        sta KEYS
        sta KEYP
        sta KEY1
        sta JOYP
        sta DLLM
        sta DLLM+1
        ; RIOT: two button mode
        lda #$14
        sta CTLSWB
        lda #0
        sta SWCHB
        sta $281
        lda SWCHB
        and #8
        sta PPREV
        ; POKEY
        lda #0
        sta POKEY+15
        lda #3
        sta POKEY+15
        lda #$50
        sta POKEY+8
        ; MARIA
        lda #>CHR
        sta CHBASE
        lda #0
        sta OFFSET
        lda coltab+1
        sta $35
        lda coltab+3
        sta $36
        lda coltab+6
        sta $37
        lda coltab
        sta $23
        lda coltab+2
        sta $27
        sta $3B
        sta $3F
        lda coltab+5
        sta $2F
        lda coltab+7
        sta $33
        lda coltab+10
        sta $39
        sta $3D
        lda #7
        sta G_0404
        lda #1
        jsr c_set
        jsr clear
        jmp boot2
.segment "ENG"
boot2:  lda #0              ; build both buffers
        sta CURB
        sta $8000
        jsr render
        inc BB
        lda #0
        sta READY
        jsr render
        lda #0
        sta BB
        lda #0
        sta READY
        lda #<DLL1
        sta DPPL
        lda #>DLL1
        sta DPPH
:       bit MSTAT
        bpl :-
:       bit MSTAT
        bmi :-
:       bit MSTAT
        bpl :-
        lda #0
        sta PHASE
        lda #$40
        sta CTRL
        jmp G_081b
.segment "CBANK"
c_loadset:
        ldx G_20
        lda k3tab,x
        sta K3LV
        lda settab,x
c_set:  asl
        tax
        lda setptr,x
        sta MA
        lda setptr+1,x
        sta MA+1
        lda #0
        sta MC
        tay
        lda #>CHR
        sta MC+1
        ldx #8
@p:     lda (MA),y
        sta (MC),y
        iny
        bne @p
        inc MA+1
        inc MC+1
        dex
        bne @p
@m:     lda (MA),y
        sta MTAB,y
        iny
        bne @m
        rts
.macro bz v
        .byte v,>blankdl,<blankdl
.endmacro
dllb:
.if PALTV
        bz $0f
        bz $08
.endif
        bz $0f
        bz $83
        bz $81
        .repeat 12
        bz $0f
        .endrepeat
        bz $07
        bz $8f
        bz $0f
        bz $0f
        bz $0f
        bz $0f
dllbe:
setptr: .word set0,set1,set2,set3
k3tab:  .res 41,0
settab: .res 41,0            ; (level tables, init values and glyph sets are filled in by tool/build.py)
init26: .res $200,0        ; filled in by tool/build.py
init1c: .res $100,0        ; filled in by tool/build.py
init1d: .res $100,0        ; filled in by tool/build.py
.align 256
set0:   .res $900,0        ; filled in by tool/build.py
set1:   .res $900,0        ; filled in by tool/build.py
set2:   .res $900,0        ; filled in by tool/build.py
set3:   .res $900,0        ; filled in by tool/build.py

; ============================================================ bank 2 upper half: sound + high scores
.segment "MBANK"
.include "sound.s"
.include "hiscore.s"
