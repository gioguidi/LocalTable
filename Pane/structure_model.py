"""Isolated CPU layout worker. It receives pixels and returns geometry only."""
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import third_integrity
import third_reader


def detect(session, source):
    # Load dependencies only after verifying the local package.
    import numpy as np
    from PIL import Image

    with Image.open(source, formats=["PNG"]) as image:
        width, height = image.size
        if width * height > 4_000_000 or max(image.size) > 4096:
            raise ValueError("Image too large for structure recognition")
        scale = 1000 / max(image.size)
        size = tuple(max(1, round(d * scale)) for d in image.size)
        rgb = image.convert("RGB").resize(size, Image.Resampling.BICUBIC)
        pixels = np.asarray(rgb, dtype=np.float32) / 255
    pixels = (pixels - np.float32([.485, .456, .406])) / np.float32([.229, .224, .225])
    tensor = np.ascontiguousarray(pixels.transpose(2, 0, 1)[None])
    logits, boxes = session.run(None, {"pixel_values": tensor})
    scores = np.exp(logits[0] - logits[0].max(axis=-1, keepdims=True))
    scores /= scores.sum(axis=-1, keepdims=True)
    out = []
    for prob, box in zip(scores, boxes[0], strict=True):
        kind = int(prob.argmax())
        if kind >= 3 or prob[kind] < .5:
            continue
        x, y, dx, dy = map(float, box)
        bounds = [max(0, round((x - dx / 2) * width)), max(0, round((y - dy / 2) * height)),
                  min(width, round((x + dx / 2) * width)), min(height, round((y + dy / 2) * height))]
        out.append((("table", "column", "row")[kind], bounds, float(prob[kind])))
    return out


if __name__ == "__main__":
    model = third_reader.verified_session(
        third_reader.VENDOR, os.environ.get(third_integrity.STAMP_ENV),
        HERE / third_integrity.LAYOUT_NAME, third_integrity.LAYOUT_SHA256)
    json.dump(detect(model, sys.stdin.buffer), sys.stdout, allow_nan=False)
