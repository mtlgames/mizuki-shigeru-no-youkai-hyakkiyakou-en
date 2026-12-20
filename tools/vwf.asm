lorom

; Both callers have already calculated the tile buffer address in $74
; and the glyph offset in $70. Keep their DMA, timing and control logic.
org $82A02F
    jsl stamp
    jmp.w bufferedNext
warnpc $82A03A
org $82A0F5
bufferedNext:
    jsl advance
    jmp.w bufferedLoop
warnpc $82A104
org $829DCA
bufferedLoop:

org $82A5C0
    jsl stamp
    jmp.w upload
warnpc $82A5CB
org $82A686
upload:
org $82A755
    jsl advance
    jmp.w timedLoop
warnpc $82A764
org $82A365
timedLoop:

org $BD8000
stamp:
    lda.w $D818
    and #$0007
    clc
    adc #$00B4
    sta $72
    lda.w $D814
    asl
    asl
    asl
    asl
    pha
    jsr strip
    pla
    clc
    adc $74
    sta $74
    lda $70
    clc
    adc #$0020
    sta $70
    jsr strip
    rtl

strip:
    ; The engine clears each box first. Keep ink to the left of the
    ; cursor, including when a WRAM substitution starts in mid-tile.
    phx
    lda.w $D818
    and #$0007
    asl
    tax
    ldy #$0000
.first
    lda [$74],y
    and.l masks,x
    ora [$70],y
    sta [$74],y
    iny
    iny
    cpy #$0010
    bcc .first
    plx
    lda.w $D818
    lsr
    lsr
    lsr
    inc
    cmp.w $D814
    bcs .done
.second
    lda [$70],y
    sta [$74],y
    iny
    iny
    cpy #$0020
    bcc .second
.done
    rts
masks:
    dw $0000,$8080,$C0C0,$E0E0,$F0F0,$F8F8,$FCFC,$FEFE

advance:
    phx
    lda [$80]
    and #$00FF
    tax
    lda.l $BC8000,x
    and #$00FF
    clc
    adc.w $D818
    sta.w $D818
    plx
    inc $80
    rtl
warnpc $BD8100
