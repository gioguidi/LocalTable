"""Build the isolated OCR runtime for Apple's arm64 CPython 3.9."""
import hashlib
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".build/ocr-cache"
DEST = ROOT / "dist/pane/ocr-vendor"

PILLOW = (
    "https://files.pythonhosted.org/packages/b5/a9/5749930caf674695867eb56a581e78eb5f524b7583ff10b01b6e5048acb3/"
    "pillow-11.3.0-cp39-cp39-macosx_11_0_arm64.whl",
    "7aee118e30a4cf54fdd873bd3a29de51e29105ab11f9aad8c32123f58c8f8081",
)
TESSEROCR = (
    "https://files.pythonhosted.org/packages/fe/6e/4745cc865eed71975fdafeaa6fb73ee82a7a53e700e5a2580f2cc0600904/"
    "tesserocr-2.12.0-cp39-cp39-macosx_15_0_arm64.whl",
    "ff36296a7e8f3a65694ce7680561c61363033cfb1f3fd1561cbb91bb17d4be5f",
)
ENGLISH = (
    "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/eng.traineddata",
    "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2",
)

# Only the modules needed for Swift's PNG, Pillow grayscale operations and
# tesserocr's in-memory pixel transfer. No optional codecs, fonts, GUI or pip.
PIL_MODULES = """
__init__ _binary _deprecate _typing _util _version
Image ImageChops ImageColor ImageFile ImageMath ImageMode ImageOps ImagePalette
ImageSequence ImageStat ExifTags TiffTags TiffImagePlugin GimpGradientFile GimpPaletteFile
PaletteFile PngImagePlugin BmpImagePlugin GifImagePlugin JpegImagePlugin
JpegPresets PpmImagePlugin
""".split()
PIL_LIBS = """
libjpeg.62.4.0 libopenjp2.2.5.3 libtiff.6 liblzma.5 libz.1.3.1.zlib-ng
libxcb.1.1.0 libXau.6
""".split()


def cached(source):
    url, digest = source
    target = CACHE / url.rsplit("/", 1)[-1]
    if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
        return target
    if "--offline" in sys.argv:
        raise SystemExit(f"Missing or invalid cached OCR asset {target.name}")
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        path = Path(tmp) / "download"
        subprocess.run(["/usr/bin/curl", "-q", "--proto", "=https", "-fsS", "--max-time", "90",
                        "-o", str(path), url], check=True)
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise SystemExit(f"Wrong SHA-256 digest for {target.name}")
        path.replace(target)
    return target


def populate(root):
    shutil.copytree(HERE / "licenses", root / "licenses", ignore=shutil.ignore_patterns(".*"))
    shutil.copyfile(cached(ENGLISH), root / "eng.traineddata")
    with ZipFile(cached(PILLOW)) as wheel:
        modules = [f"PIL/{m}.py" for m in PIL_MODULES]
        modules += [f"PIL/{m}.cpython-39-darwin.so" for m in ("_imaging", "_imagingmath")]
        modules += [f"PIL/.dylibs/{lib}.dylib" for lib in PIL_LIBS]
        for name in modules:
            wheel.extract(name, root)
        (root / "licenses/Pillow.txt").write_bytes(wheel.read("pillow-11.3.0.dist-info/licenses/LICENSE"))
    with ZipFile(cached(TESSEROCR)) as wheel:
        for name in wheel.namelist():
            if name.startswith("tesserocr/") and name.endswith((".py", ".so", ".dylib")):
                wheel.extract(name, root)
        (root / "licenses/tesserocr.txt").write_bytes(wheel.read("tesserocr-2.12.0.dist-info/licenses/LICENSE"))


def main():
    if (platform.system(), platform.machine(), sys.version_info[:2]) != ("Darwin", "arm64", (3, 9)):
        raise SystemExit("The current OCR wheels require arm64 macOS with CPython 3.9.")
    CACHE.mkdir(parents=True, exist_ok=True)
    DEST.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DEST.parent) as tmp:
        stage = Path(tmp) / "ocr-vendor"
        populate(stage)
        subprocess.run(["/usr/bin/python3", "-I", "-B", str(HERE / "check.py"), str(stage)], check=True)
        if DEST.exists():
            shutil.rmtree(DEST)
        stage.rename(DEST)
    print("Local OCR assets ready in dist/pane/ocr-vendor")


if __name__ == "__main__":
    main()
