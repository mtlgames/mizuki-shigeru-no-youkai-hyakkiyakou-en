lorom

; Both callers have already calculated the tile buffer address in $74
; and the glyph offset in $70. Keep their DMA, timing and control logic.
org $819A96
    jsl menu_cursor_ptr
    bra menu_cursor_done
assert pc() <= $819AA4
org $819AA4
menu_cursor_done:

org $81E4C6
    jsl fmt_days_left
    bra days_left_done
assert pc() <= $81E4ED
org $81E4ED
days_left_done:

org $81E8FB
    jsl fmt_moves_left
    bra moves_left_done
assert pc() <= $81E916
org $81E916
moves_left_done:

org $84A81F
    jsl fmt_days
    bra confirm_days_done
assert pc() <= $84A82B
org $84A82B
confirm_days_done:

org $82A02F
    jsl stamp
    jmp.w bufferedNext
assert pc() <= $82A03A
org $82A0F5
bufferedNext:
    jsl advance
    jmp.w bufferedLoop
assert pc() <= $82A104
org $829DCA
bufferedLoop:

org $82A5C0
    jsl stamp
    jmp.w upload
assert pc() <= $82A5CB
org $82A686
upload:
org $82A755
    jsl advance
    jmp.w timedLoop
assert pc() <= $82A764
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

; Menu 0D (win 42: Other Yokai / Back) widened 2 tiles left (x=22->20); keep menu 0E (win 45) unchanged.
menu_cursor_ptr:
    cpy #$001A
    beq .menu0d
    lda #$9AC2
    sta $70
    lda #$0081
    sta $72
    lda [$70],y
    sta $70
    rtl
.menu0d
    lda #menu0d_pts
    sta $70
    lda #$00BD
    sta $72
    rtl
menu0d_pts:
    db 160, 176, 160, 192

; Format 2-digit number in $7F:A36A..A36B (from $84:AE95: leading $00 if <10, digits $C0..$C9).
; Preserves X, Y, P. Writes stripped digits + suffix + $FF to $7F:A36A.
fmt_days_left:
    phx
    phy
    php
    ldy #sfx_days_left
    sep #$20
    lda.l $7FA36A
    bne .go
    lda.l $7FA36B
    cmp #$C1
    bne .go
    ldy #sfx_day_left
.go
    bra fmt_append

fmt_moves_left:
    phx
    phy
    php
    ldy #sfx_left
    sep #$20
    bra fmt_append

fmt_days:
    phx
    phy
    php
    ldy #sfx_days
    sep #$20
    lda.l $7FA36A
    bne .go
    lda.l $7FA36B
    cmp #$C1
    bne .go
    ldy #sfx_day
.go
    bra fmt_append

; 8-bit A, 16-bit X/Y; Y = bank-$BD offset of $FF-terminated suffix.
fmt_append:
    phb
    phk
    plb
    ldx #$0000
    lda.l $7FA36A
    beq .ones
    sta.l $7FA36A,x
    inx
.ones
    lda.l $7FA36B
    sta.l $7FA36A,x
    inx
.copy
    lda.w $0000,y
    sta.l $7FA36A,x
    cmp #$FF
    beq .done
    inx
    iny
    bra .copy
.done
    plb
    plp
    ply
    plx
    rtl

sfx_day_left:
    db $00, $64, $61, $79, $00, $6C, $65, $66, $74, $FF  ; " day left"
sfx_days_left:
    db $00, $64, $61, $79, $73, $00, $6C, $65, $66, $74, $FF  ; " days left"
sfx_left:
    db $00, $6C, $65, $66, $74, $FF  ; " left"
sfx_day:
    db $00, $64, $61, $79, $FF  ; " day"
sfx_days:
    db $00, $64, $61, $79, $73, $FF  ; " days"
assert pc() <= $BD8200
