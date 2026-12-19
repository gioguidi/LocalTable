"""Optional PP-OCRv5 crop corroboration. No provisioner or network calls here.

Only an isolated child imports the optional native runtime. Its input consists
of bounded PNG crops in memory, without workbook data, addresses or answers.
"""
import base64
import hashlib
from io import BytesIO
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import third_integrity

VENDOR = HERE / "third-vendor"
MODEL = VENDOR / "en_PP-OCRv5_rec_mobile.onnx"
MODEL_SHA256 = "c3461add59bb4323ecba96a492ab75e06dda42467c9e3d0c18db5d1d21924be8"
MAX_CROPS = 24
MAX_BASE64 = 256_000
MAX_BYTES = 4_000_000
TIMEOUT = 1.4


def available():
    """The service can veto optional work without disabling either standard reader."""
    if os.environ.get(third_integrity.STAMP_ENV) == third_integrity.DISABLED:
        return False
    try:
        return (third_integrity.state(VENDOR) == (third_integrity.VERSION, True)
                and MODEL.is_file() and not MODEL.is_symlink())
    except (OSError, ValueError):
        return False


def worker_environment():
    environment = {"PATH": "/usr/bin:/bin", "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1",
                   "ORT_DISABLE_TELEMETRY": "1"}
    if third_integrity.STAMP_ENV in os.environ:
        environment[third_integrity.STAMP_ENV] = os.environ[third_integrity.STAMP_ENV]
    return environment


def confirm(crops, deadline):
    """Return nonempty corroboration candidates by input key, or {} on failure."""
    if not crops or not available():
        return {}
    keys, images = [], []
    size = 0
    for key, png in crops.items():
        if len(keys) >= MAX_CROPS:
            break
        if not isinstance(png, str) or not 0 < len(png) <= MAX_BASE64 or not png.isascii():
            continue
        size += len(png)
        if size > MAX_BYTES:
            break
        keys.append(key)
        images.append(png)
    seconds = min(TIMEOUT, deadline - time.monotonic())
    if not keys or not math.isfinite(seconds) or seconds < .25:
        return {}
    try:
        job = subprocess.run(
            [sys.executable, "-I", "-B", "-S", str(HERE / "third_reader.py"), "--worker"],
            input=json.dumps(images).encode(), stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, timeout=seconds, check=True,
            env=worker_environment(),
        )
        values = json.loads(job.stdout)
        if not isinstance(values, list) or len(values) != len(keys):
            return {}
        return {k: v for k, v in zip(keys, values) if isinstance(v, str) and 0 < len(v) <= 256}
    except (OSError, subprocess.SubprocessError, ValueError, RecursionError):
        return {}


def _session(vendor, stamp=None):
    return verified_session(vendor, stamp, vendor / MODEL.name, MODEL_SHA256)


def verified_session(vendor, stamp, model, expected):
    # Only the helper supplies a verified inventory. Standalone calls,
    # including setup's smoke test, always hash the full package.
    if stamp is None:
        third_integrity.verify_payload(vendor)
    elif (third_integrity.state(vendor) != (third_integrity.VERSION, True)
          or third_integrity.fingerprint(vendor) != stamp):
        raise ValueError(third_integrity.WARNING)
    if model.is_symlink() or not model.is_file() or model.stat().st_size > 120_000_000:
        raise ValueError("Missing or oversized recognition model")
    data = model.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Unexpected recognition model")
    sys.path[:0] = [str(vendor), str(HERE / "ocr-vendor")]
    # Disable ONNX diagnostics *before* native initialization. The post-import
    # API alone can still create an uploader and a persistent identifier.
    os.environ["ORT_DISABLE_TELEMETRY"] = "1"
    import onnxruntime as ort

    if hasattr(ort, "disable_telemetry_events"):
        ort.disable_telemetry_events()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.log_severity_level = 3
    return ort.InferenceSession(data, options, providers=["CPUExecutionProvider"])


def _preprocess(encoded):
    """Remove excess white margins and fit text into the recognizer's 48px band."""
    from PIL import Image, ImageOps
    import numpy as np

    if not isinstance(encoded, str) or not 0 < len(encoded) <= MAX_BASE64:
        return None
    try:
        raw = base64.b64decode(encoded, validate=True)
        with Image.open(BytesIO(raw), formats=["PNG"]) as src:
            if src.width > 1024 or src.height > 320:
                return None
            image = src.convert("L")
    except (ValueError, OSError, Image.DecompressionBombError):
        return None
    bounds = image.point(lambda p: 255 if p < 175 else 0).getbbox()
    if not bounds:
        return None
    content = image.crop(bounds)
    padded = ImageOps.expand(content, border=max(1, round(content.height / 8)), fill=255)
    width = min(736, math.ceil(48 * padded.width / padded.height))
    line = padded.resize((width, 48), Image.Resampling.BILINEAR)
    return np.asarray(line, dtype=np.float32) / 127.5 - 1.


def _read(session, images):
    """Batch inference and CTC decoding. Only the model's embedded dictionary is used."""
    import numpy as np

    alphabet = [""] + session.get_modelmeta().custom_metadata_map["character"].splitlines() + [" "]
    name = session.get_inputs()[0].name
    readings = [None] * len(images)
    prepared = [(i, matrix) for i, png in enumerate(images)
                if (matrix := _preprocess(png)) is not None]
    for start in range(0, len(prepared), 8):
        batch = prepared[start:start + 8]
        width = max(128, math.ceil(max(m.shape[1] for _, m in batch) / 32) * 32)
        tensor = np.zeros((len(batch), 3, 48, width), np.float32)
        for j, (_, matrix) in enumerate(batch):
            tensor[j, :, :, :matrix.shape[1]] = matrix
        output = session.run(None, {name: tensor})[0]
        for (idx, _), probabilities in zip(batch, output):
            ids = probabilities.argmax(axis=1)
            used = (ids != 0) & np.r_[True, ids[1:] != ids[:-1]]
            text = "".join(alphabet[j] for j in ids[used]).strip()
            # This threshold only screens weak signals. Strong readings can still
            # be wrong, so callers must only compare with pre-existing candidates.
            if text and np.mean(probabilities.max(axis=1)[used]) >= .80:
                readings[idx] = text
    return readings


def _self_test(vendor):
    """Check the pinned graph using the same Pillow and runtime as a real scan."""
    session = _session(vendor)
    from PIL import Image
    with Image.open(HERE / "public/example.png", formats=["PNG"]) as sample:
        value = sample.convert("L").crop((300, 121, 558, 202))
    data = BytesIO()
    value.save(data, "PNG")
    print(_read(session, [base64.b64encode(data.getvalue()).decode("ascii")])[0])


if __name__ == "__main__" and len(sys.argv) == 3 and sys.argv[1] == "--self-test":
    _self_test(Path(sys.argv[2]))
elif __name__ == "__main__" and sys.argv[1:] == ["--worker"] and available():
    try:
        payload = sys.stdin.buffer.read(MAX_BYTES + 1024)
        inputs = json.loads(payload)
        if isinstance(inputs, list) and 0 < len(inputs) <= MAX_CROPS:
            session = _session(VENDOR, os.environ.get(third_integrity.STAMP_ENV))
            json.dump(_read(session, inputs), sys.stdout)
    except Exception:
        # Never include input data, including damaged PNGs, in logs or errors.
        sys.exit(1)
