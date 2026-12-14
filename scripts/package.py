#!/usr/bin/env python3
"""Build a pack's release files, and optionally publish them as a draft release.

    python3 scripts/package.py examples            # check and build dist/examples/
    python3 scripts/package.py examples --publish  # also create a draft GitHub release

A pack is a folder with pack.json and, for each loop in it, <id>.sundayloop
and <id>.mp4 (exported from SundayLoops). The build:
  - checks every loop has both files and that each mp4 is H.264, 1920x1080,
    10 to 60 seconds;
  - copies each mp4 with the credit in its file name and metadata
    (no re-encode), and each project file beside it;
  - writes README.txt and LICENSE.txt into the pack;
  - zips it all as sundayloops-<pack>.zip, with SHA256SUMS.txt.
--publish makes a *draft* release (tag = the pack's tag) with every file and
the zip attached; check it on GitHub, then press Publish there.

Needs ffmpeg, ffprobe and (for --publish) gh, signed in.
"""
import argparse, hashlib, json, shutil, subprocess, sys, zipfile
from pathlib import Path

REPO = "jclavey/sundayloops-packs"
SITE = "https://sundayloops.up.railway.app"
APP = "https://github.com/jclavey/sundayloops"
ROOT = Path(__file__).resolve().parent.parent
CREDIT = f"Made with SundayLoops, the free looping-background app: {SITE}"
LICENCE = "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)"


def fail(msg):
    sys.exit(f"error: {msg}")


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=codec_name,width,height,r_frame_rate:format=duration",
         "-of", "json", str(path)],
        capture_output=True, text=True, check=True).stdout
    info = json.loads(out)
    s = info["streams"][0]
    num, den = (int(x) for x in s["r_frame_rate"].split("/"))
    return {"codec": s["codec_name"], "w": s["width"], "h": s["height"],
            "fps": round(num / den, 2), "secs": float(info["format"]["duration"])}


def readme(pack, loops):
    lines = [pack["title"], "=" * len(pack["title"]), "", pack["summary"], "",
             "Loops", "-----"]
    for lp in loops:
        seasons = ", ".join(lp["seasons"])
        lines += [f"{lp['name']}  ({lp['secs']:.0f} s; {seasons})",
                  f"  {lp['description']}",
                  f"  {lp['video']}", f"  {lp['project']}", ""]
    lines += [
        "Using them", "----------",
        "Each mp4 loops seamlessly: set it to loop in ProPresenter (or other",
        "presentation software) and the last frame flows into the first.",
        "They're 1080p and dark enough for white lyrics on top.",
        "",
        "Changing them", "-------------",
        "Open a .sundayloop file in SundayLoops (free, Mac and Windows) to change",
        f"the colours, speed or layers and export your own version: {SITE}",
        "",
        "Licence", "-------",
        f"These loops are licensed under {LICENCE}.",
        "Use them freely, in services, livestreams and recordings, and change them.",
        "If you share them on (the files themselves, or a pack of your own), credit:",
        f'  "Background made with SundayLoops ({SITE})"',
        "No credit is needed on screen when you use them in a service or stream.",
        "",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack", help="the pack's folder name, e.g. examples")
    ap.add_argument("--publish", action="store_true", help="create a draft GitHub release")
    args = ap.parse_args()

    src = ROOT / args.pack
    if not (src / "pack.json").is_file():
        fail(f"{src}/pack.json not found")
    pack = json.loads((src / "pack.json").read_text())
    tag = pack["tag"]
    out = ROOT / "dist" / tag
    if out.exists():
        shutil.rmtree(out)
    stem = f"sundayloops-{tag}"
    inner = out / stem
    inner.mkdir(parents=True)

    loops, problems = [], []
    ids = [lp["id"] for lp in pack["loops"]]
    for extra in sorted(src.glob("*.sundayloop")):
        if extra.stem not in ids:
            problems.append(f"{extra.name} isn't listed in pack.json")
    for lp in pack["loops"]:
        mp4, proj = src / f"{lp['id']}.mp4", src / f"{lp['id']}.sundayloop"
        if not proj.is_file():
            problems.append(f"{proj.name} is missing")
        if not mp4.is_file():
            problems.append(f"{mp4.name} is missing (export it from SundayLoops at 1080p)")
            continue
        v = probe(mp4)
        if v["codec"] != "h264":
            problems.append(f"{mp4.name}: codec {v['codec']}, expected h264")
        if (v["w"], v["h"]) != (1920, 1080):
            problems.append(f"{mp4.name}: {v['w']}x{v['h']}, expected 1920x1080")
        if not 10 <= v["secs"] <= 60.5:
            problems.append(f"{mp4.name}: {v['secs']:.1f} s, expected 10 to 60")
        loops.append({**lp, **v, "mp4": mp4, "proj": proj,
                      "video": f"sundayloops-{lp['id']}.mp4",
                      "project": f"sundayloops-{lp['id']}.sundayloop"})
    if problems:
        fail("the pack isn't ready:\n  " + "\n  ".join(problems))

    for lp in loops:
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-i", str(lp["mp4"]), "-map", "0", "-c", "copy",
             "-map_metadata", "-1",
             "-metadata", f"title={lp['name']}",
             "-metadata", f"artist=SundayLoops",
             "-metadata", f"comment={CREDIT}. Licence: {LICENCE}.",
             "-metadata", f"copyright={LICENCE}",
             "-movflags", "+faststart", str(inner / lp["video"])], check=True)
        shutil.copy2(lp["proj"], inner / lp["project"])
        print(f"  {lp['name']}: {lp['w']}x{lp['h']} {lp['fps']:g} fps, {lp['secs']:.1f} s")
    (inner / "README.txt").write_text(readme(pack, loops))
    shutil.copy2(ROOT / "LICENSE", inner / "LICENSE.txt")

    zpath = out / f"{stem}.zip"
    with zipfile.ZipFile(zpath, "w") as z:
        for f in sorted(inner.iterdir()):
            kind = zipfile.ZIP_STORED if f.suffix == ".mp4" else zipfile.ZIP_DEFLATED
            z.write(f, f"{stem}/{f.name}", compress_type=kind)

    assets = [inner / lp["video"] for lp in loops] + [inner / lp["project"] for lp in loops] + [zpath]
    sums = out / "SHA256SUMS.txt"
    sums.write_text("".join(f"{hashlib.sha256(a.read_bytes()).hexdigest()}  {a.name}\n" for a in assets))
    assets.append(sums)
    size = zpath.stat().st_size / 1e6
    print(f"built {out.relative_to(ROOT)}: {len(loops)} loops, zip {size:.0f} MB")

    if args.publish:
        if subprocess.run(["gh", "release", "view", tag, "-R", REPO], capture_output=True).returncode == 0:
            fail(f"release {tag} already exists; delete it on GitHub first, or bump the pack's tag")
        notes = out / "notes.md"
        rows = "\n".join(f"- **{lp['name']}** ({', '.join(lp['seasons'])}): {lp['description']}" for lp in loops)
        notes.write_text(
            f"{pack['summary']}\n\n{rows}\n\n"
            f"Download **{zpath.name}** for the whole pack ({size:.0f} MB), or single loops below. "
            f"Each `.sundayloop` opens in [SundayLoops]({SITE}) to change it.\n\n"
            f"Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). "
            f"No credit needed on screen; if you share the files on, credit "
            f"\"Background made with SundayLoops ({SITE})\".\n")
        subprocess.run(["gh", "release", "create", tag, "-R", REPO, "--draft",
                        "--title", pack["title"], "--notes-file", str(notes)]
                       + [str(a) for a in assets], check=True)
        print(f"draft release {tag} created: check it on GitHub, then press Publish")


if __name__ == "__main__":
    main()
