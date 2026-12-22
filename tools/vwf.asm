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

; Glyph fetch of both text loops: codes $E4-$E8 are ours, everything else goes on as before.
org $829FE3
    jml name_buffered
    nop
assert pc() <= $829FE8
org $829FE8
bufferedGlyph:

org $82A57E
    jml name_timed
    nop
assert pc() <= $82A583
org $82A583
timedGlyph:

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

; Codes $E4-$E7: a default player's whole name from ROM. The engine's name fields hold 4 characters, so the
; default names are one such code each (tools/insert.py writes the strings at player_names). $E8: move to the
; score column, whatever the name's width. A 16-bit; the nested print is the same call as code F8's ($82:A427).
!player_names = $BD8800         ; 4 bank-$BD pointers, then the strings
!score_column = $0034           ; 52 px: Hitotsume is 49

macro name_codes(print, loop, glyph)
    lda [$80]
    and #$00FF
    cmp #$00E4
    bcc ?glyph
    cmp #$00E8
    beq ?column
    bcs ?glyph
    sta $48
    inc $80
    lda.w $7BBA
    pha
    lda $80
    pha
    lda $82
    pha
    lda $48
    sec
    sbc #$00E4
    asl
    phx
    tax
    lda.l !player_names,x
    plx
    sta $80
    lda #$00BD
    sta $82
    jsl <print>
    pla
    sta $82
    pla
    sta $80
    pla
    sta.w $7BBA
    jml <loop>
?column:
    inc $80
    lda #!score_column
    sta.w $D818
    phx                         ; the score string is 9 cells, padded with 4px spaces; digits are 6px:
    ldx #$0000                  ; 2px more per leading space keeps the last digits in one column
?pad:
    lda.w $9E00,x
    and #$00FF
    bne ?padded
    inc.w $D818
    inc.w $D818
    inx
    cpx #$0008
    bcc ?pad
?padded:
    plx
    jml <loop>
?glyph:
    jml <glyph>
endmacro

org $BD8200
name_buffered:
    %name_codes($829DA1, bufferedLoop, bufferedGlyph)
name_timed:
    %name_codes($82A329, timedLoop, timedGlyph)
assert pc() <= $BD8400

; Intro story pages: tools/gfx.py intro_pages() points their 15 `JSL $80E4A5` map copies here. Queue the page's own
; tiles for the next VBlank (the previous page has faded out), then copy the map as before.
!intro_pages = $BF8000          ; 15 x (map address, tile address, tile bytes)
org $BD8400
intro_page:
    pha
    phx
    lda $50
    pha
    lda $52
    pha
    ldx #$0000
.find
    lda.l !intro_pages,x
    cmp $70
    beq .found
    txa
    clc
    adc #$0006
    tax
    cpx #$005A
    bcc .find
    bra .done
.found
    lda.l !intro_pages+2,x
    sta $74
    lda #$00BF
    sta $76
    lda.l !intro_pages+4,x
    sta $50
    lda #$6008                  ; tile 1 of the BG3 sheet; tile 0 stays blank
    sta $52
    jsl $808FB9
.done
    pla
    sta $52
    pla
    sta $50
    plx
    pla
    jml $80E4A5
assert pc() <= $BD8800
