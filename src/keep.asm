; keep.asm: tunes kept in the cartridge's battery-backed RAM, and the line at the bottom that explains
; the buttons.
;
; A song follows entirely from its seed, so a tune is just the first TUNE_BYTES of the settings block.
; A slot is 16 bytes: a mark, the tune, a checksum. The mark is written last and rubbed out first, so
; switching off half way through loses at most that slot.

KEPT_RAM   equ $A000
KEPT_SLOTS equ 32
KEPT_MARK  equ $D1              ; change it if tunes from older versions would no longer make sense

; hl = slot a. Preserves bc, de.
slot_address:
        ld hl, KEPT_RAM
        jp add_16a

ram_on:
        ld a, $0A
        ld [$0000], a
        ret
ram_off:
        xor a
        ld [$0000], a
        ret

; hl = a tune -> a = its checksum, hl just past it. Clobbers b.
tune_checksum:
        ld b, TUNE_BYTES
        ld a, $5A
.add:
        add a, [hl]
        rlca
        inc hl
        dec b
        jr nz, .add
        ret

; c = slot -> z if it holds a tune, with hl on that tune. Preserves c.
check_slot:
        ld a, c
        call slot_address
        ld a, [hl+]
        cp KEPT_MARK
        ret nz
        push hl
        call tune_checksum
        cp [hl]
        pop hl
        ret nz
        ; Trust nothing that came off a battery: every setting must be one that exists.
        push hl
        ld de, .limits
        ld b, 8
.field:
        ld a, [de]
        inc de
        dec a
        cp [hl]
        inc hl
        jr c, .bad
        dec b
        jr nz, .field
        pop hl
        xor a
        ret
.bad:
        pop hl
        or 1
        ret
;            tempo octave scale density style beat drums key
.limits: db 8, 4, 8, 8, STYLE_COUNT, STYLE_COUNT, 3, 12

; Compare the tune at hl with the one playing: z if they are the same. Clobbers a, b, de, hl.
same_tune:
        ld de, tune
        ld b, TUNE_BYTES
.compare:
        ld a, [de]
        cp [hl]
        ret nz
        inc de
        inc hl
        dec b
        jr nz, .compare
        ret

; Start + A: keep this tune, or let it go if it is kept already.
keep_tune:
        ld a, [off_air]         ; nothing is playing yet
        or a
        ret nz
        call ram_on
        ld c, 0
.look:
        call check_slot
        jr nz, .different
        call same_tune
        jr z, .let_go
.different:
        inc c
        ld a, c
        cp KEPT_SLOTS
        jr nz, .look

        ld c, 0
.find_room:
        call check_slot
        jr nz, .room
        inc c
        ld a, c
        cp KEPT_SLOTS
        jr nz, .find_room
        call ram_off
        ld a, HINT_FULL
        jp show_hint
.room:
        ld a, c
        ld [kept_slot], a
        call slot_address
        push hl
        inc hl
        ld d, h
        ld e, l
        push de
        ld hl, tune
        ld b, TUNE_BYTES
        call copy_b
        pop hl
        call tune_checksum
        ld [hl], a
        pop hl
        ld [hl], KEPT_MARK
        call ram_off
        ld hl, tune
        ld de, kept_tune
        ld b, TUNE_BYTES
        call copy_b
        ld a, HINT_KEPT
        jp show_hint
.let_go:
        ld a, c
        ld [kept_slot], a
        call slot_address
        ld [hl], 0
        call ram_off
        ld hl, kept_tune        ; a seed is never 0, so this matches nothing
        ld b, TUNE_BYTES
        xor a
.forget:
        ld [hl+], a
        dec b
        jr nz, .forget
        ld a, HINT_LET_GO
        jp show_hint

; Start + B: play the next kept tune.
recall_tune:
        call ram_on
        ld a, [kept_slot]
        ld c, a
        ld b, KEPT_SLOTS
.look:
        inc c
        ld a, c
        cp KEPT_SLOTS
        jr c, .in_range
        ld c, 0
.in_range:
        push bc
        call check_slot
        pop bc
        jr z, .found
        dec b
        jr nz, .look
        call ram_off
        ld a, HINT_NONE_KEPT
        jp show_hint
.found:
        ld a, c
        ld [kept_slot], a
        ld de, kept_tune
        ld b, TUNE_BYTES
        call copy_b
        call ram_off

        ld a, [kept_tune + set_style - tune]
        ld [set_style], a
        call load_style
        ld hl, kept_tune
        ld de, tune
        ld b, song_key - tune
        call copy_b
        call load_beat
        call tempo_changed
        call set_program_clock  ; if the radio is on it lets the tune play
        ld a, [kept_tune + song_seed - tune]
        ld [rng], a
        ld a, [kept_tune + song_seed - tune + 1]
        ld [rng + 1], a
        call new_song
        ld a, [kept_tune + song_key - tune]
        ld [song_key], a
        call play_new_song
        ld a, HINT_RECALLED
        jp show_hint

; ── The bottom line ─────────────────────────────────────────────────────────
NO_MESSAGE equ $FF

; a = HINT_*: say it now, for a couple of seconds.
show_hint:
        ld [hint_message], a
        ld a, 150
        ld [hint_clock], a
        ret

draw_hint:
        ld hl, hint_clock
        dec [hl]
        jr nz, .same
        ld [hl], 240            ; time for the next page
        ld a, NO_MESSAGE
        ld [hint_message], a
        ld hl, hint_page
        inc [hl]
        ld a, [hl]
        cp HINT_PAGES
        jr c, .same
        ld [hl], 0
.same:
        ld a, [hint_message]
        cp NO_MESSAGE
        jr nz, .chosen
        ld a, [hint_page]
        or a
        jr nz, .chosen
        ld a, [radio_on]        ; Select does something else then
        or a
        jr z, .chosen
        ld a, HINT_RETUNE
.chosen:
        push af
        ld hl, txt_hints
        ld de, panel_tiles + 140
        ld b, 20
        call put_text
        pop af
        ld de, panel_tiles + 140 + 11
        ld b, 9
        cp HINT_BEAT
        jr z, .beat
        cp HINT_DRUMS
        jr z, .drums
        cp HINT_RADIO
        jr z, .radio
        cp HINT_KEPT            ; this and the next two name a slot
        ret c
        cp HINT_KEPT + 3
        ret nc
        ld a, [kept_slot]
        inc a
        ld b, CHAR_1 - 1
.tens:
        cp 10
        jr c, .units
        sub 10
        inc b
        jr .tens
.units:
        add a, CHAR_1 - 1
        ld [panel_tiles + 140 + 18], a
        ld a, b
        ld [panel_tiles + 140 + 17], a
        ret
.beat:
        ld a, [set_beat]
        ld hl, txt_beats
        jp put_text
.drums:
        ld a, [set_drums]
        ld hl, txt_drums
        jp put_text
.radio:
        ld a, [radio_on]        ; off, picture, playing
        ld hl, view
        add a, [hl]
        ld hl, txt_radio
        jp put_text

; The heart after the beat lights: is this a kept tune?
draw_heart:
        ld hl, kept_tune
        call same_tune
        ld a, TILE_HEART
        jr z, .put
        xor a
.put:
        ld [panel_tiles + 17], a
        ret
