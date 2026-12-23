; main.asm: vectors, start-up, the main loop and input.
;
; Who runs when:
;   timer interrupt   the step clock: starts and stops notes (player.asm)
;   VBlank interrupt  video memory, then per-frame sound shaping, then the joypad
;   main loop         everything that may take a while: input, composing, drawing the panel
; Because composing happens here, ahead of time, it can never make the music stumble.

        org $0008
        add a, l
        ld l, a
        adc a, h
        sub l
        ld h, a
        ret

        org $0010
        add a, l
        ld l, a
        adc a, h
        sub l
        ld h, a
        ld a, [hl]
        ret

        org $0040
        jp vblank_isr
        org $0050
        jp timer_isr

        org $0100
        nop
        jp start

        org $0150
start:
        di
        ld sp, $E000
        ld b, a                 ; $11 on a Game Boy Color
        xor a
        ldh [rIE], a

        ; Work RAM holds semi-random junk at power-on. Hash it into a seed before clearing it, so a
        ; real console plays a different tune each time.
        ld hl, $C000
        ld de, $ACE1
.hash:
        ld a, [hl]
        add a, e
        rlca
        xor d
        ld e, d
        ld d, a
        xor a
        ld [hl+], a
        ld a, h
        cp $E0
        jr nz, .hash
        ldh a, [rDIV]
        xor e
        ld e, a
        or d
        jr nz, .seeded
        inc e
.seeded:
        ld a, e
        ld [rng], a
        ld a, d
        ld [rng + 1], a

        call lcd_off
        ld a, b
        cp $11
        jp nz, wrong_console

        ; Double CPU speed: it doubles what fits in VBlank, and halves the timer's period with it.
        ld a, $30
        ldh [rP1], a
        ld a, 1
        ldh [rKEY1], a
        stop

        call init_sound
        call init_screen

        ld a, 1
        ld [set_octave], a
        xor a
        ld [set_style], a
        ld a, DRUMS_PATTERN
        ld [set_drums], a
        call load_style
        call init_extras
        call tempo_changed
        ldh [rTMA], a           ; no glide on the very first tempo
        ldh [rTIMA], a

        call new_song
        ld a, 15
        ld [step], a            ; the first tick wraps into bar 0
        ld a, 1
        ld [tick], a
        ld [next_ready], a
        ld a, [song_start]
        ld [next_section], a
        call compose_next_position

        call draw_panel
        ld a, PLAY_VIEW
        ldh [rLCDC], a
        ld a, %100              ; timer on, 4096 Hz, doubled
        ldh [rTAC], a
        xor a
        ldh [rIF], a
        ld a, %101              ; VBlank and timer
        ldh [rIE], a
        ei

main_loop:
        halt
        nop
        ld a, [frame_flag]
        or a
        jr z, main_loop
        xor a
        ld [frame_flag], a

        call handle_input
        call run_radio
        call compose_ahead
        call draw_live
        call draw_heart
        call draw_hint
        call draw_glass
        call draw_sprites
        jr main_loop

lcd_off:
        ldh a, [rLCDC]
        rlca
        ret nc
.wait:
        ldh a, [rLY]
        cp 145
        jr nz, .wait
        xor a
        ldh [rLCDC], a
        ret

; xorshift16; returns a random byte in a. Preserves everything else.
random:
        push hl
        ld a, [rng]
        ld l, a
        ld a, [rng + 1]
        ld h, a
        rra
        ld a, l
        rra
        xor h
        ld h, a
        ld a, l
        rra
        ld a, h
        rra
        xor l
        ld l, a
        xor h
        ld h, a
        ld [rng + 1], a
        ld a, l
        ld [rng], a
        xor h
        pop hl
        ret

; ── Input ───────────────────────────────────────────────────────────────────
J_A      equ 0
J_B      equ 1
J_SELECT equ 2
J_START  equ 3
J_RIGHT  equ 4
J_LEFT   equ 5
J_UP     equ 6
J_DOWN   equ 7

; Called from the VBlank interrupt. Presses accumulate until the main loop takes them, so none is
; lost while it is busy composing.
read_joypad:
        ld a, $20
        ldh [rP1], a
        ldh a, [rP1]
        ldh a, [rP1]
        cpl
        and $0F
        swap a
        ld b, a
        ld a, $10
        ldh [rP1], a
        ldh a, [rP1]
        ldh a, [rP1]
        ldh a, [rP1]
        ldh a, [rP1]
        ldh a, [rP1]
        ldh a, [rP1]
        cpl
        and $0F
        or b
        ld b, a                 ; b = held now
        ld a, $30
        ldh [rP1], a
        ld a, [joy_cur]
        ld c, a                 ; c = held before
        ld a, b
        ld [joy_cur], a
        cpl
        and c
        ld d, a                 ; released
        ld a, c
        cpl
        and b
        ld c, a                 ; pressed
        ld hl, joy_new
        or [hl]
        ld [hl+], a
        ld a, d
        or [hl]
        ld [hl], a
        ret

handle_input:
        di
        ld a, [joy_new]
        ld d, a
        ld a, [joy_released]
        ld e, a
        xor a
        ld [joy_new], a
        ld [joy_released], a
        ei
        ld a, d
        or e
        ret z

        bit J_SELECT, d
        jr z, .no_select_press
        xor a
        ld [select_used], a
.no_select_press:
        bit J_START, d
        jr z, .no_start_press
        xor a
        ld [start_used], a
.no_start_press:
        ld a, [joy_cur]
        bit J_SELECT, a
        jp nz, select_combo

        bit J_SELECT, e
        jr z, .buttons
        ld a, [select_used]
        or a
        jr nz, .buttons
        push de
        call reroll
        pop de
.buttons:
        ld a, [joy_cur]
        bit J_START, a
        jr nz, start_combo
        ld c, 1
        bit J_START, e          ; Start on its own acts when let go
        jr z, .no_style
        ld a, [start_used]
        or a
        call z, step_style
.no_style:
        bit J_UP, d
        call nz, step_tempo
        bit J_RIGHT, d
        call nz, step_octave
        bit J_A, d
        call nz, step_scale
        bit J_B, d
        call nz, step_density
        ld c, -1
        bit J_DOWN, d
        call nz, step_tempo
        bit J_LEFT, d
        call nz, step_octave
        jp draw_panel

; With Start held: left and right choose another style's beat, up works the radio, down says where
; drums come from, A keeps the tune (or lets it go), B brings back the next one kept.
start_combo:
        ld a, d
        and %11110011
        ret z
        ld a, 1
        ld [start_used], a
        push de
        ld c, 1
        bit J_RIGHT, d
        call nz, step_beat
        pop de
        push de
        ld c, -1
        bit J_LEFT, d
        call nz, step_beat
        pop de
        push de
        bit J_UP, d
        call nz, step_radio
        pop de
        push de
        bit J_DOWN, d
        call nz, step_drums
        pop de
        push de
        bit J_A, d
        call nz, keep_tune
        pop de
        bit J_B, d
        call nz, recall_tune
        jp draw_panel

; With Select held, the D-pad toggles voices and A/B/Start step backwards.
select_combo:
        ld a, d
        and %11111011
        ret z
        ld a, 1
        ld [select_used], a
        ld [start_used], a
        bit J_UP, d
        ld a, 1 << V_LEAD
        call nz, toggle_mute
        bit J_RIGHT, d
        ld a, 1 << V_HARM
        call nz, toggle_mute
        bit J_DOWN, d
        ld a, 1 << V_BASS
        call nz, toggle_mute
        bit J_LEFT, d
        ld a, 1 << V_DRUM
        call nz, toggle_mute
        ld c, -1
        bit J_A, d
        call nz, step_scale
        bit J_B, d
        call nz, step_density
        bit J_START, d
        call nz, step_style
        jp draw_panel

; The step_* routines take a signed step in c and preserve c and de.
step_tempo:
        ld hl, set_tempo
        ld b, 7
        call step_clamped
; Recompute the timer reload the player glides towards. Returns it in a.
tempo_changed:
        ld a, [set_tempo]
        ld hl, tbl_tempo_tma
        rst LOOKUP
        ld [tma_target], a
        ret

step_octave:
        ld hl, set_octave
        ld b, 3
step_clamped:
        ld a, [hl]
        add a, c
        cp b
        jr z, .store
        ret nc                  ; past either end (-1 wraps to 255)
.store:
        ld [hl], a
        ret

step_scale:
        ld hl, set_scale
        call step_wrapped
        push bc
        push de
        call recompose
        pop de
        pop bc
        ret

step_density:
        ld hl, set_density
step_wrapped:
        ld a, [hl]
        add a, c
        and 7
        ld [hl], a
        ret

; hl = a style number to step by c, wrapping round.
step_style_at:
        ld a, [hl]
        add a, c
        cp STYLE_COUNT
        jr c, .in_range
        rlca                    ; past the end, or -1?
        ld a, 0
        jr nc, .in_range
        ld a, STYLE_COUNT - 1
.in_range:
        ld [hl], a
        ret

step_style:
        ld hl, set_style
        call step_style_at
        push bc
        push de
        call load_style
        call tempo_changed
        call recompose
        pop de
        pop bc
        ret

step_beat:
        ld hl, set_beat
        call step_style_at
        call load_beat
        call recompose
        ld a, HINT_BEAT
        jp show_hint

step_drums:
        ld hl, set_drums
        ld a, [hl]
        inc a
        cp 3
        jr c, .in_range
        xor a
.in_range:
        ld [hl], a
        call recompose
        ld a, HINT_DRUMS
        jp show_hint

; a = voice bit
toggle_mute:
        ld b, a
        ld a, [set_mutes]
        xor b
        ld [set_mutes], a
        and b
        ret z
        di                      ; newly muted: cut the note that is ringing
        call silence_muted
        ei
        ret

; Select on its own: a new song, straight into its first verse. Settings are left alone. With the
; radio playing it is the tuning knob instead.
reroll:
        ld a, [radio_on]
        or a
        jp nz, retune
start_new_song:
        ld hl, rng
        ldh a, [rDIV]
        xor [hl]
        ld [hl+], a
        or [hl]
        jr nz, .seeded
        inc [hl]
.seeded:
        call new_song
; Play the song just drawn, from its first verse, from the next step.
play_new_song:
        xor a
        ld [next_ready], a
        ld a, [song_start]      ; skip the intro: new melody straight away
        inc a
        ld [next_section], a
        xor a
        ld [next_bar], a
        call compose_next_position
        ld a, 1
        ld [restart_bar], a
        ld [next_ready], a
        ret

; Unpack tbl_styles[set_style] and everything that hangs off it.
load_style:
        ld a, [set_style]
        add a, a
        ld hl, tbl_styles
        call add_16a            ; x32
        ld de, st_tempo
        ld b, STYLE_BYTES
        call copy_b
        ld a, [set_style]       ; a style starts out with its own beat
        ld [set_beat], a
        ld a, [st_tempo]
        ld [set_tempo], a
        ld a, [st_scale]
        ld [set_scale], a
        ld a, [st_density]
        ld [set_density], a
        ld a, [st_pan]
        ldh [rNR51], a

        ld a, [set_style]       ; beat-pulse shades, 8 bytes per style
        add a, a
        add a, a
        add a, a
        ld hl, gfx_pulse
        rst ADD_HL_A
        di
        ld a, l
        ld [pulse_ptr], a
        ld a, h
        ld [pulse_ptr + 1], a
        ld a, 8
        ld [pal_load], a
        ei

; Take the drum sounds, swing and bass sound from set_beat.
load_beat:
        ld a, [set_beat]
        add a, a
        ld hl, tbl_styles + st_wave - st_tempo
        call add_16a
        ld de, st_wave
        ld b, BEAT_BYTES
        call copy_b
        ld a, [st_kit]
        ld b, a
        add a, a
        add a, a
        add a, a
        sub b
        ld hl, tbl_kits
        call add_8a             ; x56
        ld de, kit
        ld b, 56
        call copy_b
        ld a, [st_wave]
        swap a
        ld hl, tbl_waves
        rst ADD_HL_A
        di
        xor a
        ldh [rNR30], a          ; wave RAM may only be written with the channel off
        ld c, $30
        ld b, 16
.wave:
        ld a, [hl+]
        ldh [c], a
        inc c
        dec b
        jr nz, .wave
        ld a, $80
        ldh [rNR30], a
        ei
        ret

; Copy b bytes from hl to de.
copy_b:
        ld a, [hl+]
        ld [de], a
        inc de
        dec b
        jr nz, copy_b
        ret
