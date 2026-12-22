; player.asm: turns the current pattern buffer into sound.
;
; play_step runs once per sixteenth note, from the timer. It applies everything that should be
; heard at once: density, scale, octave, key and mutes are all resolved here, per note.
; mod_tick runs once per frame, from VBlank, and shapes the notes that are ringing: vibrato, duty,
; one-voice chords, bass decay and the drums' pitch sweeps.

init_sound:
        ld a, $80
        ldh [rNR52], a
        ld a, $77
        ldh [rNR50], a
        ld a, $08               ; volume 0 with the DAC on, so notes start and stop without a pop
        ldh [rNR12], a
        ldh [rNR22], a
        ldh [rNR42], a
        xor a
        ldh [rNR10], a
        ret

; ── Timer interrupt: twelve ticks to a sixteenth ───────────────────────────────
timer_isr:
        push af
        ld a, [tick]
        dec a
        ld [tick], a
        jr z, .step
        pop af
        reti
.step:
        push bc
        push de
        push hl
        ld a, 1
        ld [audio_busy], a
        ei                      ; let VBlank through: its video writes cannot wait
        call play_step
.played:
        ld a, [mod_pending]
        or a
        jr z, .done
        xor a
        ld [mod_pending], a
        call mod_tick
.done:
        di
        xor a
        ld [audio_busy], a
        pop hl
        pop de
        pop bc
        pop af
        reti

play_step:
        ; Advance, changing buffers at the bar line or when a reroll asks for it.
        ld a, [restart_bar]
        or a
        jr nz, .restart
        ld a, [step]
        inc a
        and 15
        ld [step], a
        jr nz, .same_bar
        ld a, [next_ready]
        or a
        jr z, .same_bar         ; nothing newer: repeat the bar rather than stop
        ld a, [off_air]
        or a
        jr nz, .same_bar        ; only a restart ends the static
.restart:
        xor a
        ld [step], a
        ld [restart_bar], a
        ld [next_ready], a
        ld a, [off_air]         ; the station has been found
        or a
        call nz, end_static
        ld a, [play_buf]
        xor 64
        ld [play_buf], a
        ld a, [next_section]
        ld [cur_section], a
        ld a, [next_bar]
        ld [cur_bar], a
        ld a, [song_key]
        ld [key], a
.same_bar:
        ; Swing: on-beat sixteenths last longer, off-beat ones shorter.
        ld a, [st_swing]
        ld b, a
        ld a, [step]
        rra
        ld a, TICKS_PER_STEP
        jr c, .off_beat
        add a, b
        jr .set_tick
.off_beat:
        sub b
.set_tick:
        ld [tick], a

        ; Glide towards the chosen tempo.
        ldh a, [rTMA]
        ld b, a
        ld a, [tma_target]
        sub b
        jr z, .tempo_done
        jr c, .slower
        cp 6
        jr c, .set_tempo
        ld a, 6
        jr .set_tempo
.slower:
        cp -6
        jr nc, .set_tempo
        ld a, -6
.set_tempo:
        add a, b
        ldh [rTMA], a
.tempo_done:

        ; Effective density: the listener's setting, leaned on by the section.
        ld a, [cur_section]
        add a, a
        add a, a
        add a, a
        ld hl, tbl_sections + 2
        rst LOOKUP
        ld b, a
        ld a, [set_density]
        add a, b
        bit 7, a
        jr z, .not_negative
        xor a
.not_negative:
        cp 8
        jr c, .not_over
        ld a, 7
.not_over:
        ld [density], a
        srl a
        ld [tier], a

        ld a, [step]
        and 3
        jr nz, .not_beat
        ld a, 7
        ld [beat_pulse], a
.not_beat:

        ld a, [play_buf]
        rlca
        rlca                    ; 0 or 64 -> 0 or 1
        ld hl, buf_harm_role
        rst LOOKUP
        ld [harm_role], a

        ld a, [off_air]
        or a
        ret nz

        ; One pattern byte per voice.
        ld h, high(patterns)
        ld a, [play_buf]
        ld b, a
        ld a, [step]
        or b
        ld l, a
        ld a, [hl]
        push hl
        or a
        call nz, play_lead
        pop hl
        ld a, l
        add a, 16
        ld l, a
        ld a, [hl]
        push hl
        or a
        call nz, play_harmony
        pop hl
        ld a, l
        add a, 16
        ld l, a
        ld a, [hl]
        push hl
        or a
        call nz, play_bass
        pop hl
        ld a, l
        add a, 16
        ld l, a
        ld a, [hl]
        or a
        jp nz, play_drum
        ret

; a = pattern byte. Returns carry set if its density level is not reached. Preserves c.
note_gated:
        rlca
        rlca
        and 3
        ld b, a
        ld a, [tier]
        cp b
        ret

; a = pattern byte -> a = semitones above G1, before any octave shift. Clobbers b, hl.
pitch_of:
        and $1F
        dec a
        ld b, a
        ld a, [set_scale]
        swap a
        add a, a                ; x32
        or b
        ld hl, tbl_scale_semis
        rst LOOKUP
        ld b, a
        ld a, [key]
        add a, b
        ret

; a = note index -> de = period. Clobbers a, hl.
period_of:
        ld d, a
        ld hl, tbl_period_lo
        rst LOOKUP
        ld e, a
        ld a, d
        ld hl, tbl_period_hi
        rst LOOKUP
        ld d, a
        ret

; ── Lead: pulse A ───────────────────────────────────────────────────────────
play_lead:
        ld c, a
        ld a, [set_mutes]
        bit V_LEAD, a
        ret nz
        ld a, c
        cp NOTE_OFF
        jp z, silence_lead
        call note_gated
        ret c
        ld a, c
        call pitch_of
        ld b, a
        ld a, [set_octave]
        ld hl, tbl_octave_lead
        rst LOOKUP
        add a, b
        ld d, a
        call roll_position
        ld [v1_y], a
        ld a, d
        call period_of
        ld hl, v1_period
        ld a, e
        ld [hl+], a
        ld [hl], d

        xor a
        ld [v1_age], a
        ld [v1_phase], a
        ld a, [st_lead_vib]
        ld [v1_vib], a
        ld a, [st_lead_duty1]
        ld [v1_duty], a
        ld a, [st_lead_duty0]
        ldh [rNR11], a
        ld a, [st_lead_env]
        bit 5, c
        jr nz, .accented
        sub $20                 ; off the beat: two notches quieter
.accented:
        ldh [rNR12], a
        ld hl, v1_level
        call start_level
        ld a, e
        ldh [rNR13], a
        ld a, d
        or $80
        ldh [rNR14], a
        ret

; a = envelope byte, hl = the voice's level field. Mirrors the hardware envelope in RAM so the
; screen can follow it (64 Hz steps against 60 Hz frames is close enough to look right).
start_level:
        ld b, a
        swap a
        and $0F
        ld [hl+], a
        ld a, b
        and 7
        ld [hl+], a
        ld [hl], a
        ret

silence_lead:
        ld a, $08
        ldh [rNR12], a
        ld a, $80
        ldh [rNR14], a
        xor a
        ld [v1_level], a
        ret

; ── Harmony: pulse B ────────────────────────────────────────────────────────
play_harmony:
        ld c, a
        ld a, [set_mutes]
        bit V_HARM, a
        ret nz
        ld a, c
        cp NOTE_OFF
        jp z, silence_harmony
        call note_gated
        ret c

        ld a, [harm_role]
        cp ROLE_STAB
        jr nz, .single
        ; One voice plays the whole triad by cycling through it every frame.
        ld a, c
        add a, 2
        ld de, v2_chord + 2
        call .chord_tone
        ld a, c
        add a, 4
        ld de, v2_chord + 4
        call .chord_tone
.single:
        ld a, c
        ld de, v2_chord
        call .chord_tone
        call roll_position
        ld [v2_y], a
        ld hl, v2_chord
        ld a, [hl+]
        ld d, [hl]
        ld e, a
        ld hl, v2_period
        ld a, e
        ld [hl+], a
        ld [hl], d

        xor a
        ld [v2_age], a
        ld [v2_phase], a
        ld a, [harm_role]
        add a, a
        add a, a
        ld hl, tbl_harmony_voices
        rst ADD_HL_A
        ld a, [hl+]
        ld b, a
        ld a, [hl+]
        ldh [rNR21], a
        ld a, [hl+]
        ld [v2_duty], a
        ld a, [hl]
        ld [v2_vib], a
        ld a, b
        ldh [rNR22], a
        ld hl, v2_level
        call start_level
        ld a, e
        ldh [rNR23], a
        ld a, d
        or $80
        ldh [rNR24], a
        ret

; a = pattern byte, de = where to store its period. Returns the note index in a.
.chord_tone:
        push de
        call pitch_of
        ld b, a
        ld a, [set_octave]
        ld hl, tbl_octave_harm
        rst LOOKUP
        add a, b
        cp 128
        jr nc, .fold
        cp LOWEST_PULSE_NOTE
        jr nc, .in_range
.fold:
        add a, 12               ; below what a pulse channel can reach: up an octave
.in_range:
        push af
        call period_of
        pop af
        pop hl
        ld [hl], e
        inc hl
        ld [hl], d
        ret

silence_harmony:
        ld a, $08
        ldh [rNR22], a
        ld a, $80
        ldh [rNR24], a
        xor a
        ld [v2_level], a
        ret

; ── Bass: wave channel ──────────────────────────────────────────────────────
play_bass:
        ld c, a
        ld a, [set_mutes]
        bit V_BASS, a
        ret nz
        ld a, c
        cp NOTE_OFF
        jr z, silence_bass
        call note_gated
        ret c
        ld a, c
        call pitch_of
        ld b, a
        ld a, [set_octave]
        ld hl, tbl_octave_bass
        rst LOOKUP
        add a, b
        ld d, a
        call roll_position
        ld [v3_y], a
        ld a, d
        add a, 12               ; the wave channel sounds an octave below its period
        call period_of
        xor a
        ld [v3_age], a
        ld a, 15
        ld [v3_level], a
        ld a, $20               ; full volume
        ldh [rNR32], a
        ld a, e
        ldh [rNR33], a
        ld a, d
        or $80
        ldh [rNR34], a
        ret

silence_bass:
        xor a
        ldh [rNR32], a
        ld [v3_level], a
        ret

; ── Drums: noise channel ────────────────────────────────────────────────────
play_drum:
        ld c, a
        ld a, [set_mutes]
        bit V_DRUM, a
        ret nz
        ld a, c
        swap a
        and 7
        ld b, a
        ld a, [density]
        cp b
        ret c
        ld a, c
        and 7
        ld [v4_sound], a
        dec a
        add a, a
        add a, a
        add a, a
        ld hl, kit
        rst ADD_HL_A
        ld a, [hl+]
        bit 3, c
        jr z, .loud
        ld b, a                 ; played softly: half the volume, the same fade
        and $E0
        srl a
        ld d, a
        ld a, b
        and $0F
        or d
.loud:
        ldh [rNR42], a
        ld b, a
        ld a, [hl]
        ldh [rNR43], a
        ld a, $80
        ldh [rNR44], a
        ld a, 4
        rst LOOKUP
        ld [v4_colour], a
        xor a
        ld [v4_age], a
        ld a, b
        ld hl, v4_level
        jp start_level

silence_drums:
        ld a, $08
        ldh [rNR42], a
        ld a, $80
        ldh [rNR44], a
        xor a
        ld [v4_level], a
        ret

; Silence every voice whose mute bit is set. Preserves c, de.
silence_muted:
        ld a, [set_mutes]
; The same for the voices whose bits are set in a.
silence_voices:
        ld b, a
        bit V_LEAD, b
        call nz, silence_lead
        bit V_HARM, b
        call nz, silence_harmony
        bit V_BASS, b
        call nz, silence_bass
        bit V_DRUM, b
        call nz, silence_drums
        ret

; ── Per-frame shaping ───────────────────────────────────────────────────────
VIBRATO_DELAY equ 14

mod_tick:
        ld a, [off_air]
        or a
        jp nz, static
        ; Lead
        ld hl, v1_level
        ld a, [hl]
        or a
        jr z, .lead_done
        call decay_level
        ld hl, v1_age
        inc [hl]
        jr nz, .lead_age_ok
        dec [hl]
.lead_age_ok:
        ld a, [hl]
        cp 3
        jr nz, .lead_duty_ok
        ld a, [v1_duty]
        ldh [rNR11], a
.lead_duty_ok:
        ld a, [v1_age]
        cp VIBRATO_DELAY
        jr c, .lead_done
        ld hl, v1_period
        call vibrato
        jr z, .lead_done
        ld a, e
        ldh [rNR13], a
        ld a, d
        ldh [rNR14], a
.lead_done:

        ; Harmony
        ld hl, v2_level
        ld a, [hl]
        or a
        jr z, .harm_done
        call decay_level
        ld hl, v2_age
        inc [hl]
        jr nz, .harm_age_ok
        dec [hl]
.harm_age_ok:
        ld a, [hl]
        cp 3
        jr nz, .harm_duty_ok
        ld a, [v2_duty]
        ldh [rNR21], a
.harm_duty_ok:
        ld a, [harm_role]
        cp ROLE_STAB
        jr nz, .harm_vibrato
        ld a, [v2_phase]        ; next tone of the triad
        add a, 2
        cp 6
        jr c, .chord_ok
        xor a
.chord_ok:
        ld [v2_phase], a
        ld hl, v2_chord
        rst ADD_HL_A
        ld a, [hl+]
        ldh [rNR23], a
        ld a, [hl]
        ldh [rNR24], a
        jr .harm_done
.harm_vibrato:
        ld a, [v2_age]
        cp VIBRATO_DELAY
        jr c, .harm_done
        ld hl, v2_period
        call vibrato
        jr z, .harm_done
        ld a, e
        ldh [rNR23], a
        ld a, d
        ldh [rNR24], a
.harm_done:

        ; Bass: the wave channel has no envelope, so step its volume down 100-50-25 %.
        ld a, [v3_level]
        or a
        jr z, .bass_done
        ld hl, v3_age
        inc [hl]
        jr nz, .bass_age_ok
        dec [hl]
.bass_age_ok:
        ld a, [st_decay]
        ld b, a
        cp [hl]
        jr nz, .not_half
        ld a, $40
        ldh [rNR32], a
        ld a, 8
        ld [v3_level], a
.not_half:
        ld a, b
        add a, a
        add a, b
        cp [hl]
        jr nz, .bass_done
        ld a, $60
        ldh [rNR32], a
        ld a, 4
        ld [v3_level], a
.bass_done:

        ; Drums: a new noise pitch on each of the first four frames.
        ld a, [v4_level]
        or a
        jr z, .drums_done
        ld hl, v4_level
        call decay_level
        ld hl, v4_age
        ld a, [hl]
        cp 3
        jr nc, .drums_done
        inc a
        ld [hl], a
        ld b, a
        ld a, [v4_sound]
        dec a
        add a, a
        add a, a
        add a, a
        inc a
        add a, b
        ld hl, kit
        rst LOOKUP
        ldh [rNR43], a
.drums_done:

fade_pulse:
        ld hl, beat_pulse
        ld a, [hl]
        or a
        ret z
        dec [hl]
        ret

; Between stations: crackle on the noise channel, and a faint whistle that slides with the needle.
static:
        ldh a, [rDIV]
        ld b, a
        and $13
        or $10
        ldh [rNR43], a
        ld a, [off_air]
        dec a
        jr nz, .started
        ld a, $58               ; first frame: steady hiss
        ldh [rNR42], a
        ld a, $80
        ldh [rNR44], a
        ldh [rNR11], a
        ld a, $18
        ldh [rNR12], a
        ld a, 2
        ld [off_air], a
        ld a, $87
        ldh [rNR14], a
.started:
        ld a, [needle]
        ld c, a
        ld a, b
        and 3
        add a, c
        ldh [rNR13], a
        jr fade_pulse

end_static:
        xor a
        ld [off_air], a
        ld a, 1 << V_LEAD | 1 << V_DRUM
        jp silence_voices

; hl = level field, followed by pace and its countdown.
decay_level:
        inc hl
        ld a, [hl+]
        or a
        ret z
        dec [hl]
        ret nz
        ld [hl], a
        dec hl
        dec hl
        dec [hl]
        ret

; hl = period field, followed by depth and phase. Returns z if there is no vibrato, otherwise
; de = this frame's period.
vibrato:
        ld a, [hl+]
        ld e, a
        ld a, [hl+]
        ld d, a
        ld a, [hl+]
        or a
        ret z
        ld c, a
        ld a, [hl]
        add a, 24               ; a cycle takes 256/24 frames: about 5.6 Hz
        ld [hl], a
        swap a
        rrca
        and 7
        ld b, a
        ld a, c
        dec a
        add a, a
        add a, a
        add a, a
        add a, b
        ld hl, vibrato_shapes
        rst LOOKUP
        ld l, a                 ; sign-extend into hl
        rlca
        sbc a, a
        ld h, a
        add hl, de
        ld d, h
        ld e, l
        ld a, d
        and 7
        ld d, a
        or 1                    ; clear z
        ret

vibrato_shapes:
        db 0, 1, 1, 1, 0, -1, -1, -1
        db 0, 1, 2, 1, 0, -1, -2, -1
