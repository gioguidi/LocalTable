"""Check a staged or relocated runtime with python3.13 -I -B -S."""
import io
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
# Neither implementation of Pillow ImageMath is needed for OCR. Check the
# extracted tree before importing any staged extension (CVE-2026-137940).
if any(p.name.casefold().split(".")[0] in {"imagemath", "_imagingmath"} for p in root.rglob("*")):
    raise SystemExit("Unexpected Pillow math module in OCR runtime")
sys.path.insert(0, str(root))
import tesserocr
from PIL import Image, ImageOps

assert Path(tesserocr.__file__).resolve().is_relative_to(root)
assert Path(Image.__file__).resolve().is_relative_to(root)
assert not any(path.is_symlink() for path in root.rglob("*"))
assert tesserocr.__version__ == "2.13.0" and Image.__version__ == "13.0.0"
assert "tesseract 5.5.4" in tesserocr.tesseract_version()
assert (root / "licenses/Tesseract-and-tessdata_fast.txt").is_file()

# Use the synthetic example's first numeric cell for an end-to-end test.
sample = Path(__file__).resolve().parents[2] / "Resources/Example.png"
with Image.open(io.BytesIO(sample.read_bytes()), formats=["PNG"]) as image:
    crop = image.convert("L").crop((296, 117, 562, 205)).point(lambda x: 255 if x > 155 else x)
scaled = crop.resize((crop.width * 3, crop.height * 3), Image.Resampling.LANCZOS)
with tesserocr.PyTessBaseAPI(path=str(root), lang="eng", psm=tesserocr.PSM.SINGLE_LINE) as api:
    api.SetImage(ImageOps.expand(scaled, border=12, fill=255))
    api.SetSourceResolution(300)
    assert api.GetUTF8Text().strip() == "1250"
