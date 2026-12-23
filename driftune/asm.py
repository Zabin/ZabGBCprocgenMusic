"""A small two-pass SM83 assembler.

Source is ordinary RGBDS-flavoured assembly, one instruction per line:

    label:              global label
    .local:             label scoped to the preceding global label
    NAME equ expr       constant
    org expr            move the program counter (>= $8000 reserves RAM, emits nothing)
    ds n                reserve n bytes
    db / dw a, b, ...   data; db also accepts "text" (mapped through `charmap`)

Expressions are Python arithmetic with $hex, %binary, high(x), low(x) and any symbol.
Every instruction's length is known from its shape alone, so pass one places labels and pass two
encodes. Mistakes that would otherwise become silent ROM corruption are errors: overlapping
output, out-of-range operands, relative jumps that do not reach, unknown or duplicate symbols.
"""
import re

R8 = {'b': 0, 'c': 1, 'd': 2, 'e': 3, 'h': 4, 'l': 5, '[hl]': 6, 'a': 7}
R16 = {'bc': 0, 'de': 1, 'hl': 2, 'sp': 3}
R16_STACK = {'bc': 0, 'de': 1, 'hl': 2, 'af': 3}
COND = {'nz': 0, 'z': 1, 'nc': 2, 'c': 3}
ALU = {'add': 0, 'adc': 1, 'sub': 2, 'sbc': 3, 'and': 4, 'xor': 5, 'or': 6, 'cp': 7}
CB_SHIFT = {'rlc': 0, 'rrc': 1, 'rl': 2, 'rr': 3, 'sla': 4, 'sra': 5, 'swap': 6, 'srl': 7}
CB_BIT = {'bit': 0x40, 'res': 0x80, 'set': 0xC0}
IMPLIED = {
    'nop': 0x00, 'rlca': 0x07, 'rrca': 0x0F, 'rla': 0x17, 'rra': 0x1F, 'daa': 0x27, 'cpl': 0x2F,
    'scf': 0x37, 'ccf': 0x3F, 'halt': 0x76, 'ret': 0xC9, 'reti': 0xD9, 'di': 0xF3, 'ei': 0xFB,
}
LD_FIXED = {
    ('[bc]', 'a'): 0x02, ('[de]', 'a'): 0x12, ('[hl+]', 'a'): 0x22, ('[hl-]', 'a'): 0x32,
    ('a', '[bc]'): 0x0A, ('a', '[de]'): 0x1A, ('a', '[hl+]'): 0x2A, ('a', '[hl-]'): 0x3A,
    ('sp', 'hl'): 0xF9,
}


class AsmError(Exception):
    pass


class Assembler:
    def __init__(self, size=0x8000, charmap=None):
        self.size = size
        self.data = bytearray(size)
        self.charmap = charmap or {}
        self.symbols = {}
        self._used = bytearray(size)
        self._items = []      # (pc, length, emit(pc) -> bytes, where)
        self._equs = {}
        self._pc = 0
        self._scope = ''
        self._where = ''

    # ── Public API ────────────────────────────────────────────────────────────
    def define(self, **constants):
        for name, value in constants.items():
            self._set_symbol(name, value)

    def table(self, name, values):
        """Place a labelled table of bytes built in Python."""
        values = bytes(v & 0xFF for v in values)
        self._scope = name
        self._set_symbol(name, self._pc)
        self._place(len(values), lambda pc: values)

    def source(self, text, filename='<asm>'):
        for number, line in enumerate(text.splitlines(), 1):
            self._where = f'{filename}:{number}'
            try:
                self._line(_strip_comment(line).strip())
            except AsmError as e:
                raise AsmError(f'{self._where}: {e}') from None

    def link(self):
        """Pass two: encode everything now that all symbols are known."""
        for pc, length, emit, where in self._items:
            try:
                out = bytes(emit(pc))
            except AsmError as e:
                raise AsmError(f'{where}: {e}') from None
            assert len(out) == length, f'{where}: sized {length}, encoded {len(out)}'
            if pc + length > self.size:
                raise AsmError(f'{where}: output runs past the end of ROM')
            if any(self._used[pc:pc + length]):
                raise AsmError(f'{where}: overlaps earlier output at ${pc:04X}')
            self._used[pc:pc + length] = b'\1' * length
            self.data[pc:pc + length] = out
        return self.data

    def used_bytes(self):
        return sum(self._used)

    # ── Lines ─────────────────────────────────────────────────────────────────
    def _line(self, line):
        m = re.match(r'(\.?[A-Za-z_]\w*):\s*', line)
        if m:
            name = m.group(1)
            if name.startswith('.'):
                name = self._scope + name
            else:
                self._scope = name
            self._set_symbol(name, self._pc)
            line = line[m.end():]
        if not line:
            return
        m = re.match(r'(\w+)\s+equ\s+(.+)$', line, re.I)
        if m:
            self._set_symbol(m.group(1), self._eval(m.group(2), self._scope))
            return
        op, _, rest = line.partition(' ')
        op = op.lower()
        args = _split_args(rest)
        if op == 'org':
            self._pc = self._eval(args[0], self._scope)
        elif op == 'ds':
            self._pc += self._eval(args[0], self._scope)
        elif op == 'db':
            self._db(args)
        elif op == 'dw':
            scope = self._scope
            self._place(2 * len(args), lambda pc: b''.join(
                (self._eval(a, scope) & 0xFFFF).to_bytes(2, 'little') for a in args))
        else:
            length, emit = self._instruction(op, args)
            self._place(length, emit)

    def _db(self, args):
        scope = self._scope
        parts, length = [], 0
        for a in args:
            if a.startswith('"'):
                try:
                    text = bytes(self.charmap[c] for c in a[1:-1])
                except KeyError as e:
                    raise AsmError(f'no glyph for {e}')
                parts.append(text)
                length += len(text)
            else:
                parts.append(a)
                length += 1
        self._place(length, lambda pc: b''.join(
            p if isinstance(p, bytes) else bytes([self._byte(p, scope)]) for p in parts))

    def _place(self, length, emit):
        if self._pc >= 0x8000:
            raise AsmError('cannot emit into RAM')
        self._items.append((self._pc, length, emit, self._where))
        self._pc += length

    # ── Expressions ───────────────────────────────────────────────────────────
    def _set_symbol(self, name, value):
        if name in self.symbols:
            raise AsmError(f'duplicate symbol {name!r}')
        self.symbols[name] = value

    def _eval(self, text, scope):
        text = text.strip()
        py = re.sub(r'\$([0-9A-Fa-f]+)', r'0x\1', text)
        py = re.sub(r'(?<![\w)])%([01]+)', r'0b\1', py)
        env = {'high': lambda v: (v >> 8) & 0xFF, 'low': lambda v: v & 0xFF}

        def symbol(m):
            name = m.group(0)
            if name in env or re.match(r'0[xb]', name):
                return name
            full = scope + name if name.startswith('.') else name
            if full not in self.symbols:
                raise AsmError(f'unknown symbol {full!r}')
            return str(self.symbols[full])

        py = re.sub(r'(?<![\w.])\.?[A-Za-z_]\w*(?:\.\w+)?', symbol, py)
        try:
            return eval(py, {'__builtins__': {}}, env)
        except AsmError:
            raise
        except Exception as e:
            raise AsmError(f'bad expression {text!r}: {e}')

    def _byte(self, text, scope):
        v = self._eval(text, scope)
        if not -128 <= v <= 255:
            raise AsmError(f'{text} = {v} does not fit in a byte')
        return v & 0xFF

    # ── Instructions: return (length, emit) ───────────────────────────────────
    def _instruction(self, op, args):
        low = [a.lower() for a in args]
        low = ['[hl+]' if a in ('[hli]',) else '[hl-]' if a in ('[hld]',) else a for a in low]
        scope = self._scope

        def fixed(*bs):
            return len(bs), lambda pc: bytes(bs)

        def imm8(opcode, expr):
            return 2, lambda pc: bytes([opcode, self._byte(expr, scope)])

        def imm16(opcode, expr):
            def emit(pc):
                v = self._eval(expr, scope)
                if not -0x8000 <= v <= 0xFFFF:
                    raise AsmError(f'{expr} = {v} does not fit in 16 bits')
                return bytes([opcode, v & 0xFF, v >> 8 & 0xFF])
            return 3, emit

        def rel8(opcode, expr):
            def emit(pc):
                off = self._eval(expr, scope) - (pc + 2)
                if not -128 <= off <= 127:
                    raise AsmError(f'jr to {expr} is out of range ({off})')
                return bytes([opcode, off & 0xFF])
            return 2, emit

        n = len(low)
        if n == 0 and op in IMPLIED:
            return fixed(IMPLIED[op])
        if op == 'stop':
            return fixed(0x10, 0x00)
        if op == 'ret' and n == 1 and low[0] in COND:
            return fixed(0xC0 | COND[low[0]] << 3)
        if op == 'rst' and n == 1:
            def emit(pc):
                v = self._eval(args[0], scope)
                if v & ~0x38:
                    raise AsmError(f'bad rst vector {v}')
                return bytes([0xC7 | v])
            return 1, emit
        if op in ('jp', 'call', 'jr') and n:
            if op == 'jp' and low == ['hl']:
                return fixed(0xE9)
            base = {'jp': (0xC3, 0xC2), 'call': (0xCD, 0xC4), 'jr': (0x18, 0x20)}[op]
            if n == 2:
                if low[0] not in COND:
                    raise AsmError(f'bad condition {args[0]!r}')
                opcode = base[1] | COND[low[0]] << 3
            else:
                opcode = base[0]
            return (rel8 if op == 'jr' else imm16)(opcode, args[-1])
        if op in ('push', 'pop') and n == 1 and low[0] in R16_STACK:
            return fixed((0xC5 if op == 'push' else 0xC1) | R16_STACK[low[0]] << 4)
        if op in ('inc', 'dec') and n == 1:
            if low[0] in R8:
                return fixed((0x04 if op == 'inc' else 0x05) | R8[low[0]] << 3)
            if low[0] in R16:
                return fixed((0x03 if op == 'inc' else 0x0B) | R16[low[0]] << 4)
        if op == 'add' and n == 2 and low[0] == 'hl' and low[1] in R16:
            return fixed(0x09 | R16[low[1]] << 4)
        if op in ALU:
            if n == 2 and low[0] == 'a':
                args, low, n = args[1:], low[1:], 1
            if n == 1:
                if low[0] in R8:
                    return fixed(0x80 | ALU[op] << 3 | R8[low[0]])
                if not low[0].startswith('['):
                    return imm8(0xC6 | ALU[op] << 3, args[0])
        if op in CB_SHIFT and n == 1 and low[0] in R8:
            return fixed(0xCB, CB_SHIFT[op] << 3 | R8[low[0]])
        if op in CB_BIT and n == 2 and low[1] in R8:
            def emit(pc):
                b = self._eval(args[0], scope)
                if not 0 <= b <= 7:
                    raise AsmError(f'bad bit number {b}')
                return bytes([0xCB, CB_BIT[op] | b << 3 | R8[low[1]]])
            return 2, emit
        if op == 'ldh' and n == 2:
            if low == ['[c]', 'a']:
                return fixed(0xE2)
            if low == ['a', '[c]']:
                return fixed(0xF2)
            store = low[1] == 'a'
            if store or low[0] == 'a':
                expr = args[0] if store else args[1]
                if expr.startswith('['):
                    def emit(pc):
                        v = self._eval(expr[1:-1], scope)
                        if not 0xFF00 <= v <= 0xFFFF:
                            raise AsmError(f'ldh address ${v:X} is not in high memory')
                        return bytes([0xE0 if store else 0xF0, v & 0xFF])
                    return 2, emit
        if op == 'ld' and n == 2:
            d, s = low
            if (d, s) in LD_FIXED:
                return fixed(LD_FIXED[d, s])
            if d in R8 and s in R8 and (d, s) != ('[hl]', '[hl]'):
                return fixed(0x40 | R8[d] << 3 | R8[s])
            if d in R16 and not s.startswith('['):
                return imm16(0x01 | R16[d] << 4, args[1])
            if d == 'a' and s.startswith('['):
                return imm16(0xFA, args[1][1:-1])
            if s == 'a' and d.startswith('['):
                return imm16(0xEA, args[0][1:-1])
            if d in R8 and not s.startswith('['):
                return imm8(0x06 | R8[d] << 3, args[1])
        raise AsmError(f'cannot assemble: {op} {", ".join(args)}')


def _strip_comment(line):
    quoted = False
    for i, c in enumerate(line):
        if c == '"':
            quoted = not quoted
        elif c == ';' and not quoted:
            return line[:i]
    return line


def _split_args(text):
    args, depth, quoted, cur = [], 0, False, ''
    for c in text.strip():
        if c == '"':
            quoted = not quoted
        if not quoted:
            depth += c in '(['
            depth -= c in ')]'
            if c == ',' and depth == 0:
                args.append(cur.strip())
                cur = ''
                continue
        cur += c
    if cur.strip():
        args.append(cur.strip())
    return args


NINTENDO_LOGO = bytes.fromhex(
    'CEED6666CC0D000B03730083000C000D0008111F8889000EDCCC6EE6DDDDD999BBBB67636E0EECCCDDDC999FBBB9333E')


def write_header(data, title, cgb=0xC0):
    """Cartridge header: 32 KiB of ROM, and an MBC5 for its 8 KiB of battery-backed RAM. Call last: it
    checksums the whole image."""
    data[0x104:0x134] = NINTENDO_LOGO
    data[0x134:0x143] = title.encode('ascii')[:15].ljust(15, b'\0')
    data[0x143] = cgb
    data[0x144:0x14D] = b'00\0\x1B\0\x02\1\x33\0'
    data[0x14D] = -sum(b + 1 for b in data[0x134:0x14D]) & 0xFF
    data[0x14E:0x150] = b'\0\0'
    data[0x14E:0x150] = sum(data).to_bytes(4, 'big')[2:]
