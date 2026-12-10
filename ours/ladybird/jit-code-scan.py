#!/usr/bin/env python3
"""ISA 3.0 content of the code Ladybird's Wasm native tier emits.

    jit-code-scan.py <wasm-utility> <blob-out> <list-file>

<list-file> names one Wasm module per line.

Runs `wasm --dump-native --export-noop -i` on every module, collects the
bytes of every compiled function into <blob-out>, and disassembles the blob
twice with GNU objdump: as POWER8 and as POWER9. Mnemonics that only the
POWER9 dialect decodes are ISA 3.0 instructions. Prints them with counts and
exits 1 if there are any.

The environment is passed through, so LADYBIRD_CRANELIFT_FORCE_POWER8=1
scans the ISA 2.07 arm. Run it without that variable on a POWER9 host as the
control: that arm must report cnttz*, mod* and lnia.

The blob also holds the all-zero trap words, which decode as .long in both
dialects, and the 8-byte helper-address literals of LoadExtName, which are
masked: see mask_literals().
"""
import collections
import concurrent.futures
import os
import re
import struct
import subprocess
import sys

LINE = re.compile(r"^\s*[0-9a-f]+:\t((?:[0-9a-f]{2} ){4})")


# LoadExtName loads a helper's address from a literal it branches over:
#
#   ld   rT, d(rT)
#   b    1f
#   .quad <address>
# 1:
B_OVER_LITERAL = 0x4800000C


def is_ld_from_itself(word):
    """ld rT, d(rA) with rA == rT (DS-form, primary opcode 58, XO 0)."""
    return (word >> 26) == 58 and (word & 3) == 0 and \
        ((word >> 21) & 31) == ((word >> 16) & 31)


def mask_literals(code):
    """Zero the address literals in `code`; return (code, how many).

    The branch always skips the literal, so it is never executed, but its
    value is a helper's address and moves with ASLR. In the static build the
    executable loads at 0x1_0000_0000 plus a random offset, so the literal's
    low word ranges over 0x00000000-0x3fffffff and can spell an ISA 3.0
    opcode: a helper whose address ends in 0x30 spells maddhd whenever the
    low word lands in 0x10000000-0x13ffffff, about one scan in five.
    """
    words = list(struct.unpack("<%dI" % (len(code) // 4), code))
    masked = 0
    for i in range(1, len(words) - 2):
        if words[i] == B_OVER_LITERAL and is_ld_from_itself(words[i - 1]):
            words[i + 1] = words[i + 2] = 0
            masked += 1
    return struct.pack("<%dI" % len(words), *words), masked


def dump(wasm, path):
    r = subprocess.run(
        [wasm, "--dump-native", "--export-noop", "-i", path],
        capture_output=True, text=True, errors="replace")
    code = bytearray()
    functions = 0
    for line in r.stdout.splitlines():
        if line.startswith("Function #"):
            functions += 1
            continue
        m = LINE.match(line)
        if m:
            code += bytes.fromhex(m.group(1).replace(" ", ""))
    return (functions,) + mask_literals(bytes(code))


def mnemonics(blob, dialect):
    out = subprocess.run(
        ["objdump", "-D", "-b", "binary", "-m", "powerpc:common64", "-EL",
         "-M", dialect, "--no-show-raw-insn", blob],
        capture_output=True, text=True, check=True).stdout
    c = collections.Counter()
    for line in out.splitlines():
        m = re.match(r"^\s*[0-9a-f]+:\t(\S+)", line)
        if m:
            c[m.group(1)] += 1
    return c


def main():
    wasm, blob = sys.argv[1], sys.argv[2]
    with open(sys.argv[3]) as f:
        files = [line.strip() for line in f if line.strip()]
    jobs = int(os.environ.get("SCAN_JOBS", "16"))
    functions = modules = literals = 0
    with open(blob, "wb") as out, concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        for n, code, masked in pool.map(lambda f: dump(wasm, f), files):
            if n:
                modules += 1
            functions += n
            literals += masked
            out.write(code)
    if os.path.getsize(blob) == 0:
        print("no native code was dumped")
        return 2
    p8, p9 = mnemonics(blob, "power8"), mnemonics(blob, "power9")
    only_p9 = {m: n for m, n in p9.items() if m not in p8}
    total = sum(p9.values())
    print(f"{len(files)} modules given, {modules} with native code, "
          f"{functions} functions, {total} words "
          f"({literals} address literals masked), "
          f"{sum(only_p9.values())} need ISA 3.0")
    for m, n in sorted(only_p9.items()):
        print(f"    {m} {n}")
    return 1 if only_p9 else 0


if __name__ == "__main__":
    sys.exit(main())
