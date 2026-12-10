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

The blob also holds the 8-byte helper-address literals and the all-zero trap
words. objdump decodes those as whatever they happen to spell, in both
dialects alike; an address literal can still spell an ISA 3.0 opcode, so a
hit is a reason to look at the bytes, not proof by itself.
"""
import collections
import concurrent.futures
import os
import re
import subprocess
import sys

LINE = re.compile(r"^\s*[0-9a-f]+:\t((?:[0-9a-f]{2} ){4})")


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
    return functions, bytes(code)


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
    functions = modules = 0
    with open(blob, "wb") as out, concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        for n, code in pool.map(lambda f: dump(wasm, f), files):
            if n:
                modules += 1
            functions += n
            out.write(code)
    if os.path.getsize(blob) == 0:
        print("no native code was dumped")
        return 2
    p8, p9 = mnemonics(blob, "power8"), mnemonics(blob, "power9")
    only_p9 = {m: n for m, n in p9.items() if m not in p8}
    total = sum(p9.values())
    print(f"{len(files)} modules given, {modules} with native code, "
          f"{functions} functions, {total} words, "
          f"{sum(only_p9.values())} need ISA 3.0")
    for m, n in sorted(only_p9.items()):
        print(f"    {m} {n}")
    return 1 if only_p9 else 0


if __name__ == "__main__":
    sys.exit(main())
