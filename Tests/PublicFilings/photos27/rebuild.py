"""Rebuild the 2.7 camera benchmark locally from TabRecSet and CORD v2."""
from collections import defaultdict
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets, digest
finally:
    sys.path.pop(0)

MANIFESTS = {"photos": "1c7a1f9cdf31f605aad91c13954153a32d3185d1ce8272162f6cb128515685b8"}
LOCKS = {
    "photos-dev": "ccd6152ffca2aa7014e504c56cd4b8e62836a1bf7409d3a32497bb9190b1ba85",
    "photos-test": "21873a400728d8a68c0935c1ac02dcecd011810a420e7b5c613e61cb78865b79"
}


def extract_receipts(path, expected, rows, directory):
    """Read only the image bytes from the verified Parquet shard."""
    if digest(path) != expected:
        raise ValueError(f"Source changed for {path.name}. Use the pinned CORD edition.")
    try:
        import pyarrow.parquet as parquet
    except ImportError as error:
        raise ValueError("Install pyarrow in a benchmark environment. See photos27/README.md.") from error

    with parquet.ParquetFile(path) as source:
        batches = source.iter_batches(batch_size=1, columns=["image.bytes"], use_threads=False)
        for index, batch in enumerate(batches):
            if index in rows:
                (directory / rows[index]).write_bytes(batch.column(0)[0]["bytes"].as_py())


class CameraSets(PinnedSets):
    def prepare(self, group, sources, work):
        if work.exists() or work.is_symlink():
            raise ValueError("Use a new output directory.")
        jobs, _ = self.plan(group)
        archives = self.manifest("photos")["archives"]
        selected = defaultdict(dict)
        with TemporaryDirectory() as tmp:
            stage = Path(tmp)
            for item, _ in jobs:
                if "archive" in item:
                    name = item["archive"]
                    if name not in archives or name != Path(name).name or item["row"] in selected[name]:
                        raise ValueError("Invalid receipt reference.")
                    selected[name][item["row"]] = item["file"]
                else:
                    folder = item["directory"]
                    (stage / folder).mkdir(exist_ok=True)
                    (stage / folder / item["file"]).symlink_to(sources.resolve() / folder / item["file"])
            for name, rows in selected.items():
                extract_receipts(sources / name, archives[name], rows, stage)
            return super().prepare(group, stage, work)


datasets = CameraSets(HERE, MANIFESTS, LOCKS)
manifest = datasets.manifest
plan = datasets.plan
prepare = datasets.prepare

if __name__ == "__main__":
    datasets.main()
