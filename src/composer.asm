; composer.asm: writes the music, one bar at a time, ahead of the player.
;
; A song is two themes (A for verses, B for choruses) arranged by tbl_sections. A theme is only
; eight small choices: a chord progression, two rhythms, two melodic contours, a phrase form, an
; arc and an arpeggio figure. Every bar is a pure function of the theme, the position and the
; current style and scale, which gives the music its memory (motifs come back) and lets a bar be
; recomposed in place when the listener changes scale or style mid-phrase.

NEW_SONG_FIELDS equ 8

; Draw fresh material for a new song.
new_song:
        ld hl, theme_a
        call new_theme
        ld hl, theme_b
        call new_theme
        ld a, [theme_a]         ; the chorus needs its own chords
        ld b, a
        ld a, [theme_b]
        cp b
        jr nz, .progressions_ok
        inc a
        and 7
        ld [theme_b], a
.progressions_ok:
        call random             ; modulate by 1-11 semitones, so the key always changes
        and 15
        cp 11
        jr c, .key_ok
        sub 5
.key_ok:
        inc a
        ld b, a
        ld a, [song_key]
        add a, b
        cp 12
        jr c, .key_wrapped
        sub 12
.key_wrapped:
        ld [song_key], a
        ret

new_theme:
        ld de, theme_masks
        ld b, NEW_SONG_FIELDS
.field:
        call random
        ld c, a
        ld a, [de]
        inc de
        and c
        ld [hl+], a
        dec b
        jr nz, .field
        ; The two rhythms and the two contours must differ or the form collapses.
        ld de, -7
        add hl, de              ; rhythm a
        ld a, [hl+]
        cp [hl]
        jr nz, .rhythms_ok
        xor 5
        ld [hl], a
.rhythms_ok:
        inc hl                  ; contour a
        ld a, [hl+]
        cp [hl]
        ret nz
        xor 9
        ld [hl], a
        ret

;            prog rhythm  contour form arc figure
theme_masks: db 7, 7, 7, 15, 15, 3, 3, 7

; ── Position ────────────────────────────────────────────────────────────────
; Called every frame: once the current bar is three quarters over, write the next one. Waiting that
; long keeps the next bar faithful to whatever the listener has just changed.
compose_ahead:
        ld a, [next_ready]
        or a
        ret nz
        ld a, [step]
        cp 12
        ret c

        ld a, [cur_section]
        ld c, a
        add a, a
        add a, a
        add a, a
        ld hl, tbl_sections
        rst LOOKUP
        ld b, a                 ; bars in this section
        ld a, [cur_bar]
        inc a
        cp b
        jr c, .same_section
        inc c
        ld a, c
        cp SECTION_COUNT
        jr c, .same_song
        call new_song
        ld c, 0
.same_song:
        ld a, c
        cp MUTATE_SECTION
        call z, mutate_theme_a
        xor a
.same_section:
        ld [next_bar], a
        ld a, c
        ld [next_section], a
        call compose_next_position
        ld a, 1
        ld [next_ready], a
        ret

; The second verse keeps the tune's opening but answers it differently.
mutate_theme_a:
        call random
        and 15
        ld [theme_a + 4], a
        call random
        and 7
        ld [theme_a + 2], a
        ret

compose_next_position:
        ld a, [next_section]
        ld [c_section], a
        ld a, [next_bar]
        ld [c_bar], a
        jr compose

; Rewrite the bar now playing with the current style and scale, and swap it in mid-bar.
recompose:
        ld a, [restart_bar]
        or a
        jr nz, compose_next_position    ; a reroll is about to cut in: rewrite that bar instead
        ld [next_ready], a
        ld a, [cur_section]
        ld [c_section], a
        ld a, [cur_bar]
        ld [c_bar], a
        call compose
        di
        ld a, [play_buf]
        ld b, a
        ld a, [c_buf]
        cp b                    ; equal only if the player changed bars while we were composing
        jr z, .stale
        ld [play_buf], a
.stale:
        ei
        ret

; ── One bar ─────────────────────────────────────────────────────────────────
compose:
        ld a, [play_buf]
        xor 64
        ld [c_buf], a

        ld a, [c_section]
        add a, a
        add a, a
        add a, a
        ld hl, tbl_sections
        rst ADD_HL_A
        ld de, c_bars
        ld b, 8
        call copy_b
        ld hl, theme_a
        ld a, [c_theme]
        or a
        jr z, .theme_ok
        ld hl, theme_b
.theme_ok:
        ld de, c_prog
        ld b, 8
        call copy_b

        call find_chords

        ld h, high(patterns)
        ld a, [c_buf]
        ld l, a
        ld b, 64
        xor a
.clear:
        ld [hl+], a
        dec b
        jr nz, .clear

        ld a, [c_voices]
        bit V_LEAD, a
        call nz, compose_lead
        ld a, [c_voices]
        bit V_HARM, a
        call nz, compose_harmony
        ld a, [c_voices]
        bit V_BASS, a
        call nz, compose_bass
        ld a, [c_voices]
        bit V_DRUM, a
        call nz, compose_drums
        ret

; Chords for this bar and the root that follows it. A section's last bar is the scale's
; two-chord turnaround, everything else comes from the theme's four-bar loop.
find_chords:
        ld a, [c_bar]
        call chord_at
        ld a, b
        ld [c_chord0], a
        ld a, c
        ld [c_chord1], a
        ld a, [c_bar]
        inc a
        ld hl, c_bars
        cp [hl]
        jr c, .inside
        xor a                   ; the next section opens on the tonic, near enough always
        ld [c_chord_next], a
        ret
.inside:
        call chord_at
        ld a, b
        ld [c_chord_next], a
        ret

; a = bar -> b, c = roots for its two halves.
chord_at:
        ld d, a
        ld a, [c_bars]
        dec a
        cp d
        ld a, [set_scale]
        jr z, .turnaround
        swap a
        add a, a                ; x32
        ld b, a
        ld a, [c_prog]
        add a, a
        add a, a
        or b
        ld b, a
        ld a, d
        and 3
        or b
        ld hl, tbl_progressions
        rst LOOKUP
        ld b, a
        ld c, a
        ret
.turnaround:
        add a, a
        ld hl, tbl_turnaround
        rst ADD_HL_A
        ld a, [hl+]
        ld b, a
        ld c, [hl]
        ret

; a = root of the chord sounding at c_step. Clobbers nothing else.
chord_now:
        ld a, [c_step]
        cp 8
        ld a, [c_chord0]
        ret c
        ld a, [c_chord1]
        ret

; hl = where voice b's byte for c_step goes. Clobbers a.
pattern_slot:
        ld a, b
        swap a
        ld l, a
        ld a, [c_buf]
        or l
        ld l, a
        ld a, [c_step]
        or l
        ld l, a
        ld h, high(patterns)
        ret

; Pull the degree in e to the nearest tone of the chord at c_step. Clobbers a, d, hl.
snap_to_chord:
        call chord_now
        ld d, a
        ld a, e
        sub d
        add a, 7
.mod7:
        sub 7
        jr nc, .mod7
        add a, 7
        ld hl, chord_snap
        rst LOOKUP
        add a, e
        ld e, a
        ret
;                 distance above the root: 0  1  2  3  4  5  6
chord_snap:     db                         0, -1, 0, -1, 0, -1, 1

; Pull a passing note in e onto the scale's melodic subset. Clobbers a, d, hl.
snap_to_scale:
        ld a, e
.mod7:
        sub 7
        jr nc, .mod7
        add a, 7
        ld d, a
        ld a, [set_scale]
        add a, a
        add a, a
        add a, a
        or d
        ld hl, tbl_scale_snap
        rst LOOKUP
        add a, e
        ld e, a
        ret

; ── Lead ────────────────────────────────────────────────────────────────────
LEAD_CENTRE equ 14              ; two octaves above the bass's tonic
LEAD_TOP    equ 27

compose_lead:
        ; Which motif is this bar, and is it a varied restatement?
        ld a, [c_form]
        add a, a
        add a, a
        add a, a
        ld b, a
        ld a, [c_bar]
        or b
        ld hl, tbl_forms
        rst LOOKUP
        ld c, a
        and 4
        ld [c_variant], a
        ld a, c
        and 3
        ld c, a                 ; 0 motif a, 1 motif b, 2 half cadence, 3 full cadence

        cp 2
        jr nc, .cadence
        ld a, [c_rhythm_a]
        bit 0, c
        jr z, .rhythm
        ld a, [c_rhythm_b]
.rhythm:
        ld b, a
        ld a, [st_rhythm]       ; bank of eight
        add a, a
        add a, a
        add a, a
        or b
        ld hl, tbl_rhythms
        jr .have_rhythm
.cadence:
        ld a, [c_rhythm_a]
        and 3
        bit 0, c
        jr z, .half
        add a, 4
.half:
        ld hl, tbl_cadences
.have_rhythm:
        call add_16a
        ld a, l
        ld [c_rhythm_ptr], a
        ld a, h
        ld [c_rhythm_ptr + 1], a

        ld a, [c_contour_a]
        bit 0, c
        jr z, .contour
        ld a, [c_contour_b]
.contour:
        call contour_at
        ld a, l
        ld [c_contour_ptr], a
        ld a, h
        ld [c_contour_ptr + 1], a
        ld a, [c_contour_b]
        bit 0, c
        jr z, .contour2
        ld a, [c_contour_a]
.contour2:
        call contour_at
        ld a, l
        ld [c_contour2_ptr], a
        ld a, h
        ld [c_contour2_ptr + 1], a

        ld a, [c_arc]
        add a, a
        add a, a
        add a, a
        ld b, a
        ld a, [c_bar]
        or b
        ld hl, tbl_arcs
        rst LOOKUP
        ld b, a
        ld a, [c_lift]
        add a, b
        add a, LEAD_CENTRE
        ld [c_anchor], a

        xor a
        ld [c_step], a
.step:
        ld a, [c_rhythm_ptr]
        ld l, a
        ld a, [c_rhythm_ptr + 1]
        ld h, a
        ld a, [c_step]
        rst ADD_HL_A
        ld a, [hl+]
        or a
        jp z, .next
        ld c, a
        cp NOTE_OFF
        jp z, .write
        and $C0
        ld [c_level], a
        ld a, [hl+]             ; c = 0 if the next two steps are empty: a note long enough that it
        or [hl]                 ;     had better belong to the chord
        ld c, a

        ; Degree = anchor + contour, moving in eighths, with sixteenths as upper neighbours.
        ld a, [c_step]
        ld b, a
        and 8
        ld d, a
        ld a, [c_variant]
        or a
        jr z, .own_contour
        ld a, d
        or a
        jr z, .own_contour
        ld a, [c_contour2_ptr]
        ld l, a
        ld a, [c_contour2_ptr + 1]
        jr .contour_ready
.own_contour:
        ld a, [c_contour_ptr]
        ld l, a
        ld a, [c_contour_ptr + 1]
.contour_ready:
        ld h, a
        ld a, b
        srl a
        rst LOOKUP
        ld e, a
        ld a, b
        and 1
        add a, e
        ld e, a
        ld a, [c_anchor]
        add a, e
        ld e, a
        ld hl, c_shape_last     ; which way is the contour heading?
        sub [hl]
        ld [hl], e
        ld [c_heading], a

        ld a, b                 ; half-bars and long notes carry the harmony
        and 7
        jr z, .structural
        ld a, c
        or a
        jr z, .structural
        call snap_to_scale
        jr .snapped
.structural:
        call snap_to_chord
        ; Snapping can flatten a moving line into repeated notes. If the contour moved and the
        ; note did not, go on to the next chord tone in that direction.
        ld a, [c_lead_last]
        cp e
        jr nz, .snapped
        ld a, [c_heading]
        or a
        jr z, .snapped
        rlca
        ld a, 2
        jr nc, .push_on
        ld a, -2
.push_on:
        add a, e
        ld e, a
        call snap_to_chord
.snapped:
        ld a, e
        cp LEAD_TOP + 1
        jr c, .in_range
        sub 7
.in_range:
        ld [c_lead_last], a
        inc a
        ld c, a
        ld a, b
        and 3
        jr nz, .no_accent
        set 5, c
.no_accent:
        ld a, [c_level]
        or c
        ld c, a
.write:
        ld b, V_LEAD
        call pattern_slot
        ld [hl], c
.next:
        ld a, [c_step]
        inc a
        ld [c_step], a
        cp 16
        jp nz, .step
        ret

; hl += 16 * a
add_16a:
        push de
        swap a
        ld d, a
        and $0F
        ld e, a
        ld a, d
        and $F0
        ld d, e
        ld e, a
        add hl, de
        pop de
        ret

; a = contour number -> hl. Clobbers a.
contour_at:
        add a, a
        add a, a
        add a, a
        ld hl, tbl_contours
        rst ADD_HL_A
        ret

; ── Harmony ─────────────────────────────────────────────────────────────────
compose_harmony:
        ld a, [c_chorus]
        ld hl, st_harm_role
        rst LOOKUP
        ld c, a
        ld a, [c_buf]
        rlca
        rlca
        ld hl, buf_harm_role
        rst ADD_HL_A
        ld [hl], c
        ld a, c
        cp ROLE_ECHO
        jp z, harmony_echo
        cp ROLE_COUNTER
        jp z, harmony_counter
        cp ROLE_PAD
        jr z, harmony_pad

; ARP and STAB: a rhythm, filled with an arpeggio figure or with whole chords.
harmony_rhythmic:
        ld a, [c_chorus]
        ld hl, st_harm_rhythm
        rst LOOKUP
        ld hl, tbl_harmony_rhythms
        call add_16a
        xor a
.step:
        ld [c_step], a
        ld a, [hl+]
        push hl
        or a
        jr z, .next
        ld c, a
        cp NOTE_OFF
        jr z, .write
        and $C0
        ld c, a
        ; Root in the octave under the lead: degrees 4-10.
        call chord_now
        cp 4
        jr nc, .low
        add a, 7
.low:
        ld e, a
        ld a, [c_chorus]
        ld hl, st_harm_role
        rst LOOKUP
        cp ROLE_ARP
        jr nz, .have_degree
        ld a, [c_figure]
        add a, a
        add a, a
        add a, a
        ld b, a
        ld a, [c_step]          ; eighths walk the figure; sixteenths dart ahead of it
        srl a
        jr nc, .on_eighth
        add a, 3
.on_eighth:
        and 7
        or b
        ld hl, tbl_arp_figures
        rst LOOKUP
        add a, e
        ld e, a
.have_degree:
        ld a, e
        inc a
        or c
        ld c, a
.write:
        ld b, V_HARM
        call pattern_slot
        ld [hl], c
.next:
        pop hl
        ld a, [c_step]
        inc a
        cp 16
        jr nz, .step
        ret

; PAD: two long chord tones, the inner voice moving as little as it can.
harmony_pad:
        xor a
        ld [c_step], a
        ld e, 11
        call snap_to_chord
        ld c, 0
        call .put
        ld a, 8
        ld [c_step], a
        ld e, 13
        call snap_to_chord
        ld a, [c_chord0]        ; a new chord always sounds; otherwise the move is an ornament
        ld b, a
        ld a, [c_chord1]
        cp b
        ld c, 0
        jr nz, .put
        ld c, 1 << 6
.put:
        ld a, e
        inc a
        or c
        ld c, a
        ld b, V_HARM
        call pattern_slot
        ld [hl], c
        ret

; ECHO: the lead again, three sixteenths late.
harmony_echo:
        ld h, high(patterns)
        ld d, h
        ld a, [c_buf]
        ld l, a                 ; lead row
        add a, 16 + 3
        ld e, a                 ; harmony row, three steps in
        ld b, 13
.copy:
        ld a, [hl+]
        ld [de], a
        inc e
        dec b
        jr nz, .copy
        ; The first three steps echo the end of the bar before, which is still in the other buffer.
        ld a, [c_buf]
        ld b, a
        xor 64
        add a, 13
        ld l, a
        ld a, b
        add a, 16
        ld e, a
        ld b, 3
        jp copy_b

; COUNTER: shadows the lead a third or more below, on chord tones where it matters.
harmony_counter:
        xor a
.step:
        ld [c_step], a
        ld b, V_LEAD
        call pattern_slot
        ld a, [hl]
        or a
        jr z, .next
        ld c, a
        cp NOTE_OFF
        jr z, .write
        and $1F
        sub 3                   ; undo the +1, then down two degrees
        ld e, a
        bit 5, c
        jr z, .passing
        call snap_to_chord
        ; Snapping may have moved up to a step from the lead; drop to the chord tone beneath.
        ld a, c
        and $1F
        sub e
        cp 3
        jr nc, .have_degree
        dec e
        dec e
        call snap_to_chord
        jr .have_degree
.passing:
        call snap_to_scale
.have_degree:
        ld a, c
        and $E0
        ld c, a
        ld a, e
        inc a
        or c
        ld c, a
.write:
        ld b, V_HARM
        call pattern_slot
        ld [hl], c
.next:
        ld a, [c_step]
        inc a
        cp 16
        jr nz, .step
        ret

; ── Bass ────────────────────────────────────────────────────────────────────
compose_bass:
        ld a, [set_style]
        add a, a
        ld b, a
        ld a, [c_chorus]
        or b
        ld hl, tbl_bass
        call add_16a
        xor a
.step:
        ld [c_step], a
        ld a, [hl+]
        push hl
        or a
        jr z, .next
        ld c, a
        cp NOTE_OFF
        jr z, .write
        call chord_now
        ld e, a
        ld a, c
        and 7
        cp 5
        jr z, .approach
        ld hl, bass_intervals - 1
        rst LOOKUP
        add a, e
        ld e, a
        jr .have_degree
.approach:                      ; one scale step short of where the next bar begins
        ld a, [c_chord_next]
        cp e
        jr z, .have_degree
        jr c, .from_above
        dec a
        ld e, a
        jr .have_degree
.from_above:
        inc a
        ld e, a
.have_degree:
        ld a, c
        and $C0
        ld c, a
        ld a, e
        inc a
        or c
        ld c, a
.write:
        ld b, V_BASS
        call pattern_slot
        ld [hl], c
.next:
        pop hl
        ld a, [c_step]
        inc a
        cp 16
        jr nz, .step
        ret

;               root fifth third octave
bass_intervals: db 0, 4, 2, 7

; ── Drums ───────────────────────────────────────────────────────────────────
compose_drums:
        ld a, [set_style]
        add a, a
        ld b, a
        ld a, [c_chorus]
        or b
        ld hl, tbl_drums
        call add_16a
        ld d, high(patterns)
        ld a, [c_buf]
        add a, 16 * V_DRUM
        ld e, a
        ld b, 16
        call copy_b

        ld a, [c_bar]           ; a fill to lead out of the section
        inc a
        ld hl, c_bars
        cp [hl]
        ret nz
        ld a, [c_figure]
        and 3
        add a, a
        add a, a
        add a, a
        ld hl, tbl_fills
        rst ADD_HL_A
        ld a, [c_buf]
        add a, 16 * V_DRUM + 8
        ld e, a
        ld b, 8
        jp copy_b
