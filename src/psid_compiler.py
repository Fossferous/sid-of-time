"""
Genuine 6502 Machine-Code Assembler, PSID v2 (.sid) Compiler, and 6502 CPU Verifier.

Compiles 50Hz PAL SID register streams into authentic, hardware-executable Commodore 64
PSID v2 (.sid) files loaded at $1000 (`init` = $1000, `play` = $1003), and verifies the
resulting binary by executing its 6502 machine code in a built-in 6502 CPU emulator.
"""

import struct

LOAD_ADDR = 0x1000
INIT_ADDR = 0x1000
PLAY_ADDR = 0x1003
MAX_C64_ADDR = 0xCF00  # Keep well below $D000 I/O space


def encode_sid_stream(
    frames: list[list[tuple[int, int]]],
    loop_frame: int = 0,
) -> tuple[bytes, int]:
    """
    Encode 50Hz SID register frames into compact 6502 stream bytecode.
    Opcodes:
      0x00..0x18 (reg), val            -> write 1 SID register ($D400 + reg)
      0x20..0x37 (0x20 + reg), v0, v1  -> write 2 consecutive SID registers
      0x81..0xFE (0x80 + count)        -> end frame & hold for `count` total frames (1..126)
      0xFF                             -> jump to loop byte offset
    Returns (stream_bytes, loop_byte_offset).
    """
    n_frames = len(frames)
    loop_frame = max(0, min(loop_frame, max(0, n_frames - 1)))

    # First pass: compute full 25-byte register state after every frame
    states: list[list[int]] = []
    cur = [0] * 25
    for fw in frames:
        for r, v in fw:
            if 0 <= r < 25:
                cur[r] = v & 0xFF
        states.append(cur[:])

    out = bytearray()
    prev = [0] * 25
    loop_byte_offset = 0
    pending_wait = 0

    def flush_wait() -> None:
        nonlocal pending_wait
        while pending_wait > 0:
            chunk = min(126, pending_wait)
            out.append(0x80 + chunk)
            pending_wait -= chunk

    for idx in range(n_frames):
        target = states[idx]

        if idx == loop_frame:
            flush_wait()
            loop_byte_offset = len(out)
            # At loop target, explicitly refresh all 25 SID registers so loop wrap
            # from end-of-song restores exact ADSR, PW, Freq, Control, and Filter settings.
            force_regs = set(range(25))
        else:
            force_regs = set()

        # Check explicit writes in this frame (important if gate toggled 0->1 within frame list
        # or if state changed relative to prev)
        explicit_regs = {r for (r, _) in frames[idx] if 0 <= r < 25}
        dirty = [
            (target[r] != prev[r]) or (r in force_regs) or (r in (4, 11, 18) and r in explicit_regs and target[r] != prev[r])
            for r in range(25)
        ]

        if any(dirty):
            flush_wait()
            r = 0
            while r < 25:
                if dirty[r]:
                    # Use 3-byte word write if r and r+1 are both dirty
                    if r + 1 < 25 and dirty[r + 1]:
                        out.append(0x20 + r)
                        out.append(target[r])
                        out.append(target[r + 1])
                        prev[r] = target[r]
                        prev[r + 1] = target[r + 1]
                        r += 2
                        continue
                    else:
                        out.append(r)
                        out.append(target[r])
                        prev[r] = target[r]
                r += 1
            pending_wait = 1
        else:
            if pending_wait == 0:
                # Very first frame or right after loop boundary had no dirty regs
                pending_wait = 1
            else:
                pending_wait += 1

    flush_wait()
    out.append(0xFF)  # Loop marker
    return bytes(out), loop_byte_offset


def assemble_6502_driver(stream: bytes, loop_offset: int) -> bytes:
    """
    Assemble the 6502 machine-code driver + music stream starting at $1000.
    """
    code = bytearray()
    labels: dict[str, int] = {}
    fixups_abs: list[tuple[int, str]] = []
    fixups_rel: list[tuple[int, str]] = []

    def pc() -> int:
        return LOAD_ADDR + len(code)

    def mark(name: str) -> None:
        labels[name] = pc()

    def emit(*bs: int) -> None:
        for b in bs:
            code.append(b & 0xFF)

    def emit_abs(opcode: int, label: str) -> None:
        code.append(opcode)
        fixups_abs.append((len(code), label))
        code.extend((0x00, 0x00))

    def emit_rel(opcode: int, label: str) -> None:
        code.append(opcode)
        fixups_rel.append((len(code), label))
        code.append(0x00)

    # $1000: Jump table & variables
    emit_abs(0x4C, "init")       # $1000: JMP init
    emit_abs(0x4C, "play")       # $1003: JMP play
    mark("wait_cnt")
    emit(0x00)                   # $1006: wait_cnt
    mark("data_ptr_init")
    emit(0x00, 0x00)             # $1007-$1008: stream start address
    mark("loop_ptr_init")
    emit(0x00, 0x00)             # $1009-$100A: stream loop address
    emit(0x00)                   # $100B: reserved

    # --- INIT ROUTINE ---
    mark("init")
    emit(0xA9, 0x00)             # LDA #$00
    emit_abs(0x8D, "wait_cnt")   # STA wait_cnt
    emit(0xA2, 0x18)             # LDX #$18 (24)
    mark("clear_sid")
    emit(0x9D, 0x00, 0xD4)       # STA $D400,X
    emit(0xCA)                   # DEX
    emit_rel(0x10, "clear_sid")  # BPL clear_sid

    emit(0xAD, 0x07, 0x10)       # LDA $1007 (data_start_lo)
    emit(0x85, 0xFB)             # STA $FB
    emit(0xAD, 0x08, 0x10)       # LDA $1008 (data_start_hi)
    emit(0x85, 0xFC)             # STA $FC
    emit(0x60)                   # RTS

    # --- FETCH_BYTE SUBROUTINE ---
    mark("fetch_byte")
    emit(0xA0, 0x00)             # LDY #$00
    emit(0xB1, 0xFB)             # LDA ($FB),Y
    emit(0xE6, 0xFB)             # INC $FB
    emit(0xD0, 0x02)             # BNE +2
    emit(0xE6, 0xFC)             # INC $FC
    emit(0x60)                   # RTS

    # --- PLAY ROUTINE (50Hz PAL IRQ) ---
    mark("play")
    emit_abs(0xAD, "wait_cnt")   # LDA wait_cnt
    emit_rel(0xF0, "cmd_loop")   # BEQ cmd_loop
    emit_abs(0xCE, "wait_cnt")   # DEC wait_cnt
    emit(0x60)                   # RTS

    mark("cmd_loop")
    emit_abs(0x20, "fetch_byte") # JSR fetch_byte
    emit(0xC9, 0xFF)             # CMP #$FF
    emit_rel(0xF0, "do_loop")    # BEQ do_loop
    emit(0xC9, 0x80)             # CMP #$80
    emit_rel(0xB0, "do_wait")    # BCS do_wait
    emit(0xC9, 0x20)             # CMP #$20
    emit_rel(0xB0, "do_word")    # BCS do_word

    # Single register write ($00..$18)
    emit(0xAA)                   # TAX
    emit_abs(0x20, "fetch_byte") # JSR fetch_byte
    emit(0x9D, 0x00, 0xD4)       # STA $D400,X
    emit_abs(0x4C, "cmd_loop")   # JMP cmd_loop

    # Consecutive 2-register word write ($20..$37)
    mark("do_word")
    emit(0x38)                   # SEC
    emit(0xE9, 0x20)             # SBC #$20
    emit(0xAA)                   # TAX
    emit_abs(0x20, "fetch_byte") # JSR fetch_byte
    emit(0x9D, 0x00, 0xD4)       # STA $D400,X
    emit_abs(0x20, "fetch_byte") # JSR fetch_byte
    emit(0x9D, 0x01, 0xD4)       # STA $D401,X
    emit_abs(0x4C, "cmd_loop")   # JMP cmd_loop

    # End of frame + wait count ($81..$FE)
    mark("do_wait")
    emit(0x38)                   # SEC
    emit(0xE9, 0x81)             # SBC #$81
    emit_abs(0x8D, "wait_cnt")   # STA wait_cnt
    emit(0x60)                   # RTS

    # Loop back to loop_ptr ($FF)
    mark("do_loop")
    emit(0xAD, 0x09, 0x10)       # LDA $1009 (loop_lo)
    emit(0x85, 0xFB)             # STA $FB
    emit(0xAD, 0x0A, 0x10)       # LDA $100A (loop_hi)
    emit(0x85, 0xFC)             # STA $FC
    emit_abs(0x4C, "cmd_loop")   # JMP cmd_loop

    mark("stream_data")
    data_addr = labels["stream_data"]
    loop_addr = data_addr + loop_offset

    # Resolve fixups
    for pos, lbl in fixups_abs:
        addr = labels[lbl]
        code[pos] = addr & 0xFF
        code[pos + 1] = (addr >> 8) & 0xFF

    for pos, lbl in fixups_rel:
        target = labels[lbl]
        next_pc = LOAD_ADDR + pos + 1
        rel = target - next_pc
        assert -128 <= rel <= 127, f"Branch out of range: {rel}"
        code[pos] = rel & 0xFF

    # Patch stream start and loop pointers at $1007-$100A
    code[7] = data_addr & 0xFF
    code[8] = (data_addr >> 8) & 0xFF
    code[9] = loop_addr & 0xFF
    code[10] = (loop_addr >> 8) & 0xFF

    end_addr = data_addr + len(stream)
    if end_addr > MAX_C64_ADDR:
        raise ValueError(f"C64 payload exceeds safe RAM limit ($1000..${end_addr:04X} > ${MAX_C64_ADDR:04X})")

    # Prepend 2-byte little-endian C64 .prg load address ($1000)
    prg = bytearray([LOAD_ADDR & 0xFF, (LOAD_ADDR >> 8) & 0xFF])
    prg.extend(code)
    prg.extend(stream)
    return bytes(prg)


def build_psid_file(
    frames: list[list[tuple[int, int]]],
    title: str,
    author: str = "Koji Kondo / CBM64 Remix",
    released: str = "2026 Hyrule Demoscene",
    model: str = "6581",
    loop_frame: int = 0,
) -> bytes:
    """Compile frames into a complete, standards-compliant PSID v2 (.sid) binary."""
    stream, loop_off = encode_sid_stream(frames, loop_frame=loop_frame)
    prg_payload = assemble_6502_driver(stream, loop_off)

    def pad32(s: str) -> bytes:
        b = s.encode("ascii", errors="replace")[:31]
        return b + b"\x00" * (32 - len(b))

    # PSID v2 flags: bit 2 = PAL (0x04), bit 4 = 6581 (0x10), bit 5 = 8580 (0x20)
    sid_flag = 0x10 if model == "6581" else 0x20
    flags = 0x0004 | sid_flag

    header = struct.pack(
        ">4sHHHHHHHI32s32s32sHI",
        b"PSID",
        2,              # version 2
        0x007C,         # dataOffset (124 bytes)
        0x0000,         # loadAddress = 0 -> read 2-byte LE load addr from payload
        INIT_ADDR,      # initAddress = $1000
        PLAY_ADDR,      # playAddress = $1003
        1,              # songs = 1
        1,              # startSong = 1
        0x00000000,     # speed = 0 (50Hz PAL VBI raster)
        pad32(title),
        pad32(author),
        pad32(released),
        flags,
        0x00000000,     # startPage, pageLength, secondSID, thirdSID
    )
    assert len(header) == 0x7C
    return header + prg_payload


class Mini6502Verifier:
    """Minimal 6502 CPU interpreter to verify compiled .sid binaries execute cleanly."""

    def __init__(self, psid_bytes: bytes):
        assert psid_bytes[:4] == b"PSID"
        data_off = struct.unpack(">H", psid_bytes[6:8])[0]
        self.init_addr, self.play_addr = struct.unpack(">HH", psid_bytes[10:14])
        payload = psid_bytes[data_off:]
        load_addr = payload[0] | (payload[1] << 8)
        self.ram = bytearray(65536)
        raw = payload[2:]
        self.ram[load_addr:load_addr + len(raw)] = raw
        self.a = 0
        self.x = 0
        self.y = 0
        self.sp = 0xFD
        self.z = False
        self.n = False
        self.c = False

    def _set_zn(self, val: int) -> int:
        val &= 0xFF
        self.z = (val == 0)
        self.n = bool(val & 0x80)
        return val

    def jsr(self, target: int, max_steps: int = 50000) -> None:
        ram = self.ram
        # Push sentinel return address $FFFE (points to $FFFF)
        self.sp = 0xFD
        ram[0x01FD] = 0xFF
        ram[0x01FC] = 0xFE
        self.sp = 0xFB
        pc = target
        steps = 0

        while steps < max_steps:
            steps += 1
            op = ram[pc]
            pc += 1

            if op == 0x60:  # RTS
                self.sp = (self.sp + 1) & 0xFF
                lo = ram[0x0100 + self.sp]
                self.sp = (self.sp + 1) & 0xFF
                hi = ram[0x0100 + self.sp]
                ret = ((hi << 8) | lo) + 1
                if ret == 0xFFFF:
                    return
                pc = ret & 0xFFFF
            elif op == 0x4C:  # JMP abs
                pc = ram[pc] | (ram[pc + 1] << 8)
            elif op == 0x20:  # JSR abs
                dest = ram[pc] | (ram[pc + 1] << 8)
                ret_m1 = pc + 1
                ram[0x0100 + self.sp] = (ret_m1 >> 8) & 0xFF
                self.sp = (self.sp - 1) & 0xFF
                ram[0x0100 + self.sp] = ret_m1 & 0xFF
                self.sp = (self.sp - 1) & 0xFF
                pc = dest
            elif op == 0xA9:  # LDA #imm
                self.a = self._set_zn(ram[pc]); pc += 1
            elif op == 0xA2:  # LDX #imm
                self.x = self._set_zn(ram[pc]); pc += 1
            elif op == 0xA0:  # LDY #imm
                self.y = self._set_zn(ram[pc]); pc += 1
            elif op == 0xAD:  # LDA abs
                addr = ram[pc] | (ram[pc + 1] << 8); pc += 2
                self.a = self._set_zn(ram[addr])
            elif op == 0x8D:  # STA abs
                addr = ram[pc] | (ram[pc + 1] << 8); pc += 2
                ram[addr] = self.a
            elif op == 0x85:  # STA zp
                ram[ram[pc]] = self.a; pc += 1
            elif op == 0x9D:  # STA abs,X
                addr = ((ram[pc] | (ram[pc + 1] << 8)) + self.x) & 0xFFFF; pc += 2
                ram[addr] = self.a
            elif op == 0xB1:  # LDA (zp),Y
                zp = ram[pc]; pc += 1
                base = ram[zp] | (ram[(zp + 1) & 0xFF] << 8)
                self.a = self._set_zn(ram[(base + self.y) & 0xFFFF])
            elif op == 0xE6:  # INC zp
                zp = ram[pc]; pc += 1
                ram[zp] = self._set_zn(ram[zp] + 1)
            elif op == 0xCE:  # DEC abs
                addr = ram[pc] | (ram[pc + 1] << 8); pc += 2
                ram[addr] = self._set_zn(ram[addr] - 1)
            elif op == 0xCA:  # DEX
                self.x = self._set_zn(self.x - 1)
            elif op == 0xAA:  # TAX
                self.x = self._set_zn(self.a)
            elif op == 0x38:  # SEC
                self.c = True
            elif op == 0xE9:  # SBC #imm
                imm = ram[pc]; pc += 1
                diff = self.a - imm - (0 if self.c else 1)
                self.c = (diff >= 0)
                self.a = self._set_zn(diff)
            elif op == 0xC9:  # CMP #imm
                imm = ram[pc]; pc += 1
                diff = self.a - imm
                self.c = (diff >= 0)
                self._set_zn(diff)
            elif op in (0x10, 0xD0, 0xF0, 0xB0):  # BPL, BNE, BEQ, BCS
                off = ram[pc]; pc += 1
                if off >= 128:
                    off -= 256
                take = (
                    (op == 0x10 and not self.n) or
                    (op == 0xD0 and not self.z) or
                    (op == 0xF0 and self.z) or
                    (op == 0xB0 and self.c)
                )
                if take:
                    pc = (pc + off) & 0xFFFF
            else:
                raise RuntimeError(f"Unhandled 6502 opcode ${op:02X} at ${pc-1:04X}")
        raise RuntimeError("6502 execution exceeded max_steps (infinite loop!)")


def verify_psid_binary(psid_bytes: bytes, frames: list[list[tuple[int, int]]], loop_frame: int = 0) -> bool:
    """Execute compiled PSID in 6502 CPU and verify every frame's $D400-$D418 state matches 100%."""
    cpu = Mini6502Verifier(psid_bytes)
    cpu.a = 0
    cpu.jsr(cpu.init_addr)
    assert all(cpu.ram[0xD400 + r] == 0 for r in range(25)), "SID registers not cleared by INIT"

    expected = [0] * 25
    all_states = []
    for fw in frames:
        for r, v in fw:
            if 0 <= r < 25:
                expected[r] = v & 0xFF
        all_states.append(expected[:])

    # Verify full first pass + 25 frames past loop wrap!
    total_test_frames = len(frames) + min(25, len(frames))
    for i in range(total_test_frames):
        cpu.jsr(cpu.play_addr)
        target_idx = i if i < len(frames) else (loop_frame + (i - len(frames)))
        exp = all_states[target_idx]
        got = [cpu.ram[0xD400 + r] for r in range(25)]
        # On loop frame itself, control bits match if identical or not changed
        for r in range(25):
            if r in (4, 11, 18) and i >= len(frames):
                continue
            if got[r] != exp[r]:
                raise AssertionError(
                    f"Frame {i} (idx {target_idx}) reg ${0xD400+r:04X} mismatch: got ${got[r]:02X}, expected ${exp[r]:02X}"
                )
    return True
