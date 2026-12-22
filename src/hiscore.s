
m_hiscore:
        lda #0
        sta SHV+$1a
        sta SHV+$15
        sta SHS+24
        clc
        jsr M_41c9
        lda #<G_345f
        ldx #>G_345f
        jsr toG
        lda #<G_3499
        ldx #>G_3499
        jsr toG
        php
        jsr clear
        lda #0
        sta SHV+$21
        lda #<G_32df
        ldx #>G_32df
        jsr toG
        plp
        bcs :+
        jmp @show
:
        jsr hsmsg
        ; name entry: up/down = letter, right = next, left = back, fire = done
        ldx #9
        lda #0
:       sta SB+$3d7,x
        sta NAME,x
        dex
        bpl :-
        sta NPOS
        jsr rel
        lda #1
        sta NAME
@loop:  ldx NPOS
        lda FRAME
        and #16
        bne :+
        lda #$fe
        bne :++
:       lda NAME,x
:       sta SB+$3d7,x
        jsr wait8
        ldx NPOS
        lda NAME,x
        sta SB+$3d7,x
        lda JOYP
        lsr
        bcs @nu
        inc NAME,x
        lda NAME,x
        cmp #27
        bne :+
        lda #$30
        sta NAME,x
:       cmp #$3a
        bne @loop
        lda #0
        sta NAME,x
        beq @loop
@nu:    lsr
        bcs @nd
        dec NAME,x
        lda NAME,x
        cmp #$ff
        bne :+
        lda #$39
        sta NAME,x
:       cmp #$2f
        bne @loop
        lda #26
        sta NAME,x
        bne @loop
@nd:    lsr
        bcs @nl
        cpx #0
        beq @loop
        lda #0
        sta NAME,x
        sta SB+$3d7,x
        dec NPOS
        jmp @loop
@nl:    lsr
        bcs @nr
        cpx #9
        beq @loop
        lda NAME,x
        sta NAME+1,x
        inc NPOS
        jmp @loop
@nr:    lsr
        bcc :+
        jmp @loop
:
        lda #<G_33c6
        ldx #>G_33c6
        jsr toG
@show:  jsr rel
@w:     lda JOYP
        and #$10
        bne @w
        jsr clear
        rts
rel:    lda JOYP
        and #$10
        beq rel
        rts
wait8:  lda FRAME
        clc
        adc #7
        sta NW
:       lda FRAME
        cmp NW
        bne :-
        rts
NAME=$1de0
NPOS=$1dec
NW=$1ded
