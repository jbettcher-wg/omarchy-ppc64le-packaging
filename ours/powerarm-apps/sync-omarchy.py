#!/usr/bin/env python3
"""Copy Omarchy's app updates into our recipes, or stop if a person must look.

Omarchy (github.com/omacom/omarchy-pkgs) keeps a recipe for each of these apps
and updates its version and checksums. omarchy/ holds the copy our recipes were
last matched against. This script fetches today's copy and compares the two,
ignoring only the values an ordinary update changes: pkgver, pkgrel, _commit
and each architecture's checksums.

It stops, and changes nothing, if:
  - anything else in a recipe or its launcher differs (it prints the diff)
  - a value does not look like a version, commit or checksum
  - the new version is older than ours, or the checksum or _commit changed but
    the version did not
  - the download does not match the checksum
  - the app installs a command, or has a menu entry that starts something, that
    our recipe does not handle
  - the app links to a library that is neither in powerarm-desktop-libs nor in
    the guest root, or needs a newer glibc than the guest root has

It cannot see libraries that an app loads only while running (dlopen). Open the
updated app before publishing.

Usage:
  sync-omarchy.py            check every app and report (changes nothing)
  sync-omarchy.py --apply    also write the new values and bump this package

Exit status: 0 nothing to do, or the updates were applied; 10 updates are
available (without --apply); 1 stopped.
"""

import argparse
import collections
import datetime
import difflib
import hashlib
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
LIBS = os.path.join(HERE, os.pardir, "powerarm-desktop-libs")
REPO = "omacom/omarchy-pkgs"

# The app's other files in Omarchy's recipe, the commands its .deb installs in
# /usr/bin, and the programs its menu entries start. Our recipe handles these.
App = collections.namedtuple("App", "files commands starts")
APPS = {
    "visual-studio-code-bin": App(["visual-studio-code-bin.sh"], set(), {"/usr/share/code/code"}),
    "google-chrome": App(["google-chrome-stable.sh", "eula_text.html"], {"google-chrome-stable"},
                         {"/usr/bin/google-chrome-stable"}),
    "cursor-bin": App(["cursor.sh"], {"grok-build"}, {"/usr/share/cursor/cursor"}),
    "openai-codex-desktop": App(["chatgpt-launcher.sh"], {"chatgpt"}, {"chatgpt"}),
}

VALUE = re.compile(r"^(pkgver|pkgrel|_commit)=(\S+)$", re.M)
SUMS = re.compile(r"^((sha256|sha512)sums_(x86_64|aarch64|armv7h))=\(([^()\n]*)\)$", re.M)
HEX = {"sha256": 64, "sha512": 128}


class Stop(Exception):
    pass


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "sync-omarchy"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode()


def read(path):
    with open(path) as f:
        return f.read()


def write(path, text):
    with open(path + ".new", "w") as f:
        f.write(text)
    shutil.copymode(path, path + ".new")
    os.replace(path + ".new", path)


def mask(text):
    """The recipe with every value an ordinary update may change blanked out."""
    return SUMS.sub(r"\1=@", VALUE.sub(r"\1=@", text))


def one(pattern, text, what):
    found = re.findall(pattern, text, re.M)
    if len(found) != 1:
        raise Stop(f"expected one {what}, found {len(found)}")
    return found[0]


def omarchy_values(text):
    """(pkgver, _commit or None, checksum type, aarch64 checksum), each checked."""
    ver = one(r"^pkgver=(\S+)$", text, "pkgver")
    if not re.fullmatch(r"[0-9]+(\.[0-9]+)+", ver):
        raise Stop(f"odd version {ver!r}")
    rel = one(r"^pkgrel=(\S+)$", text, "pkgrel")
    if not re.fullmatch(r"[0-9]+(\.[0-9]+)?", rel):
        raise Stop(f"odd pkgrel {rel!r}")
    commit = None
    if re.search(r"^_commit=", text, re.M):
        commit = one(r"^_commit=(\S+)$", text, "_commit")
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            raise Stop(f"odd _commit {commit!r}")
    arm = None
    for _, kind, arch, body in SUMS.findall(text):
        values = re.findall(r"'([^']*)'", body)
        if not values or re.sub(r"'[^']*'", "", body).strip():
            raise Stop(f"odd {kind} checksum list for {arch}")
        for v in values:
            if v != "SKIP" and not re.fullmatch(r"[0-9a-f]{%d}" % HEX[kind], v):
                raise Stop(f"odd {kind} checksum for {arch}: {v!r}")
        if arch == "aarch64":
            if arm or not values or values[0] == "SKIP":
                raise Stop("expected aarch64 download checksum first")
            arm = (kind, values[0])
    if not arm:
        raise Stop("no aarch64 checksum")
    return ver, commit, arm[0], arm[1]


def our_values(text):
    ver = one(r"^pkgver=(\S+)$", text, "pkgver in our recipe")
    summ = one(r"^_sum=([0-9a-f]+)$", text, "_sum in our recipe")
    commit = re.findall(r"^_commit=([0-9a-f]{40})$", text, re.M)
    kind = one(r'^(sha256|sha512)sums=\("\$_sum"', text, "checksum list in our recipe")
    return ver, (commit[0] if commit else None), kind, summ


def vercmp(a, b):
    return int(subprocess.run(["vercmp", a, b], capture_output=True, text=True, check=True).stdout)


def source_url(recipe, ver, commit):
    url = one(r'"(?:[^"\s]*::)?(https://[^"\s]+)"', recipe, "download link in our recipe")
    url = url.replace("${pkgver}", ver).replace("${_commit}", commit or "")
    if "$" in url:
        raise Stop(f"cannot work out the download link: {url}")
    return url


def download(url, dest, kind, want):
    h = hashlib.new(kind)
    req = urllib.request.Request(url, headers={"User-Agent": "sync-omarchy"})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
        while chunk := r.read(1 << 20):
            h.update(chunk)
            f.write(chunk)
    if h.hexdigest() != want:
        raise Stop(f"the download does not match Omarchy's checksum: {url}")


def extract(deb, dest):
    names = subprocess.run(["bsdtar", "-tf", deb], capture_output=True, text=True, check=True).stdout.split()
    data = [n for n in names if n.startswith("data.tar")]
    if len(data) != 1:
        raise Stop(f"expected one data.tar in the .deb, found {data}")
    a = subprocess.Popen(["bsdtar", "-xOf", deb, data[0]], stdout=subprocess.PIPE)
    b = subprocess.run(["bsdtar", "--no-same-owner", "-xf", "-", "-C", dest], stdin=a.stdout)
    a.stdout.close()
    if a.wait() or b.returncode:
        raise Stop("could not extract the .deb")


def check_commands(app, root):
    d = os.path.join(root, "usr/bin")
    have = set(os.listdir(d)) if os.path.isdir(d) else set()
    if have != app.commands:
        raise Stop(f"its commands in /usr/bin changed: expected {sorted(app.commands)}, found {sorted(have)}")
    starts = set()
    d = os.path.join(root, "usr/share/applications")
    for f in os.listdir(d):
        if f.endswith(".desktop"):
            starts |= set(re.findall(r"^Exec=(\S+)", read(os.path.join(d, f)), re.M))
    if starts != app.starts:
        raise Stop(f"its menu entries changed: expected {sorted(app.starts)}, found {sorted(starts)}")


def check_libraries(root):
    """Every library the app links to must be its own, ours or the guest's."""
    sys.dont_write_bytecode = True   # leave no __pycache__ in the recipe tree
    spec = importlib.util.spec_from_file_location("guest_resolve", os.path.join(LIBS, "guest-resolve.py"))
    gr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gr)

    recipe = read(os.path.join(LIBS, "PKGBUILD"))
    block = one(r"(?s)^_guest_libs=\((.*?)^\)", recipe, "_guest_libs list")
    ours = {os.path.basename(p.split(":")[-1]) for p in re.findall(r"[^\s']+", block)}
    floor = re.compile(one(r"^_floor='(.*)'$", recipe, "_floor").replace("\\.", "[.]"))
    if "libnspr4.so" not in ours or floor.search("libnspr4.so") or not floor.search("libc.so.6"):
        raise Stop("could not read the library list in powerarm-desktop-libs")
    glibc = next(line.split()[2] for line in open(gr.BASE_MANIFEST) if line.startswith("pkg glibc "))
    guest = tuple(map(int, re.match(r"(\d+)\.(\d+)", glibc).groups()))

    shipped, objs = set(), []
    for r, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(r, f)
            if os.path.islink(p):
                shipped.add(f)
            elif os.path.isfile(p) and not gr.VENDOR_SKIP.search(p) and gr.is_elf(p) and gr.is_aarch64(p):
                shipped.add(f)
                objs.append(p)
    if not objs:
        raise Stop("no arm64 programs in the .deb")
    missing = collections.defaultdict(set)
    for p in objs:
        need = gr.elf_needed(p)
        rel = os.path.relpath(p, root)
        if any("musl" in n for n in need) or "musl" in rel:   # for musl systems, never loaded here
            continue
        for so in need:
            if so not in shipped and so not in ours and not floor.search(so):
                missing[so].add(rel)
        g = gr.elf_glibc_max(p)
        if g[:2] > guest:
            raise Stop(f"{rel} needs glibc {'.'.join(map(str, g))}, and the guest root has {glibc}")
    if missing:
        raise Stop("it needs libraries that powerarm-desktop-libs does not have:\n"
                   + "\n".join(f"    {so}  ({sorted(v)[0]})" for so, v in sorted(missing.items()))
                   + "\n  Run guest-resolve.py there first.")
    return len(objs)


def check_app(name, app, fetch, work):
    """None if nothing changed, or (new version, {file: new text})."""
    saved = os.path.join(HERE, "omarchy")
    old = read(os.path.join(saved, f"{name}.PKGBUILD"))
    new = fetch(name, "PKGBUILD")
    if mask(old) != mask(new):
        raise Stop("Omarchy changed the recipe itself:\n" + "".join(difflib.unified_diff(
            mask(old).splitlines(True), mask(new).splitlines(True), "saved", "today")))
    for f in app.files:
        a, b = read(os.path.join(saved, f)), fetch(name, f)
        if a != b:
            raise Stop(f"Omarchy changed {f}:\n" + "".join(difflib.unified_diff(
                a.splitlines(True), b.splitlines(True), "saved", "today")))

    ver, commit, kind, summ = omarchy_values(new)
    path = os.path.join(HERE, f"{name}.PKGBUILD")
    recipe = read(path)
    oldver, oldcommit, oldkind, oldsum = our_values(recipe)
    if kind != oldkind or (commit is None) != (oldcommit is None):
        raise Stop("its checksum type or use of _commit changed")
    if vercmp(ver, oldver) < 0:
        raise Stop(f"Omarchy has {ver}, which is older than our {oldver}")
    if ver == oldver:
        if (summ, commit) != (oldsum, oldcommit):
            raise Stop(f"the download for {ver} changed, but its version did not")
        # Only other architectures' checksums or pkgrel may differ now
        return None if old == new else (None, {os.path.join(saved, f"{name}.PKGBUILD"): new})

    url = source_url(recipe, ver, commit)
    print(f"{name}: {oldver} -> {ver}, checking the download", flush=True)
    deb, root = os.path.join(work, "app.deb"), os.path.join(work, "root")
    os.mkdir(root)
    download(url, deb, kind, summ)
    extract(deb, root)
    check_commands(app, root)
    n = check_libraries(root)
    print(f"{name}: checksum, commands, menu entries and libraries are fine ({n} arm64 files)")

    for key, value in (("pkgver", ver), ("pkgrel", "1"), ("_sum", summ)) + ((("_commit", commit),) if commit else ()):
        recipe, count = re.subn(rf"^{key}=\S+", f"{key}={value}", recipe, flags=re.M)
        if count != 1:
            raise Stop(f"could not set {key} in our recipe")
    return ver, {path: recipe, os.path.join(saved, f"{name}.PKGBUILD"): new}


def bump(text, today):
    """This package's version is the date; a second update that day bumps pkgrel."""
    ver = one(r"^pkgver=(\d{8})$", text, "pkgver in this package")
    rel = int(one(r"^pkgrel=(\d+)$", text, "pkgrel in this package"))
    if today < ver:
        raise Stop(f"this package is already at {ver}, which is after today")
    new = (today, 1) if today > ver else (ver, rel + 1)
    text = re.sub(r"^pkgver=.*$", f"pkgver={new[0]}", text, flags=re.M)
    return re.sub(r"^pkgrel=.*$", f"pkgrel={new[1]}", text, flags=re.M)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true", help="write the updates")
    ap.add_argument("--omarchy", metavar="DIR", help="read a local omarchy-pkgs checkout instead of GitHub")
    ap.add_argument("--work", metavar="DIR", default=os.environ.get("TMPDIR", "/var/tmp"),
                    help="where to unpack downloads, up to about 2 GB (default: %(default)s)")
    a = ap.parse_args()

    if a.omarchy:
        def fetch(name, f):
            return read(os.path.join(a.omarchy, "pkgbuilds", name, f))
        print(f"Comparing with {a.omarchy}")
    else:
        out = subprocess.run(["git", "ls-remote", f"https://github.com/{REPO}", "HEAD"],
                             capture_output=True, text=True, check=True).stdout
        head = one(r"^([0-9a-f]{40})\tHEAD$", out, "HEAD commit")

        def fetch(name, f):   # one commit, so every file belongs together
            return get(f"https://raw.githubusercontent.com/{REPO}/{head}/pkgbuilds/{name}/{f}")
        print(f"Comparing with {REPO} {head[:12]}")

    changes, updated, stopped = {}, [], []
    for name, app in APPS.items():
        work = tempfile.mkdtemp(prefix="sync-omarchy.", dir=a.work)
        try:
            found = check_app(name, app, fetch, work)
        except (Stop, OSError, subprocess.SubprocessError) as e:
            stopped.append(name)
            print(f"{name}: STOPPED: {e}", file=sys.stderr)
            continue
        finally:
            shutil.rmtree(work, ignore_errors=True)
        if found is None:
            print(f"{name}: no change")
            continue
        ver, files = found
        changes.update(files)
        if ver:
            updated.append(f"{name} {ver}")
        else:
            print(f"{name}: no change for arm64")

    if stopped:
        print(f"\nNothing was changed. Look at: {', '.join(stopped)}", file=sys.stderr)
        return 1
    if not changes:
        print("\nEverything is up to date.")
        return 0
    if not a.apply:
        print("\nRun again with --apply to update: " + (", ".join(updated) or "the saved copies only"))
        return 10 if updated else 0
    if updated:
        path = os.path.join(HERE, "PKGBUILD")
        changes[path] = bump(read(path), datetime.date.today().strftime("%Y%m%d"))
    for path, text in changes.items():
        write(path, text)
    print("\nUpdated: " + (", ".join(updated) or "the saved copies only"))
    if updated:
        print("Next: open each updated app, then commit, build and publish powerarm-apps.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (Stop, OSError, subprocess.SubprocessError) as e:
        sys.exit(f"sync-omarchy: {e}")
