
VEH=$1dc0
VEL=$1dc3
VST=$1dc6
VGP=$1dc9
VOL=$1dcc
SFL=$1dd0
SFH=$1dd3
KFL=$1dee            ; last pitch of each voice on an 8-bit channel, and its divisor
KFH=$1df1
KDV=$1df4
snd_tick:
        lda SFXQ
        cmp #$ff
        beq :+
        ldx #$ff
        stx SFXQ
        jsr M_41c6
:       lda G_154b
        bne :+
        jsr M_41c0
:       ldx #2
@v:     ldy voff,x
        lda SHS+4,y
        and #1
        beq @rel
        cmp VGP,x
        beq @held
        sta VGP,x
        lda #1
        sta VST,x
@held:  lda VST,x
        beq @dec
        lda SHS+5,y
        lsr
        lsr
        lsr
        lsr
        tay
        lda VEL,x
        clc
        adc atkl,y
        sta VEL,x
        lda VEH,x
        adc atkh,y
        sta VEH,x
        bcc @vol
        lda #$ff
        sta VEH,x
        lda #0
        sta VST,x
        jmp @vol
@dec:   lda SHS+6,y
        and #$f0
        sta ZS2             ; sustain level
        lsr
        lsr
        lsr
        lsr
        ora ZS2
        sta ZS2
        cmp VEH,x
        bcs @vol
        lda SHS+5,y
        jsr fall
        lda VEH,x
        cmp ZS2
        bcs @vol
        lda ZS2
        sta VEH,x
        jmp @vol
@rel:   sta VGP,x
        lda SHS+6,y
        jsr fall
@vol:   ldy voff,x
        lda SHS+4,y
        and #$f0
        beq @z
        lda SHS+4,y
        and #8
        bne @z
        lda VEH,x
        lsr
        lsr
        lsr
        lsr
        tay
        lda SHS+24
        and #15
        beq @z
        sty ZS0
        ldy voff,x
        lda SHS+4,y
        ldy ZS0
        and #$90            ; noise and triangle are softer than a POKEY square wave
        beq :+
        lda voltab2,y
        sta ZS0
        ldy voff,x
        jsr flt             ; noise through the SID low-pass filter: most of its energy is removed
        beq @nf
        lsr ZS0
        lsr ZS0
        beq @nf
        lda SHS+22          ; open filter: a bit louder
        bpl @nf
        inc ZS0
@nf:    lda ZS0
        jmp @sv
:       lda voltab,y
        jmp @sv
@z:     lda #0
@sv:    sta VOL,x
        ldy voff,x
        lda SHS,y
        sta SFL,x
        lda SHS+1,y
        sta SFH,x
        cmp #2              ; a tone below 30 Hz is silence
        bcs :+
        lda SHS+4,y
        bmi :+
        lda #0
        sta VOL,x
:       dex
        bmi :+
        jmp @v
:       ; lowest audible tone gets the 16-bit channel
        lda #$ff
        sta ZS0
        sta ZS1
        ldx #2
@s:     lda VOL,x
        beq @sn
        ldy voff,x
        lda SHS+4,y
        bmi @sn
        lda SFH,x
        cmp ZS1
        bcs @sn
        sta ZS1
        stx ZS0
@sn:    dex
        bpl @s
        ldx ZS0
        bmi @nop
        jsr norm
        lda recl,y
        sta ZS2
        lda rech,y
        sta ZS3
        cpx #8
        bcc :+
        ldx #7
:       cpx #0
        beq @sd
:       asl ZS2
        rol ZS3
        dex
        bne :-
@sd:    lda ZS2
        sec
        sbc #7
        sta POKEY
        lda ZS3
        sbc #0
        sta POKEY+2
        ldx ZS0
        lda VOL,x
        ora #$a0
        sta POKEY+3
        jmp @two
@nop:   lda #0
        sta POKEY+3
@two:   lda #0
        sta POKEY+1
        lda #4
        sta ZS4             ; next POKEY register
        ldx #2
@t:     stx ZS5
        cpx ZS0
        beq @tnj
        lda VOL,x
        beq @tnj
        ldy ZS4
        cpy #8
        bcc :+
@tnj:   jmp @tn
:
        ldy voff,x
        lda SHS+4,y
        asl
        bcc :+
        lda #0              ; noise: the SID shifts its generator 16 times per wave period, POKEY once
                            ; per divider tick (a tone needs 2 ticks per period): divide by 8 more
                            ; KFH=0 marks the cached divisor as invalid: tones below 30 Hz are silent
        sta KFH,x
        jsr flt
        beq @nof
        lda SHS+22          ; filtered noise: the pitch follows the cutoff, not the oscillator
        lsr
        lsr
        lsr
        eor #$1f
        jmp @have
@nof:   jsr norm
        stx ZS1
        lda #13
        jmp @scale
:       lda SFL,x
        cmp KFL,x
        bne @new
        lda SFH,x
        cmp KFH,x
        bne @new
        lda KDV,x
        jmp @have
@new:   lda SFL,x
        sta KFL,x
        lda SFH,x
        sta KFH,x
        jsr norm
        stx ZS1
        lda #10
@scale: pha
        lda rsl,y
        sta ZS2
        pla
        sec
        sbc ZS1
        bcs :+
        lda #0
:       tax
        lda rsh,y
        cpx #0
        clc
        beq @rd
:       lsr
        ror ZS2
        dex
        bne :-
@rd:    tax
        beq @ok             ; <256
:       lsr
        ror ZS2
        tax
        bne :-
@ok:    ldy ZS4
        bcc :+              ; round to the nearest divisor
        inc ZS2
        bne :+
        dec ZS2
:       ldx ZS2
        beq :+
        dex
:       txa
        ldx ZS5
        sta KDV,x
@have:  ldy ZS4
        sta POKEY,y
        lda voff,x
        tax
        lda SHS+4,x
        ldx ZS5
        asl
        lda #$a0
        bcc :+
        lda #$80
:       ora VOL,x
        sta POKEY+1,y
        iny
        iny
        sty ZS4
        jmp @tn
@tn:    ldx ZS5
        cpx #0
        beq @fill
        ldx ZS5
        dex
        bpl @t2
@fill:  ldy ZS4
@fl:    cpy #8
        bcs @out
        lda #0
        sta POKEY+1,y
        iny
        iny
        bne @fl
@out:   rts
@t2:    jmp @t
; voice X (registers at Y) is noise routed through the filter? Z=no
flt:    lda SHS+4,y
        and #$80
        beq :+
        lda SHS+23
        and fbit,x
:       rts
fbit:   .byte 1,2,4
; normalise frequency of voice X: Y=mantissa index, X=shift count
norm:   lda SFL,x
        sta ZS2
        lda SFH,x
        ldx #0
        cmp #0
        bne @l
        ldx #8
        lda ZS2
        bne @l
        lda #$80
@l:     cmp #$80
        bcs @d
        asl ZS2
        rol
        inx
        bne @l
@d:     and #$7f
        tay
        rts
; release/decay of voice X, rate in low nibble of A (SID style 3-stage exponential)
fall:   and #15
        tay
        lda drl,y
        sta ZS3
        lda drh,y
        sta ZS4
        lda VEH,x
        cmp #$5d
        bcs @s
        lsr ZS4
        ror ZS3
        cmp #$36
        bcs @s
        lsr ZS4
        ror ZS3
@s:     lda VEL,x
        sec
        sbc ZS3
        sta VEL,x
        lda VEH,x
        sbc ZS4
        bcs :+
        lda #0
        sta VEL,x
:       sta VEH,x
        rts
voff:   .byte 0,7,14
voltab: .byte 0,1,2,2,3,4,4,5,6,6,7,8,8,9,10,10
voltab2: .byte 0,1,1,2,2,3,3,4,4,4,5,5,6,6,7,7
.include "sndtab.inc"
