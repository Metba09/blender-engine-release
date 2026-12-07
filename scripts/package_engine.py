#!/usr/bin/env python3
"""Package the engine of blender-procedural-animation-skill into release assets.

Engine = skills/ + tests/ + docs/ + LICENSE + README.md.
media/ is deliberately excluded: the upstream README states those brand assets
(Octet, Kailli, films, voices) are NOT under the MIT licence.
Zips are deterministic (sorted entries, fixed timestamps from the upstream commit).
"""
from __future__ import annotations
import argparse, hashlib, json, os, tarfile, time, zipfile
from pathlib import Path

ENGINE_DIRS = ("skills", "tests", "docs")
ENGINE_FILES = ("LICENSE", "README.md")
SKIP_PARTS = {"__pycache__", ".git"}
SKIP_SUFFIXES = (".pyc", ".blend", ".blend1")


def files_under(root: Path):
    for p in sorted(root.rglob("*")):
        if p.is_file() and not (set(p.relative_to(root).parts) & SKIP_PARTS) and not p.name.endswith(SKIP_SUFFIXES):
            yield p


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_zip(out: Path, entries, date_time):
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for arc, src in entries:
            info = zipfile.ZipInfo(arc, date_time)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if os.access(src, os.X_OK) else 0o644) << 16
            z.writestr(info, src.read_bytes() if isinstance(src, Path) else src)


def write_targz(out: Path, entries, mtime):
    import gzip, io
    with out.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=mtime, compresslevel=9) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.PAX_FORMAT) as t:
            for arc, src in entries:
                data = src.read_bytes() if isinstance(src, Path) else src
                ti = tarfile.TarInfo(arc)
                ti.size, ti.mtime, ti.mode = len(data), mtime, 0o644
                t.addfile(ti, io.BytesIO(data))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, type=Path, help="checkout of the upstream repo")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--upstream", required=True, help="owner/repo")
    ap.add_argument("--sha", required=True)
    ap.add_argument("--commit-time", type=int, default=int(time.time()))
    ap.add_argument("--include-examples", default="true")
    a = ap.parse_args()

    src, out = a.src.resolve(), a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    t = time.gmtime(max(a.commit_time, 315532800))  # zip epoch floor = 1980
    dt = tuple(t[:6])
    base = f"blender-procedural-animation-engine-{a.tag}"
    skills = sorted(d.name for d in (src / "skills").iterdir() if (d / "SKILL.md").is_file())
    if not skills:
        raise SystemExit("no skill found under skills/")

    notice = (
        f"# Engine bundle\n\nUpstream: https://github.com/{a.upstream} @ {a.sha}\n\n"
        "Contents: skills/, tests/, docs/, LICENSE, README.md (MIT).\n\n"
        "NOT included: media/ (Octet character, Kailli brand, films, voices: all rights reserved,\n"
        "see the upstream LICENSE/README). Image and video links in README.md are therefore dead here.\n"
        "Install: cp -r skills/* ~/.claude/skills/   (or ~/.hermes/skills/creative/)\n"
    ).encode()

    entries = []
    for d in ENGINE_DIRS:
        entries += [(f"{base}/{p.relative_to(src).as_posix()}", p) for p in files_under(src / d)]
    entries += [(f"{base}/{f}", src / f) for f in ENGINE_FILES if (src / f).is_file()]
    entries.append((f"{base}/ENGINE-NOTICE.md", notice))
    entries.sort(key=lambda e: e[0])
    write_zip(out / f"{base}.zip", entries, dt)
    write_targz(out / f"{base}.tar.gz", entries, a.commit_time)

    for name in skills:
        e = [(f"{name}/{p.relative_to(src / 'skills' / name).as_posix()}", p) for p in files_under(src / "skills" / name)]
        write_zip(out / f"skill-{name}.zip", e, dt)

    if a.include_examples.lower() == "true" and (src / "examples").is_dir():
        e = [(f"examples/{p.relative_to(src / 'examples').as_posix()}", p) for p in files_under(src / "examples")]
        write_zip(out / f"{base}-examples.zip", e, dt)

    assets = sorted(p for p in out.iterdir() if p.is_file())
    manifest = {
        "upstream": f"https://github.com/{a.upstream}", "commit": a.sha, "tag": a.tag,
        "skills": skills, "excluded": ["media/"],
        "assets": {p.name: {"bytes": p.stat().st_size, "sha256": sha256(p)} for p in assets},
    }
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    sums = sorted(p for p in out.iterdir() if p.is_file() and p.name != "SHA256SUMS.txt")
    (out / "SHA256SUMS.txt").write_text("".join(f"{sha256(p)}  {p.name}\n" for p in sums))

    notes = [f"Engine of [{a.upstream}](https://github.com/{a.upstream}) at `{a.sha[:7]}`.", "",
             f"- `{base}.zip` / `.tar.gz`: full suite ({len(skills)} skills + tests + docs, MIT)",
             "- `skill-<name>.zip`: one importable zip per skill: " + ", ".join(f"`{s}`" for s in skills)]
    if (out / f"{base}-examples.zip").exists():
        notes.append(f"- `{base}-examples.zip`: Octet example code (MIT)")
    notes += ["- `MANIFEST.json`, `SHA256SUMS.txt`: integrity", "",
              "`media/` is excluded on purpose (brand assets not covered by the MIT licence)."]
    (out / "RELEASE_NOTES.md").write_text("\n".join(notes) + "\n")
    print(f"built {len(assets)} assets in {out}")


if __name__ == "__main__":
    main()
