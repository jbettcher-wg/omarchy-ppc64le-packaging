#!/bin/bash
#
# Tests for retire-old-name, against fixture roots.
# Usage: test-retire-old-name.sh <path to retire-old-name>

set -euo pipefail

script=$(realpath "$1")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
fails=0
fail() { echo "FAIL: $*" >&2; fails=$((fails + 1)); }

old=linux-omarchy
new=linux-omarchy-power

# mkinitcpio's /usr/share/mkinitcpio/hook.preset, as of mkinitcpio 42.
template() {
  cat <<'EOF'
# mkinitcpio preset file for the '%PKGBASE%' package

#ALL_config="/etc/mkinitcpio.conf"
ALL_kver="/boot/vmlinuz-%PKGBASE%"

PRESETS=('default')

default_image="/boot/initramfs-%PKGBASE%.img"
EOF
}

# A machine just after pacman replaced linux-omarchy 7.3.8-1 with
# linux-omarchy-power 7.3.8-2: mkinitcpio's hook made the new /boot files and
# the generator's hook rewrote grub.cfg from the pkgbase files, while the old
# files, the old preset and the old default are still there.
fixture() { # name -> root
  local r=$work/$1
  mkdir -p "$r/boot/grub" "$r/etc/default" "$r/etc/mkinitcpio.d" "$r/etc/modprobe.d" \
    "$r/usr/lib/modules/7.3.8" "$r/usr/lib/modprobe.d" "$r/usr/share/mkinitcpio" "$r/usr/bin"
  echo "$new" >"$r/usr/lib/modules/7.3.8/pkgbase"
  template >"$r/usr/share/mkinitcpio/hook.preset"
  sed "s|%PKGBASE%|$old|g" "$r/usr/share/mkinitcpio/hook.preset" >"$r/etc/mkinitcpio.d/$old.preset"
  sed "s|%PKGBASE%|$new|g" "$r/usr/share/mkinitcpio/hook.preset" >"$r/etc/mkinitcpio.d/$new.preset"
  local f
  for f in "vmlinuz-$old" "initramfs-$old.img" "initramfs-$old-fallback.img" \
    "vmlinuz-$new" "initramfs-$new.img"; do
    echo "$f" >"$r/boot/$f"
  done
  printf '# defaults\nTITLE="Omarchy"\nDEFAULT_KERNEL="%s"\nTIMEOUT=5\n' "$old" \
    >"$r/etc/default/omarchy-petitboot-entry"
  printf "### BEGIN omarchy-petitboot-entry ###\nmenuentry 'Omarchy (%s)' {\n    linux /vmlinuz-%s root=UUID=aaaa rw\n    initrd /initramfs-%s.img\n}\n### END omarchy-petitboot-entry ###\n" \
    "$new" "$new" "$new" >"$r/boot/grub/grub.cfg"
  # The generator, reduced to what the script relies on: it runs, and it reads
  # the default from the file the script rewrote.
  cat >"$r/usr/bin/omarchy-petitboot-entry" <<'EOF'
#!/bin/bash
r=${OMARCHY_PETITBOOT_ROOT:-}
. "$r/etc/default/omarchy-petitboot-entry"
echo "$DEFAULT_KERNEL" >>"$r/generator.log"
EOF
  chmod +x "$r/usr/bin/omarchy-petitboot-entry"
  printf '%s\n' "$r"
}
run() { # root [old new] -> out, rc
  local r=$1
  rc=0
  out=$(OMARCHY_KERNEL_RENAME_ROOT=$r bash "$script" "${2:-$old}" "${3:-$new}" 2>&1) || rc=$?
}
gone() { [[ ! -e $1/boot/vmlinuz-$old && ! -e $1/boot/initramfs-$old.img &&
            ! -e $1/boot/initramfs-$old-fallback.img && ! -e $1/etc/mkinitcpio.d/$old.preset ]]; }
kept() { [[ -e $1/boot/vmlinuz-$old && -e $1/boot/initramfs-$old.img && -e $1/etc/mkinitcpio.d/$old.preset ]]; }
new_intact() { [[ -s $1/boot/vmlinuz-$new && -s $1/boot/initramfs-$new.img && -e $1/etc/mkinitcpio.d/$new.preset ]]; }

# The upgrade: default renamed, entries written again, old files gone.
r=$(fixture basic)
run "$r"
[[ $rc == 0 ]] || fail "basic: exit $rc: $out"
grep -qx "DEFAULT_KERNEL=\"$new\"" "$r/etc/default/omarchy-petitboot-entry" || fail "basic: default not renamed"
grep -qx 'TITLE="Omarchy"' "$r/etc/default/omarchy-petitboot-entry" || fail "basic: lost the other settings"
[[ $(cat "$r/generator.log" 2>/dev/null) == "$new" ]] || fail "basic: generator not run with the new default"
gone "$r" || fail "basic: old boot files or preset remain"
new_intact "$r" || fail "basic: touched the new kernel's files"

# Again: nothing left to do, and the generator is not run twice.
run "$r"
[[ $rc == 0 && -z $out ]] || fail "idempotent: second run said: $out"
[[ $(wc -l <"$r/generator.log") == 1 ]] || fail "idempotent: generator ran again"

# omp-install's generation: its own defaults file and generator.
r=$(fixture legacy)
rm "$r/etc/default/omarchy-petitboot-entry" "$r/usr/bin/omarchy-petitboot-entry"
mkdir -p "$r/usr/local/bin"
printf 'OMP_CMDLINE="quiet"\nOMP_DEFAULT_KERNEL=%s   # first entry\n' "$old" >"$r/etc/default/petitboot-entry"
printf '#!/bin/bash\n. /dev/null\necho legacy >>"$OMARCHY_PETITBOOT_ROOT/generator.log"\n' >"$r/usr/local/bin/omp-petitboot-entry"
chmod +x "$r/usr/local/bin/omp-petitboot-entry"
run "$r"
grep -qx "OMP_DEFAULT_KERNEL=\"$new\"   # first entry" "$r/etc/default/petitboot-entry" ||
  fail "legacy: OMP_DEFAULT_KERNEL not renamed: $(cat "$r/etc/default/petitboot-entry")"
[[ $(cat "$r/generator.log" 2>/dev/null) == legacy ]] || fail "legacy: omp-petitboot-entry not run"
gone "$r" || fail "legacy: old boot files remain"

# A hand-written entry still boots the old files: they all stay.
r=$(fixture handwritten)
printf "menuentry 'mine' {\n    linux /vmlinuz-%s root=UUID=aaaa rw\n    initrd /initramfs-%s.img\n}\n" "$old" "$old" \
  >>"$r/boot/grub/grub.cfg"
run "$r"
kept "$r" || fail "handwritten: removed files a boot entry names"
grep -q "grub/grub.cfg" <<<"$out" || fail "handwritten: did not name the file: $out"
grep -qx "DEFAULT_KERNEL=\"$new\"" "$r/etc/default/omarchy-petitboot-entry" || fail "handwritten: default not renamed"

# Other kernels' names are not the old one's: -64k, and the new name itself.
r=$(fixture prefixes)
printf "menuentry '64k' {\n    linux /vmlinuz-%s-64k rw\n    initrd /initramfs-%s-64k.img\n}\n" "$old" "$old" >>"$r/boot/grub/grub.cfg"
sed -i "s/^DEFAULT_KERNEL=.*/DEFAULT_KERNEL='$old-64k'/" "$r/etc/default/omarchy-petitboot-entry"
run "$r"
gone "$r" || fail "prefixes: took vmlinuz-$old-64k or $new for a reference to $old: $out"
grep -qx "DEFAULT_KERNEL='$old-64k'" "$r/etc/default/omarchy-petitboot-entry" || fail "prefixes: rewrote another kernel's default"
[[ ! -e $r/generator.log ]] || fail "prefixes: regenerated with no default changed"

# The 64K pair, which the 64K package's hook runs.
r=$(fixture pair64k)
for f in vmlinuz-$old initramfs-$old.img initramfs-$old-fallback.img; do mv "$r/boot/$f" "$r/boot/${f/$old/$old-64k}"; done
for f in vmlinuz-$new initramfs-$new.img; do mv "$r/boot/$f" "$r/boot/${f/$new/$new-64k}"; done
rm "$r/etc/mkinitcpio.d/$old.preset"
mv "$r/usr/lib/modules/7.3.8" "$r/usr/lib/modules/7.3.8-64k"
echo "$new-64k" >"$r/usr/lib/modules/7.3.8-64k/pkgbase"
sed "s|%PKGBASE%|$old-64k|g" "$r/usr/share/mkinitcpio/hook.preset" >"$r/etc/mkinitcpio.d/$old-64k.preset"
sed -i "s/^DEFAULT_KERNEL=.*/DEFAULT_KERNEL=\"$old-64k\"/" "$r/etc/default/omarchy-petitboot-entry"
run "$r" "$old-64k" "$new-64k"
grep -qx "DEFAULT_KERNEL=\"$new-64k\"" "$r/etc/default/omarchy-petitboot-entry" || fail "64k: default not renamed"
[[ ! -e $r/boot/vmlinuz-$old-64k && ! -e $r/etc/mkinitcpio.d/$old-64k.preset ]] || fail "64k: old files remain: $out"
[[ -s $r/boot/vmlinuz-$new-64k ]] || fail "64k: touched the new kernel"

# No new initramfs (mkinitcpio failed): keep the old files.
r=$(fixture noinitramfs)
rm "$r/boot/initramfs-$new.img"
run "$r"
kept "$r" || fail "noinitramfs: removed the old files with no new initramfs"

# The old kernel is still installed (by hand, past conflicts=): touch nothing.
r=$(fixture bothinstalled)
mkdir -p "$r/usr/lib/modules/7.3.5"
echo "$old" >"$r/usr/lib/modules/7.3.5/pkgbase"
run "$r"
kept "$r" || fail "bothinstalled: removed the installed old kernel's files"
grep -qx "DEFAULT_KERNEL=\"$old\"" "$r/etc/default/omarchy-petitboot-entry" || fail "bothinstalled: changed the default"

# The new kernel is not installed: touch nothing.
r=$(fixture notnew)
rm "$r/usr/lib/modules/7.3.8/pkgbase"
run "$r"
kept "$r" || fail "notnew: acted without $new installed"

# An edited preset is kept as .pacsave, out of mkinitcpio -P's way.
r=$(fixture editedpreset)
sed -i "s/^PRESETS=.*/PRESETS=('default' 'fallback')/" "$r/etc/mkinitcpio.d/$old.preset"
run "$r"
gone "$r" || fail "editedpreset: old files or preset remain"
[[ -e $r/etc/mkinitcpio.d/$old.preset.pacsave ]] || fail "editedpreset: edited preset not kept"
grep -q "fallback" "$r/etc/mkinitcpio.d/$old.preset.pacsave" || fail "editedpreset: kept the wrong file"

# The documented nouveau override follows the rename.
r=$(fixture modprobe)
echo 'blacklist nova_core' >"$r/etc/modprobe.d/$old-nvidia.conf"
run "$r"
[[ -f $r/etc/modprobe.d/$new-nvidia.conf && ! -e $r/etc/modprobe.d/$old-nvidia.conf ]] ||
  fail "modprobe: override not renamed"

if ((fails)); then
  echo "$fails failure(s)" >&2
  exit 1
fi
echo "retire-old-name: all tests passed"
