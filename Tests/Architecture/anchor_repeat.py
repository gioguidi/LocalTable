"""Re-run two preselected digests per group, in reverse order, outside the primary scores."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anchors
import paired


def sample(folder, source, n):
    hashes = paired.check_data(source, n)
    chosen = sorted(hashes, key=hashes.get)[:2]
    refs = json.loads((source / "references.json").read_bytes())
    (folder / "images").mkdir(parents=True)
    for name in chosen:
        shutil.copyfile(source / "images" / name, folder / "images" / name)
    for name, items in (("images", hashes), ("references", refs)):
        data = {k: v for k, v in items.items() if (k if name == "images" else k+".png") in chosen}
        (folder / (name+".json")).write_text(json.dumps(data, sort_keys=True))
    with (folder / "LOCK.sha256").open("x") as stream:
        for name in ("images.json", "references.json"):
            print(paired.digest(folder / name), name, sep="  ", file=stream)
    paired.check_data(folder, 2)


def repeat(readers, work):
    original = json.loads((work / "freeze.json").read_bytes())
    if original != anchors.manifest(work, readers) or not (work / "results.csv").is_file():
        raise ValueError("Require completed primary comparison and original readers")
    dest = work / "repeat"
    for group, n in anchors.GROUPS.items():
        sample(dest / "datasets" / group, work / "datasets" / group, n)
    anchors.GROUPS = dict.fromkeys(anchors.GROUPS, 2)
    frozen = anchors.manifest(dest, readers)
    with (dest / "freeze.json").open("x") as stream:
        json.dump(frozen, stream, sort_keys=True)
    for i, group in enumerate(anchors.GROUPS):
        for j in (2, 1, 0):
            k = (i+j) % 3
            slot = anchors.NAMES[k]
            print(slot, group, flush=True)
            subprocess.run([sys.executable, "-IBS", __file__, "--batch", readers[k],
                            dest / "datasets" / group, dest / slot / group], check=True)
    if frozen != anchors.manifest(dest, readers):
        raise ValueError("Repeat changed")
    anchors.write_scores(dest)


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--batch":
        paired.batch(*(Path(p).resolve() for p in sys.argv[2:]), groups=dict.fromkeys(anchors.GROUPS, 2))
    elif len(sys.argv) == 5:
        repeat([Path(p).resolve() for p in sys.argv[1:4]], Path(sys.argv[4]).resolve())
    else:
        sys.exit("Provide BASE PREVIOUS CANDIDATE WORK")
