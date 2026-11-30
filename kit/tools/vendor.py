"""Copy the kit into a cartridge, or check a cartridge's copy.

    python3 tools/vendor.py CARTRIDGE_FOLDER          copy this kit into CARTRIDGE_FOLDER/kit
    python3 kit/tools/vendor.py --check [FOLDER]      is the copy as it was copied?

A cartridge keeps its own copy of the kit in kit/, so its repository builds
by itself and a change to the kit reaches it only when somebody copies the
kit in again. kit/VERSION records which kit that was, and a digest of the
files. --check fails if a file in kit/ has been changed in place: change
the kit in the kit's own repository, and copy it in again.

Copied: src/, tools/, tests/, KIT.md, CHANGES.md. Not copied: the example,
the templates, build output.
"""
import hashlib, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
PARTS = ("src", "tools", "tests", "KIT.md", "CHANGES.md")
SKIP_DIRS = {"__pycache__", "build", ".gopher2600"}


def files(root):
    out = []
    for part in PARTS:
        p = os.path.join(root, part)
        if os.path.isfile(p):
            out.append(part)
        for d, dirs, names in os.walk(p):
            dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
            for n in sorted(names):
                if n.startswith("._") or n == ".DS_Store" or n.endswith(".pyc"):
                    continue
                out.append(os.path.relpath(os.path.join(d, n), root))
    return sorted(out)


def digest(root):
    h = hashlib.sha256()
    for f in files(root):
        h.update(f.encode())
        h.update(open(os.path.join(root, f), "rb").read())
    return h.hexdigest()[:16]


def check(folder):
    kit = os.path.join(folder, "kit")
    try:
        recorded = dict(line.strip().split(": ", 1) for line in open(os.path.join(kit, "VERSION")) if ": " in line)
    except FileNotFoundError:
        sys.exit(f"{kit}/VERSION not found: copy the kit in with the kit's tools/vendor.py")
    now = digest(kit)
    if now != recorded.get("digest"):
        sys.exit(f"kit/ has been changed in place (digest {now}, recorded {recorded.get('digest')}).\n"
                 "Change the kit in its own repository and copy it in again with tools/vendor.py.")
    print(f"kit/ is as copied: kit {recorded.get('commit')}, {recorded.get('date')}")


def main():
    if "--check" in sys.argv:
        rest = [a for a in sys.argv[1:] if a != "--check"]
        return check(rest[0] if rest else os.getcwd())
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    dest = os.path.join(sys.argv[1], "kit")
    git = lambda *a: subprocess.run(["git", "-C", KIT] + list(a), capture_output=True, text=True).stdout.strip()
    commit = git("rev-parse", "--short", "HEAD") or "uncommitted"
    if git("status", "--porcelain", "--", *PARTS):
        commit += "+changes"
    date = git("log", "-1", "--format=%cs") or "?"
    for part in PARTS:                          # only the kit's own parts are replaced
        p = os.path.join(dest, part)
        if os.path.isdir(p):
            shutil.rmtree(p)
        elif os.path.exists(p):
            os.remove(p)
    for f in files(KIT):
        target = os.path.join(dest, f)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(os.path.join(KIT, f), target)
    with open(os.path.join(dest, "VERSION"), "w") as v:
        v.write(f"commit: {commit}\ndate: {date}\ndigest: {digest(dest)}\n")
    with open(os.path.join(dest, "README.md"), "w") as r:
        r.write("# kit/\n\nA copy of the lab kit (atari-lab-kit), made by its `tools/vendor.py`. `VERSION` says which.\n\n"
                "Do not edit these files here. Change the kit in its own repository, run its tests, and copy it in again:\n\n"
                "    python3 ../atari-lab-kit/tools/vendor.py .\n\n`KIT.md` is the kit's manual.\n")
    print(f"copied kit {commit} into {dest}: {len(files(dest))} files")


if __name__ == "__main__":
    main()
