"""Prepare a fixed, offline set of public table images without invoking OCR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_source import PinnedSets
finally:
    sys.path.pop(0)

MANIFESTS = {
    "photos": "0b1e1cf0079a0248aac20f446e65d78201dd6bd01612e0797b72b15a574e7868",
    "textbook": "126c48ffd0f4d0ffbcc17bbd50b4ee0a38173dd017af8cba0133d319af53d6a4",
}
LOCKS = {
    "photos-dev": "32e0e49ad70a8a977e324d9cea4b438b51a61bbc1e0a7f0851c38113c90c5313",
    "photos-test": "e7214e457b8137d0fdf0bf186b4f3ec464f17f420d0da04e8c170c82958be438",
    "photos-reserve": "a1c84f46ab50891250c41726059505673d09aef0c03b651c1709aae06bcce86f",
    "textbook-dev": "51cc968cd5051fb5f9993c961845a4407360a36e529845c1155e39c0b9203031",
    "textbook-test": "14fd4812c1330eee16ca66bda4a27b34078482f59acc1015b34a8ec1a7f1301a",
    "textbook-reserve": "17371ae3ee804843a0a4afb35b9cd812e404cbf74bb7c129b33672fc9ef688cb",
}

datasets = PinnedSets(HERE, MANIFESTS, LOCKS)
manifest = datasets.manifest
plan = datasets.plan
prepare = datasets.prepare

if __name__ == "__main__":
    datasets.main()
