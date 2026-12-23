; radio.asm: the vintage radio. The picture is another place to look in video memory (see
; driftune/radio.py), and the radio mode is a listener who changes the settings every few minutes.

PLAY_VIEW   equ %11110011       ; LCDC: window at $9C00, tiles at $8000, sprites, background
RADIO_VIEW  equ %11010011       ; the same without the window
RADIO_MAP   equ $9800 + 32 * 10
STATIC_TIME equ 42              ; frames
FLOATS      equ 8

init_extras:
        ld a, STATION_X
        ld [needle], a
        ld a, KEPT_SLOTS - 1    ; so that the first recall finds slot 0
        ld [kept_slot], a
        ld a, NO_MESSAGE
        ld [hint_message], a
        ld a, 240
        ld [hint_clock], a
        ret

; ── The mode ────────────────────────────────────────────────────────────────
; Start + up: the radio as a picture for your own tune, then playing by itself, then off.
step_radio:
        ld a, [radio_on]
        or a
        jr nz, .off
        ld a, [view]
        or a
        jr nz, .on
        inc a
        ld [view], a
        jr .show
.on:
        ld [radio_on], a
        call retune
.show:
        ld a, HINT_RADIO
        jp show_hint
.off:
        xor a
        ld [radio_on], a
        ld [view], a
        ld a, [off_air]         ; switched off between stations: play something
        or a
        call nz, start_new_song
        jr .show

; Every frame: move the needle, sit through static, count down to the next retune.
run_radio:
        ld a, [set_style]
        ld hl, tbl_stations
        rst LOOKUP
        ld hl, needle
        sub [hl]
        jr z, .arrived
        ld b, 1
        jr nc, .glide
        ld b, -1
        cpl
.glide:
        cp 16                   ; hurry if it is far, to arrive with the music
        jr c, .slowly
        sla b
        sla b
.slowly:
        ld a, [hl]
        add a, b
        ld [hl], a
.arrived:
        ld a, [off_air]
        or a
        jr z, .on_air
        ld hl, tune_clock
        dec [hl]
        ret nz
        jp start_new_song       ; its first note ends the static
.on_air:
        ld a, [radio_on]
        or a
        ret z
        ld hl, program_clock
        ld a, [hl]
        sub 1
        ld [hl+], a
        ld a, [hl]
        sbc a, 0
        ld [hl-], a
        or [hl]
        ret nz

; Leave this station: static for a moment while the settings change, then a new tune.
retune:
        ld a, [off_air]
        or a
        ret nz
        di
        inc a
        ld [off_air], a
        xor a
        ld [restart_bar], a
        ld a, %1111
        call silence_voices
        ei
        ld a, STATIC_TIME
        ld [tune_clock], a
        call set_program_clock
        call pick_program
        jp tempo_changed

; 21-48 units of 256 frames: 90 to 206 seconds.
set_program_clock:
        call random
        and 31
        cp 28
        jr c, .in_range
        sub 16
.in_range:
        add a, 21
        ld [program_clock + 1], a
        xor a
        ld [program_clock], a
        ret

; The walk. From a plain style: mostly borrow another style's beat, sometimes change scale, sometimes
; jump. From a blend: mostly go on to the style whose beat it was. Tempo and density drift a step.
pick_program:
        ld a, [set_beat]
        ld b, a
        ld a, [set_style]
        cp b
        jr z, .plain
        call random
        and 3
        ld a, b
        jr nz, .tune_to
        push bc                 ; keep the beat, change what is over it
        call other_style
        ld [set_style], a
        call load_style
        pop bc
        ld a, b
        jr .borrow
.plain:
        call random
        and 3
        jr z, .jump
        dec a
        jr z, .new_scale
        call other_style
.borrow:
        ld [set_beat], a
        call load_beat
        jr .drift
.new_scale:
        call random
        and 7
        ld b, a
        ld a, [set_scale]
        cp b
        jr z, .new_scale
        ld a, b
        ld [set_scale], a
        jr .drift
.jump:
        call other_style
.tune_to:
        ld [set_style], a
        call load_style
.drift:
        ld hl, set_tempo
        ld bc, 1 << 8 | 7       ; never the very slowest or fastest
        call drift
        ld hl, set_density
        ld bc, 2 << 8 | 7

; Move [hl] by -1, 0, 0 or 1, but only to somewhere from b up to c - 1.
drift:
        call random
        and 3
        cp 2
        ret nc
        add a, a
        dec a
        add a, [hl]
        cp b
        ret c
        cp c
        ret nc
        ld [hl], a
        ret

; a = any style but the present one. Clobbers c.
other_style:
        call random
        and 15
        cp STYLE_COUNT
        jr nc, other_style
        ld c, a
        ld a, [set_style]
        cp c
        jr z, other_style
        ld a, c
        ret

; ── The glass, drawn into its shadow from the main loop ─────────────────────
draw_glass:
        ld a, [view]
        or a
        ret z
        ld hl, glass_tiles
        ld b, 64
        ld a, [off_air]
        or a
        jr z, .tuned
        xor a
.blank:
        ld [hl+], a
        dec b
        jr nz, .blank
        ld a, STYLE_COUNT       ; "TUNING"
        ld de, glass_tiles
        jr .title
.tuned:
        ld a, [set_beat]        ; whose beat, if borrowed
        ld b, a
        ld a, [set_style]
        cp b
        ld a, b
        jr nz, .borrowed
        ld a, [radio_on]        ; otherwise nothing, or "ON THE AIR"
        add a, STYLE_COUNT
.borrowed:
        ld de, glass_tiles + 16
        ld hl, txt_radio_beats
        ld b, 16
        call put_text

        ld hl, glass_tiles + 32
        xor a
        ld b, 16
.clear:
        ld [hl+], a
        dec b
        jr nz, .clear
        ld a, [set_scale]
        ld hl, tbl_glass_indents
        rst LOOKUP
        ld hl, glass_tiles + 32
        rst ADD_HL_A
        ld d, h
        ld e, l
        ld a, [key]
        ld hl, txt_keys
        ld b, 2
        call put_text
        inc de
        ld a, [set_scale]       ; spills into the next row, which is drawn after it
        ld hl, txt_scales
        ld b, 11
        call put_text

        ld de, glass_tiles + 48
        xor a
        ld hl, txt_glass_tempo
        ld b, 16
        call put_text
        ld de, glass_tiles + 48 + 1
        ld a, [set_tempo]
        ld hl, txt_bpm
        ld b, 3
        call put_text
        ld a, [set_density]
        add a, CHAR_1
        ld [glass_tiles + 48 + 14], a

        ld a, [set_style]
        ld de, glass_tiles
.title:
        ld hl, txt_radio_styles
        ld b, 16
        call put_text
        ld a, [panel_tiles + 17]        ; the heart, if this is a kept tune
        ld [glass_tiles + 15], a
        ret

; ── Sprites: the needle and the notes that float out of the cabinet ─────────
draw_radio_sprites:
        ld hl, star_clock
        inc [hl]

        ; A note rises for every note that starts, further right the higher it is.
        ld hl, float_ages
        ld a, [v1_y]
        ld d, a
        ld bc, TILE_NOTE_A << 8 | 0
        ld a, [v1_age]
        call .notice
        ld a, [v2_y]
        ld d, a
        ld bc, TILE_NOTE_B << 8 | 1
        ld a, [v2_age]
        call .notice
        ld a, [v3_y]
        ld d, a
        ld bc, TILE_NOTE_A << 8 | 2
        ld a, [v3_age]
        call .notice

        ld de, oam
        ld a, [needle]
        ld b, a
        ld a, [off_air]
        or a
        jr z, .steady
        ldh a, [rDIV]           ; it trembles while tuning
        and 3
        add a, b
        dec a
        ld b, a
.steady:
        ld a, b
        add a, 8 - 3
        ld b, a
        ld a, 16 + 72
        call .needle_half
        ld a, 16 + 80
        call .needle_half

        ld hl, floats
        ld c, FLOATS
.float:
        push hl
        ld a, [hl+]             ; x
        ld b, a
        ld a, [hl]              ; y
        or a
        jr z, .put_float
        ld a, [star_clock]
        rrca
        ld a, [hl]
        jr c, .put_float
        dec a
        cp 10                   ; gone off the top?
        jr nc, .put_y
        xor a
.put_y:
        ld [hl], a
.put_float:
        ld [de], a
        inc e
        inc hl
        push hl
        rrca
        rrca
        and 7
        ld hl, float_sway
        rst LOOKUP
        add a, b
        ld [de], a
        inc e
        pop hl
        ld a, [hl+]
        ld [de], a
        inc e
        ld a, [hl]
        ld [de], a
        inc e
        pop hl
        ld a, 4
        rst ADD_HL_A
        dec c
        jr nz, .float
        ld b, 20                ; the piano roll's remaining sprites
        xor a
.hide:
        ld [de], a
        inc e
        dec b
        jr nz, .hide

        ; The eye follows the loudness of all four voices, a step at a time.
        ld a, [v1_level]
        ld b, a
        ld a, [v2_level]
        add a, b
        ld b, a
        ld a, [v3_level]
        add a, b
        ld b, a
        ld a, [v4_level]
        add a, b                ; 0-60, usually 8-30
        ld b, a
        srl a
        add a, b
        srl a
        srl a
        srl a
        cp EYE_FRAMES
        jr c, .eye_in_range
        ld a, EYE_FRAMES - 1
.eye_in_range:
        ld b, a
        ld a, [off_air]
        or a
        jr z, .eye_ready
        ldh a, [rDIV]
        rlca
        rlca
        and 1
        ld b, a
.eye_ready:
        ld hl, eye_level
        ld a, [star_clock]
        rrca
        jr c, .eye_still
        ld a, [hl]
        cp b
        jr z, .eye_still
        jr c, .open
        dec [hl]
        jr .eye_still
.open:
        inc [hl]
.eye_still:
        ld a, [hl]
        add a, a
        add a, a
        add a, a
        ld hl, gfx_eye
        rst ADD_HL_A
        ld de, eye_cells
        ld b, 8
        call copy_b
        ld a, [needle]          ; the tuning knob turns with the needle
        add a, a
        and %111000
        ld hl, gfx_knob
        rst ADD_HL_A
        ld b, 8                 ; de is at knob_cells
        jp copy_b

; a = y, b = x, de = OAM entry (advanced)
.needle_half:
        ld [de], a
        inc e
        ld a, b
        ld [de], a
        inc e
        ld a, TILE_NEEDLE
        ld [de], a
        inc e
        ld a, 8 | 4             ; bank 1, palette 4
        ld [de], a
        inc e
        ret

; a = a voice's note age, hl = its age last frame (advanced), d = 2y in the roll, b = tile,
; c = palette
.notice:
        ld e, [hl]
        ld [hl+], a
        cp e
        ret nc
        push hl
        ld a, [float_next]
        inc a
        and FLOATS - 1
        ld [float_next], a
        add a, a
        add a, a
        ld hl, floats
        rst ADD_HL_A
        ld a, 158
        sub d
        ld [hl+], a
        ld a, 50                ; behind the cabinet's top edge
        ld [hl+], a
        ld a, b
        ld [hl+], a
        ld a, c
        or $88                  ; tile bank 1, behind everything but the wall
        ld [hl], a
        pop hl
        ret

float_sway: db 0, 1, 2, 1, 0, -1, -2, -1

; ── From the VBlank interrupt ───────────────────────────────────────────────
; b = the view to change to. Everything else waits a frame.
switch_view:
        ld a, b
        ld [view_shown], a
        or a
        ld a, 80
        ld bc, RADIO_VIEW << 8 | 0
        jr nz, .ready
        ld a, [roll_x]
        sub PLAYHEAD
        ld c, a
        ld b, PLAY_VIEW
        xor a
.ready:
        ldh [rSCY], a
        ld a, c
        ldh [rSCX], a
        ld a, b
        ldh [rLCDC], a
        ; Background palettes 1-7, all at once. Unrolled: this has to fit in what VBlank has left.
        ld hl, gfx_radio_palettes
        ld a, [view_shown]
        or a
        jr nz, .palettes
        ld a, [set_style]
        rrca                    ; x128
        ld d, a
        and $80
        add a, 8
        ld e, a
        ld a, d
        and $7F
        ld d, a
        ld hl, gfx_palettes
        add hl, de
.palettes:
        ld a, $80 + 8
        ldh [rBCPS], a
        ld b, 14
.two_colours:
        ld a, [hl+]
        ldh [rBCPD], a
        ld a, [hl+]
        ldh [rBCPD], a
        ld a, [hl+]
        ldh [rBCPD], a
        ld a, [hl+]
        ldh [rBCPD], a
        dec b
        jr nz, .two_colours
        ret

; One row of text a frame, and both moving parts.
animate_radio:
        ld a, [panel_row]
        ld b, a
        inc a
        and 7
        ld [panel_row], a
        bit 2, b
        jr nz, .hint
        ld a, b
        swap a
        add a, low(glass_tiles)
        ld e, a
        ld d, high(glass_tiles)
        ld a, b
        swap a
        add a, a
        ld hl, RADIO_MAP + 32 * GLASS_ROW + GLASS_LEFT
        rst ADD_HL_A
        ld b, 4
        jr .copy
.hint:
        ld de, panel_tiles + 140
        ld hl, RADIO_MAP + 32 * 17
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

        ld de, eye_cells
        ld hl, RADIO_MAP + 32 * 12 + 10
        call put_cells
        ld hl, RADIO_MAP + 32 * 12 + 16

; Two by two cells at hl from de: four tiles, then four attributes.
put_cells:
        push hl
        call .square
        pop hl
        ld a, 1
        ldh [rVBK], a
        call .square
        xor a
        ldh [rVBK], a
        ret
.square:
        ld a, [de]
        inc de
        ld [hl+], a
        ld a, [de]
        inc de
        ld [hl], a
        ld a, 31
        rst ADD_HL_A
        ld a, [de]
        inc de
        ld [hl+], a
        ld a, [de]
        inc de
        ld [hl], a
        ret
