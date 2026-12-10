#!/bin/bash
# ladybird-isa-floor.sh FLOOR INTERPRETER.S [OBJECT|ARCHIVE|SHARED-LIB ...]
#
# The ISA gate ladybird's build() runs. FLOOR is power8 or power9, the lane's
# -mcpu. It fails (exit 1) if the Flap-generated JS interpreter, or any of the
# given LibJS objects, holds an instruction above FLOOR. Exit 2 is a usage or
# tool error. It does not stop at the first finding: every finding is printed.
#
# Two checks, because they answer different questions:
#
# 1. The generated .S, assembled strictly at FLOOR. This catches what flapc
#    emits, by mnemonic, before anything else touches it. It has to call `as`
#    directly: GCC's driver hands `as` a flag that accepts every POWER mnemonic,
#    so `gcc -mcpu=power8 -c interpreter_ppc64le.S` assembles mcrxrx and modsw
#    without a word (measured 2026-12-09 on ad8e6b490b's interpreter: 13 words
#    that do not decode as POWER8, and gcc exit 0). `as -mpower8` rejects both.
#
# 2. The objects, decoded. A word objdump prints as `.long` under -M FLOOR but
#    decodes under -M power10 is code above the floor, keyed by
#    file:section:address -- the method tools/gandalf.sh uses for whole
#    packages. This covers the compiled C++ and Rust in LibJS as well as the
#    assembled interpreter, so a stray -mcpu or target_feature shows up here
#    and not five weeks later in a pool scan.
#
# Controls, run 2026-12-09 against Jordan's Build/release of ad8e6b490b: at
# power8 the interpreter .S fails check 1 (11 mcrxrx, 2 modsw) and its object
# fails check 2 with the same 13; at power9 both pass. A copy of the .S with
# those 13 lines replaced by nop passes at power8. That build's
# liblagom-js.so, compiled with -mcpu=native, fails at power8 with 36425
# words (lxsihzx, xsmincdp, stxsibx, vextsb2d, mcrxrx, extswsli, ...) and
# passes at power9 -- the object check sees compiler output too.
set -uo pipefail
export LC_ALL=C   # sort and join must agree on collation

usage() { echo "usage: $0 power8|power9 INTERPRETER.S [OBJECT...]" >&2; exit 2; }
(( $# >= 2 )) || usage
floor=$1; S=$2; shift 2
case $floor in power8|power9) ;; *) usage ;; esac
[[ -f $S ]] || { echo "isa-floor: no such file: $S" >&2; exit 2; }
for t in "${CC:-gcc}" as objdump awk sort join; do
  command -v "$t" >/dev/null || { echo "isa-floor: missing tool $t" >&2; exit 2; }
done

tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
fail=0

# --- 1. the generated interpreter, strict assembly at the floor -------------
"${CC:-gcc}" -E -x assembler-with-cpp "$S" -o "$tmp/i.s" || { echo "isa-floor: cpp failed on $S" >&2; exit 2; }
if as -a64 -mlittle "-m$floor" "$tmp/i.s" -o "$tmp/i.o" 2> "$tmp/as.err"; then
  echo "isa-floor: $S assembles at $floor"
else
  fail=1
  echo "isa-floor: FAIL: $S does not assemble at $floor:"
  if grep -q 'unrecognized opcode' "$tmp/as.err"; then
    sed -n "s/.*unrecognized opcode: \`\([^']*\)'.*/\1/p" "$tmp/as.err" |
      awk '{print $1}' | sort | uniq -c | sort -rn | sed 's/^/    /'
  fi
  grep -v 'unrecognized opcode' "$tmp/as.err" | grep -v '^.*Assembler messages:$' | head -20 | sed 's/^/    /'
fi

# --- 2. the objects, decoded at the floor and at power10 ---------------------
# Prints "key<TAB>mnemonic" for every instruction line; key is
# file(#n member):section:address so a relocatable object's restarting
# addresses and an archive's members cannot collide. n counts members in
# objdump's order, because archives may hold several members of one name
# (FFmpeg's and ANGLE's do) and keying on the name alone pairs a data word in
# one with an instruction in another.
decode() {
  objdump -d -M "$1" "$2" 2>/dev/null | awk -v f="$2" '
    /:[ \t]+file format / { mi++; m = "#" mi " " $1; sub(/:$/, "", m); next }
    /^Disassembly of section / { s = $4; sub(/:$/, "", s); next }
    /^ *[0-9a-f]+:\t/ {
      n = split($0, p, "\t"); if (n < 3) next
      a = p[1]; gsub(/[ :]/, "", a)
      split(p[3], w, /[ \t]+/)
      print f "(" m "):" s ":" a "\t" w[1]
    }'
}

total=0
for obj in "$@"; do
  [[ -f $obj ]] || { echo "isa-floor: no such file: $obj" >&2; exit 2; }
  decode "$floor" "$obj" | awk -F'\t' '$2 == ".long" {print $1}' | sort -u > "$tmp/lo"
  decode power10 "$obj" | awk -F'\t' '$2 != ".long"' | sort -t$'\t' -k1,1 -u > "$tmp/hi"
  join -t$'\t' "$tmp/lo" "$tmp/hi" > "$tmp/above"
  n=$(wc -l < "$tmp/above")
  if (( n > 0 )); then
    fail=1; total=$((total + n))
    echo "isa-floor: FAIL: $obj: $n instruction(s) above $floor:"
    cut -f2 "$tmp/above" | sort | uniq -c | sort -rn | head -25 | sed 's/^/    /'
  else
    echo "isa-floor: $obj: nothing above $floor"
  fi
done

if (( fail )); then
  echo "isa-floor: FAIL at floor $floor ($total above-floor word(s) in objects)"
  exit 1
fi
echo "isa-floor: PASS at floor $floor"
