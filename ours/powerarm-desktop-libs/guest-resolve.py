#!/usr/bin/env python3
"""Pin the aarch64 libraries that vendor desktop apps need under POWERarm.

VS Code, Cursor, ChatGPT and Chrome publish x86_64 and aarch64 builds only. On
ppc64le their aarch64 builds run under POWERarm, in the guest root it builds for
each user (ArchLinuxARM-vk). That root has a C runtime and a GPU stack, but not
GTK 3, NSS, CUPS and the rest of what a Chromium or Electron app loads. This
package carries one copy for all of them, so they work the same on every
machine, whatever a user has added to their own guest.

It works like superwhisper-bin's guest-resolve.py, for several apps at once:
walk DT_NEEDED from every aarch64 program in each app, add the libraries they
load with dlopen, map each soname to its Arch Linux ARM package, and stop at the
floor (the guest's own C runtime, and what POWERarm thunks or the GPU needs). It
writes guest.manifest for alarm_sysroot.py and the generated block in PKGBUILD.

Usage:
  guest-resolve.py --app DIR [--app DIR ...]   (each DIR is an extracted .deb)
"""
import argparse, collections, email.utils, hashlib, io, os, re, subprocess, sys, tarfile
import tempfile, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MIRROR = "http://mirror.archlinuxarm.org/aarch64"
REPOS = ("core", "extra")
BASE_MANIFEST = "/usr/share/powerarm/rootfs/alarm-vk.manifest"

# Loaded at run time, so no DT_NEEDED names them. Each is checked to exist.
DLOPEN_ROOTS = (
    # NSS loads these by name from beside libnss3.so; without them there is no TLS.
    "libsoftokn3.so", "libfreebl3.so", "libfreeblpriv3.so", "libnssckbi.so",
    "libgtk-3.so.0", "libgdk-3.so.0",   # Chrome names GTK only as a string
    "libX11-xcb.so.1", "libXcursor.so.1", "libfontconfig.so.1",
    "libnotify.so.4",                   # desktop notifications
    "libsecret-1.so.0",                 # sign-in storage (VS Code, Cursor)
    "libpulse.so.0",                    # sound
    "libpci.so.3",                      # GPU detection
    "libgssapi_krb5.so.2",              # Kerberos sign-in
    "libssl.so.3",
)
# Arch Linux ARM's nss only links this name to p11-kit's trust module, in another
# package and a subdirectory. Take the module itself and install it under the
# name NSS loads, or NSS finds no system certificate authorities.
ALIASES = {"libnssckbi.so": ("libp11-kit", "usr/lib/pkcs11/p11-kit-trust.so")}
# libpulse finds libpulsecommon through a RUNPATH of /usr/lib/pulseaudio. Take it
# from there and install it beside the rest, where LD_LIBRARY_PATH finds it.
PRIVATE_DIR = "usr/lib/pulseaudio/"
# Optional Qt theming shims that Chromium ships. It falls back to GTK without
# Qt, so don't pull Qt in for them.
VENDOR_SKIP = re.compile(r"/libqt[56]_shim\.so$")
# Never bundled. Each must be in the guest root (checked against BASE_MANIFEST).
FLOOR = (
    "glibc", "gcc-libs", "libgcc", "libstdc++", "libgomp", "libatomic",  # loader and C/C++ ABI
    "vulkan-icd-loader", "libglvnd", "mesa", "libdrm", "wayland",        # thunked or GPU-bound
    "libxshmfence",
)
# Not alsa-lib. superwhisper-bin leaves it to the guest because it never loads
# it, but the standard guest has none, and all four apps link to libasound.
FLOOR_OPTIONAL = set()


def die(msg):
    sys.exit(f"guest-resolve: {msg}")


def fetch(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "guest-resolve"})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest + ".part", "wb") as f:
        lm = r.headers.get("Last-Modified", "-")
        while chunk := r.read(1 << 20):
            f.write(chunk)
    os.replace(dest + ".part", dest)
    return lm


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def parse_db(path, repo, want_files):
    """{name: entry}; with want_files, entry['files'] lists usr/lib/*.so* paths."""
    fields = collections.defaultdict(dict)
    with tarfile.open(path, "r:*") as tf:
        for mem in tf:
            if not mem.isfile():
                continue
            d = mem.name.split("/")[0]
            key = None
            for line in tf.extractfile(mem).read().decode().split("\n"):
                if line.startswith("%") and line.endswith("%"):
                    key = line[1:-1]
                    fields[d].setdefault(key, [])
                elif line and key:
                    fields[d][key].append(line)
    out = {}
    for f in fields.values():
        if not f.get("NAME") or not f.get("SHA256SUM"):
            continue
        e = dict(name=f["NAME"][0], version=f["VERSION"][0], filename=f["FILENAME"][0],
                 sha256=f["SHA256SUM"][0], csize=int(f["CSIZE"][0]),
                 isize=int(f.get("ISIZE", ["0"])[0]), repo=repo)
        if want_files:
            e["files"] = [p for p in f.get("FILES", []) if re.match(r"usr/lib/(?:pulseaudio/)?[^/]+\.so", p)]
        out[e["name"]] = e
    return out


def elf_needed(path):
    r = subprocess.run(["readelf", "-dW", path], capture_output=True, text=True)
    return re.findall(r"\(NEEDED\)\s+Shared library: \[(.+?)\]", r.stdout)


def elf_glibc_max(path):
    r = subprocess.run(["readelf", "-VW", path], capture_output=True, text=True)
    vs = [tuple(map(int, v.split("."))) for v in re.findall(r"Name: GLIBC_(\d+\.\d+(?:\.\d+)?)", r.stdout)]
    return max(vs, default=(0,))


def is_elf(path):
    with open(path, "rb") as f:
        return f.read(4) == b"\x7fELF"


def is_aarch64(path):
    with open(path, "rb") as f:
        return f.read(20)[18:20] == b"\xb7\x00"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--app", required=True, action="append", help="an extracted vendor .deb; repeat for each app")
    ap.add_argument("--cache", default=os.path.expanduser("~/.cache/powerarm/alarm-pkgs"),
                    help="package cache, shared with alarm_sysroot.py (default: %(default)s)")
    ap.add_argument("--base-manifest", default=BASE_MANIFEST)
    ap.add_argument("--manifest", default=os.path.join(HERE, "guest.manifest"))
    ap.add_argument("--pkgbuild", default=os.path.join(HERE, "PKGBUILD"))
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)

    # 1. Every app's aarch64 ELF objects and what they need from outside it.
    work = tempfile.mkdtemp(prefix="guest-resolve.")
    roots = set(DLOPEN_ROOTS)
    for app in a.app:
        shipped, objs = set(), []
        for r, _, fs in os.walk(app):
            for f in fs:
                p = os.path.join(r, f)
                if os.path.islink(p):
                    shipped.add(f)
                elif not VENDOR_SKIP.search(p) and is_elf(p):
                    if not is_aarch64(p):
                        print(f"  not aarch64, skipped: {os.path.relpath(p, app)}")
                        continue
                    shipped.add(f)
                    objs.append(p)
        if not objs:
            die(f"no aarch64 programs in {app}")
        for p in objs:
            need = elf_needed(p)
            if any("musl" in n for n in need) or "musl" in p:   # builds for musl systems, never loaded here
                continue
            roots.update(n for n in need if n not in shipped)

    # 2. Today's repo databases, and the soname -> package map.
    dbs = []
    byname = {}
    soname_pkg = {}
    private = {}
    for repo in REPOS:
        dbp = os.path.join(a.cache, f"{repo}.db")
        lm = fetch(f"{MIRROR}/{repo}/{repo}.db", dbp).replace(" ", "_")
        dbs.append((repo, sha256(dbp), lm))
        fp = os.path.join(a.cache, f"{repo}.files")
        fetch(f"{MIRROR}/{repo}/{repo}.files", fp)
        for name, e in parse_db(fp, repo, True).items():
            byname.setdefault(name, e)
            for p in e["files"]:
                if not p.startswith(PRIVATE_DIR):
                    soname_pkg.setdefault(os.path.basename(p), name)
                else:
                    private.setdefault(os.path.basename(p), (name, p))
    keyring = byname.get("archlinuxarm-keyring") or die("archlinuxarm-keyring not in the repos")

    # 3. The floor must be in the guest root this runs on.
    base_pkgs = {}
    with open(a.base_manifest) as f:
        for line in f:
            t = line.split()
            if t[:1] == ["pkg"]:
                base_pkgs[t[1]] = t[2]
    for p in FLOOR:
        if p not in base_pkgs and p not in FLOOR_OPTIONAL:
            die(f"floor package {p} is not in {a.base_manifest}")
    floor_sonames = {os.path.basename(f) for p in FLOOR if p in byname for f in byname[p]["files"]}
    base_glibc = tuple(map(int, re.match(r"(\d+)\.(\d+)", base_pkgs["glibc"]).groups()))

    # 4. Close over DT_NEEDED, one soname at a time: only the file behind each
    #    needed soname is taken and followed, never the rest of its package
    #    (gst-plugins-bad-libs ships thirty libraries; one may be needed).
    selected = {}
    members = collections.defaultdict(set)   # package -> usr/lib members to install
    queue = sorted(roots)
    seen = set()
    while queue:
        so = queue.pop(0)
        if so in seen:
            continue
        seen.add(so)
        if so in floor_sonames:
            continue
        alias = ALIASES.get(so) or (private.get(so) if so not in soname_pkg else None)
        name = alias[0] if alias else soname_pkg.get(so) or die(f"no package provides {so}")
        if name not in byname:
            die(f"no package named {name}, for {so}")
        if name in FLOOR:
            continue
        e = byname[name]
        path = os.path.join(a.cache, e["filename"])
        if not (os.path.exists(path) and sha256(path) == e["sha256"]):
            fetch(f"{MIRROR}/{e['repo']}/{e['filename']}", path)
            if sha256(path) != e["sha256"]:
                die(f"{e['filename']}: sha256 does not match the {e['repo']} database")
        if name not in selected:
            selected[name] = e
            print(f"  {name} {e['version']}  (for {so})")
        with tarfile.open(path, "r:*") as tf:
            mems = {m.name: m for m in tf.getmembers()}
            rel = alias[1] if alias else f"usr/lib/{so}"
            while rel in mems and mems[rel].issym():      # libfoo.so.1 -> libfoo.so.1.2.3
                members[name].add(rel)
                rel = os.path.normpath(os.path.join(os.path.dirname(rel), mems[rel].linkname))
            if rel not in mems or not mems[rel].isfile():
                die(f"{name}: {so} does not resolve to a file in the package")
            # "path:name" installs a member under another name
            members[name].add(f"{rel}:{so}" if alias else rel)
            tmp = os.path.join(work, "obj")
            with open(tmp, "wb") as f:
                f.write(tf.extractfile(mems[rel]).read())
        g = elf_glibc_max(tmp)
        if g[:2] > base_glibc:
            die(f"{rel} in {name} needs GLIBC_{'.'.join(map(str, g))}, the guest root has {base_pkgs['glibc']}")
        queue.extend(n for n in elf_needed(tmp) if n not in seen)

    # 5. guest.manifest, in alarm_sysroot.py's format.
    def pl(k, d):
        return f"{k} {d['name']} {d['version']} {d['repo']} {d['filename']} {d['sha256']} {d['csize']} {d['isize']}"
    fpr = next((l.split()[1] for l in open(a.base_manifest) if l.startswith("keyring-fingerprint ")), None)
    lines = [
        "# powerarm-desktop-libs: aarch64 libraries for vendor desktop apps. Generated by guest-resolve.py;",
        "# do not edit. Fetch and publish with POWERarm's alarm_sysroot.py (see README.md).",
        "format 1", "arch aarch64", f"mirror {MIRROR}",
    ] + ([f"keyring-fingerprint {fpr}"] if fpr else []) + [
        f"db {r} {s} {lm}" for r, s, lm in dbs
    ] + [pl("keyring", keyring)] + [pl("pkg", selected[n]) for n in sorted(selected)]
    with open(a.manifest, "w") as f:
        f.write("\n".join(lines) + "\n")

    # 6. The generated block in PKGBUILD.
    block = ["# BEGIN guest-libs: generated by guest-resolve.py from guest.manifest; do not edit",
             "_guest_pkgs=("]
    block += [f"  '{selected[n]['repo']}/{selected[n]['filename']}'" for n in sorted(selected)]
    block += [")", "_guest_sha256=("]
    block += [f"  '{selected[n]['sha256']}'" for n in sorted(selected)]
    block += [")", "# The usr/lib members taken from each package, in the same order.", "_guest_libs=("]
    block += [f"  '{' '.join(sorted(p.removeprefix('usr/lib/') for p in members[n]))}'" for n in sorted(selected)]
    block += [")", "# END guest-libs"]
    src = open(a.pkgbuild).read()
    new, n = re.subn(r"# BEGIN guest-libs.*?# END guest-libs", "\n".join(block), src, flags=re.S)
    if n != 1:
        die("PKGBUILD has no '# BEGIN guest-libs' ... '# END guest-libs' block")
    with open(a.pkgbuild, "w") as f:
        f.write(new)
    csize = sum(e["csize"] for e in selected.values())
    nfiles = sum(len(v) for v in members.values())
    print(f"{len(selected)} packages, {csize/1e6:.1f} MB download, {nfiles} usr/lib members "
          f"installed; wrote {a.manifest} and the PKGBUILD block")


if __name__ == "__main__":
    main()
