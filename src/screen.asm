; screen.asm: the piano roll, the settings panel and the VBlank interrupt that feeds them.
;
; The roll is a 256x80 bitmap that wraps around the background map: columns 0-15 live in VRAM bank
; 0, 16-31 in bank 1, and tiles run down each column so a pixel's address is simply column + 2y.
; Every frame plots one more pixel of whatever each voice is really playing, at one pixel per
; semitone, and scrolls by one. The panel is the window layer, drawn from a shadow copy.

PLAYHEAD    equ 151             ; screen x at which notes are plotted
ROLL_TILES  equ $8000 + 16 * ROLL_FIRST_TILE
LANE_BOTTOM equ 80
PANEL_MAP   equ $9C00

; ── Set-up, with the LCD off ────────────────────────────────────────────────
init_screen:
        ld hl, dma_code
        ld de, hDMA
        ld b, dma_code_end - dma_code
        call copy_b

        ld a, 1
        ldh [rVBK], a
        call clear_vram
        xor a
        ldh [rVBK], a
        call clear_vram
        call load_glyphs

        ; Map every cell of the roll to its own tile.
        ld hl, $9800
        ld b, 0                 ; row
.row:
        ld c, 0                 ; column
.cell:
        ld a, c
        and 15
        ld d, a
        add a, a
        add a, a
        add a, d                ; x5
        add a, a                ; x10
        add a, b
        add a, ROLL_FIRST_TILE
        ld [hl], a
        ld a, 1
        ldh [rVBK], a
        ld a, c
        and 16
        srl a                   ; attribute bit 3: tile bank
        ld d, a
        ld a, b
        cp ROLL_ROWS - 1
        jr nz, .not_lane
        inc d                   ; the drum lane has its own palette
.not_lane:
        ld [hl], d
        xor a
        ldh [rVBK], a
        inc hl
        inc c
        bit 5, c
        jr z, .cell
        inc b
        ld a, b
        cp ROLL_ROWS
        jr nz, .row

        ld hl, gfx_panel_tiles
        ld de, panel_tiles
        ld b, 160
        call copy_b
        ld a, 1
        ldh [rVBK], a
        ld de, gfx_panel_attrs
        ld hl, PANEL_MAP
        ld b, 8
.attr_row:
        ld c, 20
.attr:
        ld a, [de]
        inc de
        ld [hl+], a
        dec c
        jr nz, .attr
        ld a, 12
        rst ADD_HL_A
        dec b
        jr nz, .attr_row
        xor a
        ldh [rVBK], a

        ld a, 80
        ldh [rWY], a
        ld a, 7
        ldh [rWX], a
        ld a, low(ROLL_TILES)
        ld [roll_col], a
        ld a, high(ROLL_TILES)
        ld [roll_col + 1], a

        ; The radio: tiles under the roll's in bank 1, map below the roll.
        ld a, 1
        ldh [rVBK], a
        ld hl, gfx_radio_tiles
        ld de, $8000
        ld bc, RADIO_TILE_BYTES
        call copy_bc
        ld hl, gfx_radio_attrs
        call .radio_map
        xor a
        ldh [rVBK], a
        ld hl, gfx_radio_map
        call .radio_map

        ; Scatter the stars.
        ld hl, stars
        ld b, 24
.star:
        call random
        and 63
        add a, 4
        bit 0, b
        jr nz, .star_y
        call random
.star_y:
        ld [hl+], a
        dec b
        jr nz, .star
        ret

.radio_map:
        ld de, RADIO_MAP
        ld c, 18
.radio_row:
        ld b, 20
        call copy_b
        ld a, e
        add a, 12
        ld e, a
        jr nc, .same_page
        inc d
.same_page:
        dec c
        jr nz, .radio_row
        ret

clear_vram:
        ld hl, $8000
.loop:
        xor a
        ld [hl+], a
        ld a, h
        cp $A0
        jr nz, .loop
        ret

load_glyphs:
        ld hl, gfx_glyphs
        ld de, $8000
        ld bc, GLYPH_BYTES
; Copy bc bytes from hl to de.
copy_bc:
        ld a, [hl+]
        ld [de], a
        inc de
        dec bc
        ld a, b
        or c
        jr nz, copy_bc
        ret

; Runs from high RAM: the CPU can reach nothing else while sprites are copied.
dma_code:
        ldh [rDMA], a
        ld a, 40
.wait:
        dec a
        jr nz, .wait
        ret
dma_code_end:

; An original Game Boy lacks the second tile bank and the palettes, so say so politely.
wrong_console:
        call clear_vram
        call load_glyphs
        ld de, .message
        ld hl, $9800 + 32 * 8 + 2
.loop:
        ld a, [de]
        inc de
        cp $FF
        jr z, .show
        ld [hl+], a
        jr .loop
.show:
        ld a, $E4
        ldh [rBGP], a
        ld a, $91
        ldh [rLCDC], a
.hang:
        halt
        nop
        jr .hang
.message:
        db "GAME BOY COLOR", 0, $FF

; a = semitones above G1 -> a = 2y in the roll (two octaves of bass at the bottom, clipped at the
; top). Clobbers b.
roll_position:
        cp 70
        jr c, .in_range
        ld a, 69
.in_range:
        ld b, a
        ld a, 69
        sub b
        add a, a
        ret

; ── VBlank interrupt ────────────────────────────────────────────────────────
vblank_isr:
        push af
        push bc
        push de
        push hl

        ; Video memory first: it is only writable for the next ten scanlines.
        ld a, high(oam)
        call hDMA

        ld a, [view]
        ld b, a
        ld a, [view_shown]
        cp b
        jr z, .same_view
        call switch_view
        jp .pulse
.same_view:

        ld hl, roll_x
        inc [hl]
        ld c, [hl]              ; c = x of this frame's pixel column, all the way down
        or a
        jr nz, .still           ; behind the radio the roll carries on, unseen
        ld a, c
        sub PLAYHEAD
        ldh [rSCX], a
.still:
        ld a, c
        rlca
        ldh [rVBK], a           ; bit 0 = x bit 7 = which half of the roll
        ld a, c
        and 7
        ld b, a
        jr nz, .same_column
        ld a, c
        call roll_column
        ld a, l
        ld [roll_col], a
        ld a, h
        ld [roll_col + 1], a
.same_column:
        ld a, b
        ld hl, roll_bits
        rst LOOKUP
        cpl
        ld b, a                 ; b = every bit but this pixel's

        ld a, [v3_level]
        or a
        jr z, .no_bass
        ld a, [v3_y]
        call roll_pixel
        ld a, b
        cpl
        ld d, a
        ld e, 0
        call plot_note
.no_bass:
        ld a, [v2_level]
        or a
        jr z, .no_harmony
        ld a, [v2_y]
        call roll_pixel
        ld a, b
        cpl
        ld e, a
        ld d, 0
        call plot_note
.no_harmony:
        ld a, [v1_level]
        or a
        jr z, .no_lead
        ld a, [v1_y]
        call roll_pixel
        ld a, b
        cpl
        ld d, a
        ld e, a
        call plot_note
.no_lead:

        ; Drum lane: a bar as tall as the hit is loud.
        ld a, [v4_level]
        or a
        jr z, .no_drum
        push bc
        ld d, a
        ld a, b
        cpl
        ld b, a                 ; the lane has one voice, so plain OR will do
        ld a, d
        srl a
        inc a
        ld c, a                 ; 1-8 rows
        ld a, LANE_BOTTOM
        sub c
        add a, a
        call roll_pixel
        ld a, [v4_colour]
        ld d, 0
        ld e, 0
        rrca
        jr nc, .plane1
        ld d, b
.plane1:
        rrca
        jr nc, .drum_row
        ld e, b
.drum_row:
        ld a, [hl]
        or d
        ld [hl+], a
        ld a, [hl]
        or e
        ld [hl+], a
        dec c
        jr nz, .drum_row
        pop bc
.no_drum:

        ; Wipe an eighth of the column after next, which is just off the right-hand edge.
        ld a, c
        add a, 16
        ld b, a
        rlca
        ldh [rVBK], a
        ld a, b
        call roll_column
        ld a, c
        and 7
        add a, a
        add a, a
        ld b, a
        add a, a
        add a, a
        add a, b                ; x20
        rst ADD_HL_A
        ld b, 5
        xor a
.wipe:
        ld [hl+], a
        ld [hl+], a
        ld [hl+], a
        ld [hl+], a
        dec b
        jr nz, .wipe
        ldh [rVBK], a

        ld a, [pal_load]        ; a new style's palettes and the text take turns
        or a
        jr z, .text
        call load_palette
        jr .pulse
.text:
        ld a, [view_shown]
        or a
        jr z, .panel
        call animate_radio
        jr .pulse
.panel:
        call copy_panel_row
        call copy_panel_row
.pulse:

        ; Background colour, breathing with the beat.
        ld a, [pulse_ptr]
        ld l, a
        ld a, [pulse_ptr + 1]
        ld h, a
        ld a, [beat_pulse]
        and 6
        rst ADD_HL_A
        ld a, $80
        ldh [rBCPS], a
        ld a, [hl+]
        ldh [rBCPD], a
        ld b, a
        ld a, [hl]
        ldh [rBCPD], a
        ld c, a
        ld a, [view_shown]
        or a
        jr z, video_done
        ld a, $80 + 8           ; the wall behind the cabinet's corners
        ldh [rBCPS], a
        ld a, b
        ldh [rBCPD], a
        ld a, c
        ldh [rBCPD], a
        ld a, $80 + 4 * 8 + 4   ; the speaker cloth jumps with the drums
        ldh [rBCPS], a
        ld a, [v4_level]
        srl a
        and %110
        ld hl, gfx_cloth_pulse
        rst ADD_HL_A
        ld a, [hl+]
        ldh [rBCPD], a
        ld a, [hl]
        ldh [rBCPD], a
video_done:

        ; From here on nothing is tied to the beam.
        ld a, 1
        ld [frame_flag], a
        call read_joypad
        ld a, [audio_busy]      ; did we interrupt the step clock half way through a note?
        or a
        jr nz, .defer
        call mod_tick
        jr .done
.defer:
        ld [mod_pending], a     ; then it will do this for us when it finishes
.done:
        pop hl
        pop de
        pop bc
        pop af
        reti

roll_bits: db $80, $40, $20, $10, $08, $04, $02, $01

; a = x -> hl = top of the roll column containing it. Clobbers a.
roll_column:
        rrca
        rrca
        and $1E                 ; (column & 15) * 2
        ld hl, roll_columns
        rst ADD_HL_A
        ld a, [hl+]
        ld h, [hl]
        ld l, a
        ret

roll_columns:
        dw ROLL_TILES + 160 * 0, ROLL_TILES + 160 * 1, ROLL_TILES + 160 * 2, ROLL_TILES + 160 * 3
        dw ROLL_TILES + 160 * 4, ROLL_TILES + 160 * 5, ROLL_TILES + 160 * 6, ROLL_TILES + 160 * 7
        dw ROLL_TILES + 160 * 8, ROLL_TILES + 160 * 9, ROLL_TILES + 160 * 10, ROLL_TILES + 160 * 11
        dw ROLL_TILES + 160 * 12, ROLL_TILES + 160 * 13, ROLL_TILES + 160 * 14, ROLL_TILES + 160 * 15

; a = 2y -> hl = address in the current column. Clobbers a.
roll_pixel:
        ld hl, roll_col
        add a, [hl]
        inc hl
        ld h, [hl]
        ld l, a
        ret nc
        inc h
        ret

; Three pixels tall, in the colour whose bit planes are d (low) and e (high), over whatever another
; voice has drawn there.
plot_note:
        ld a, [hl]
        and b
        or d
        ld [hl+], a
        ld a, [hl]
        and b
        or e
        ld [hl+], a
        ld a, [hl]
        and b
        or d
        ld [hl+], a
        ld a, [hl]
        and b
        or e
        ld [hl+], a
        ld a, [hl]
        and b
        or d
        ld [hl+], a
        ld a, [hl]
        and b
        or e
        ld [hl], a
        ret

copy_panel_row:
        ld a, [panel_row]
        ld b, a
        inc a
        and 7
        ld [panel_row], a
        ld a, b
        add a, a
        add a, a
        ld e, a
        add a, a
        add a, a
        add a, e                ; x20
        ld e, a
        ld d, high(panel_tiles)
        ld a, b
        swap a
        add a, a                ; x32
        ld l, a
        ld h, high(PANEL_MAP)
        ld b, 5
.copy:
        ld a, [de]
        inc e
        ld [hl+], a
        ld a, [de]
        inc e
        ld [hl+], a
        ld a, [de]
        inc e
        ld [hl+], a
        ld a, [de]
        inc e
        ld [hl+], a
        dec b
        jr nz, .copy
        ret

; Upload background and sprite palette number pal_load - 1, and count down.
load_palette:
        ld a, [pal_load]
        dec a
        ld [pal_load], a
        add a, a
        add a, a
        add a, a
        ld c, a                 ; byte offset
        ld a, [set_style]
        rrca                    ; x128
        ld d, a
        and $80
        or c
        ld e, a
        ld a, d
        and $7F
        ld d, a
        ld hl, gfx_palettes
        add hl, de
        push hl
        ld a, [view_shown]      ; the radio has its own, all but the wall's
        or a
        jr z, .bg_ready
        ld a, c
        sub 8
        jr c, .bg_ready
        ld hl, gfx_radio_palettes
        rst ADD_HL_A
.bg_ready:
        ld a, c
        or $80
        ldh [rBCPS], a
        ld b, 8
.bg:
        ld a, [hl+]
        ldh [rBCPD], a
        dec b
        jr nz, .bg
        pop hl
        ld de, 64
        add hl, de
        ld a, c
        or $80
        ldh [rOCPS], a
        ld b, 8
.obj:
        ld a, [hl+]
        ldh [rOCPD], a
        dec b
        jr nz, .obj
        ret

; ── Panel, drawn into the shadow from the main loop ─────────────────────────
; Columns: icon 0-1, label 2-8, value 9-19.
draw_panel:
        ld a, [set_style]
        ld hl, txt_styles
        ld de, panel_tiles + 20 * 1 + 9
        ld b, 11
        call put_text
        ld a, [set_scale]
        ld hl, txt_scales
        ld de, panel_tiles + 20 * 4 + 9
        ld b, 11
        call put_text

        ld a, [set_tempo]
        inc a
        ld de, panel_tiles + 20 * 2 + 9
        call put_bar
        ld a, [set_tempo]
        ld hl, txt_bpm
        ld b, 3
        call put_text

        ld a, [set_octave]
        inc a
        add a, a
        ld de, panel_tiles + 20 * 3 + 9
        call put_bar
        ld a, [set_octave]
        ld hl, txt_octaves
        ld b, 3
        call put_text

        ld a, [set_density]
        inc a
        ld de, panel_tiles + 20 * 5 + 9
        call put_bar
        inc de
        inc de
        ld a, [set_density]
        add a, CHAR_1
        ld [de], a
        ret

; Copy entry a of the table at hl, whose entries are b bytes wide, to de.
put_text:
        or a
        jr z, .found
        ld c, a
        ld a, b
.seek:
        rst ADD_HL_A
        ld a, b
        dec c
        jr nz, .seek
.found:
        jp copy_b

; Eight segments at de, a of them lit. Leaves de after the bar.
put_bar:
        ld c, a
        ld b, 8
.segment:
        ld a, c
        or a
        ld a, TILE_SEG_EMPTY
        jr z, .put
        dec c
        ld a, TILE_SEG_FULL
.put:
        ld [de], a
        inc de
        dec b
        jr nz, .segment
        ret

; The parts of the panel that move with the music: every frame.
draw_live:
        ld a, [cur_section]
        ld hl, txt_sections
        ld de, panel_tiles
        ld b, 6
        call put_text
        inc de
        ld a, [cur_bar]
        add a, CHAR_1
        ld [de], a
        inc de
        ld a, CHAR_SLASH
        ld [de], a
        inc de
        ld a, [cur_section]
        add a, a
        add a, a
        add a, a
        ld hl, tbl_sections
        rst LOOKUP
        add a, CHAR_1 - 1
        ld [de], a

        ld hl, panel_tiles + 12
        ld a, [step]
        srl a
        srl a
        ld c, a                 ; beat 0-3
        ld b, 0
.beat:
        ld a, b
        cp c
        ld a, TILE_BEAT_ON
        jr z, .put_beat
        ld a, TILE_BEAT_OFF
.put_beat:
        ld [hl+], a
        inc b
        bit 2, b
        jr z, .beat

        ld a, [key]
        ld hl, txt_keys
        ld de, panel_tiles + 18
        ld b, 2
        call put_text

        ld a, [set_mutes]
        ld c, a
        ld hl, panel_tiles + 20 * 6 + 4
        ld a, [v1_level]
        call .meter
        ld a, [v2_level]
        call .meter
        ld a, [v3_level]
        call .meter
        ld a, [v4_level]
.meter:
        srl a
        add a, TILE_METER_0
        srl c
        jr nc, .audible
        ld a, TILE_MUTED
.audible:
        ld [hl], a
        ld a, l
        add a, 5
        ld l, a
        ret

; ── Sprites: a light on each voice's newest note, and the stars ─────────────
draw_sprites:
        ld a, [view]
        or a
        jp nz, draw_radio_sprites
        ld hl, oam
        ld c, 0
        ld a, [v1_y]
        ld d, a
        ld a, [v1_level]
        call .orb
        ld a, [v2_y]
        ld d, a
        ld a, [v2_level]
        call .orb
        ld a, [v3_y]
        ld d, a
        ld a, [v3_level]
        call .orb

        push hl
        ld hl, star_clock
        inc [hl]
        ld c, [hl]
        pop hl
        ld de, stars
        ld b, 12
.star:
        ; Odd stars drift every second frame, even ones every fourth.
        ld a, b
        and 1
        ld a, 3
        jr z, .slow
        ld a, 1
.slow:
        and c
        jr nz, .still
        ld a, [de]
        dec a
        ld [de], a
        jr nz, .still
        ld a, 168
        ld [de], a
        inc de
        ldh a, [rDIV]           ; re-enter at a new height
        and 63
        add a, 4
        ld [de], a
        dec de
.still:
        push de
        ld a, [de]
        push af
        inc de
        ld a, [de]
        add a, 16 - 3
        ld [hl+], a
        pop af
        ld [hl+], a
        push hl
        ld hl, v4_age           ; every third star flares with the drums
        ld a, [hl]
        pop hl
        cp 3
        ld a, TILE_STAR
        jr nc, .dim
        ld a, b
        and 3
        ld a, TILE_STAR
        jr nz, .dim
        ld a, TILE_TWINKLE
.dim:
        ld [hl+], a
        ld a, 3 | $80           ; behind the notes
        ld [hl+], a
        pop de
        inc de
        inc de
        dec b
        jr nz, .star
        ret

; a = level, d = 2y, c = palette (incremented), hl = OAM entry (advanced)
.orb:
        or a
        jr z, .hidden
        ld e, TILE_ORB_SMALL
        cp 6
        jr c, .small
        ld e, TILE_ORB_LARGE
.small:
        ld a, d
        srl a
        add a, 16 - 3
.hidden:
        ld [hl+], a
        ld a, PLAYHEAD + 8 - 3
        ld [hl+], a
        ld a, e
        ld [hl+], a
        ld a, c
        ld [hl+], a
        inc c
        ret
