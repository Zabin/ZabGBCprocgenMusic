"""The assembler: encodings checked against the published SM83 opcode table, and its safety nets."""
import pytest

from driftune.asm import AsmError, Assembler

ENCODINGS = [
    ('nop', '00'), ('stop', '1000'), ('halt', '76'), ('di', 'F3'), ('ei', 'FB'), ('reti', 'D9'),
    ('ld bc, $1234', '013412'), ('ld sp, $E000', '3100E0'), ('ld sp, hl', 'F9'),
    ('ld a, $42', '3E42'), ('ld b, -1', '06FF'), ('ld [hl], 5', '3605'),
    ('ld b, c', '41'), ('ld [hl], a', '77'), ('ld l, [hl]', '6E'), ('ld a, a', '7F'),
    ('ld [de], a', '12'), ('ld a, [bc]', '0A'), ('ld [hl+], a', '22'), ('ld a, [hl-]', '3A'),
    ('ld a, [$C123]', 'FA23C1'), ('ld [$C123], a', 'EA23C1'),
    ('ldh a, [$FF44]', 'F044'), ('ldh [$FF40], a', 'E040'), ('ldh [c], a', 'E2'),
    ('ldh a, [c]', 'F2'),
    ('inc b', '04'), ('dec [hl]', '35'), ('inc hl', '23'), ('dec bc', '0B'),
    ('add a, b', '80'), ('adc a, h', '8C'), ('sub l', '95'), ('sub 7', 'D607'), ('sbc a, a', '9F'),
    ('and $0F', 'E60F'), ('xor a', 'AF'), ('xor [hl]', 'AE'), ('or 1', 'F601'), ('cp e', 'BB'),
    ('add hl, de', '19'), ('add hl, hl', '29'),
    ('push af', 'F5'), ('pop bc', 'C1'), ('rst $10', 'D7'),
    ('rlca', '07'), ('rra', '1F'), ('cpl', '2F'), ('scf', '37'),
    ('swap a', 'CB37'), ('srl c', 'CB39'), ('sla [hl]', 'CB26'), ('rr d', 'CB1A'),
    ('bit 7, a', 'CB7F'), ('set 5, c', 'CBE9'), ('res 0, [hl]', 'CB86'),
    ('jp $0150', 'C35001'), ('jp nz, $0150', 'C25001'), ('jp hl', 'E9'),
    ('call c, $0150', 'DC5001'), ('ret', 'C9'), ('ret nc', 'D0'), ('ret z', 'C8'),
    ('jr 0', '18FE'), ('jr nc, 2', '3000'),
    ('db 1, $FF, %101, "AB"', '01FF050A0B'), ('dw $1234, 5', '34120500'),
]


def assemble(text):
    asm = Assembler(charmap={'A': 10, 'B': 11})
    asm.source(text)
    return asm.link(), asm


@pytest.mark.parametrize('line, expected', ENCODINGS)
def test_encoding(line, expected):
    image, asm = assemble(line)
    assert image[:len(expected) // 2].hex().upper() == expected
    assert asm.used_bytes() == len(expected) // 2


def test_labels_scopes_and_expressions():
    image, _ = assemble('''
SIZE equ 2 * (3 + 1)
one:    jr .end         ; forward, local
.end:   ld a, SIZE
two:    jr .end
.end:   ld hl, table + 1
        ld a, high(table)
        org $0123
table:  db low(table)
        org $C000
ram:    ds 4
after:  ds 1
        org $0200
        ld [after], a
''')
    assert image[:12].hex() == '18003e081800212401' + '3e01' + '00'
    assert image[0x123] == 0x23
    assert image[0x200:0x203].hex() == 'ea04c0'


@pytest.mark.parametrize('text, message', [
    ('jr far\norg $0200\nfar: nop', 'out of range'),
    ('ld a, 256', 'does not fit'),
    ('ld a, [missing]', 'unknown symbol'),
    ('x: nop\nx: nop', 'duplicate'),
    ('org 0\nnop\nnop\norg 1\nnop', 'overlaps'),
    ('org $C000\nnop', 'into RAM'),
    ('ld b, [bc]', 'cannot assemble'),
    ('ldh a, [$C000]', 'not in high memory'),
    ('db "?"', 'no glyph'),
])
def test_mistakes_are_errors(text, message):
    with pytest.raises(AsmError, match=message):
        assemble(text)
