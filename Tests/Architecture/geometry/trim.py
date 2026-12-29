"""One experimental crop, determined entirely from the detector's grayscale cell."""
from itertools import accumulate


def trimmed(image, box):
    x, y, end, foot = box
    if not (0 <= x < end <= image.width and 0 <= y < foot <= image.height
            and 12 <= end - x <= 1024 and 10 <= foot - y <= 256):
        return box
    cell = image.crop(tuple(box))
    width, height = cell.size
    median = next(i for i, n in enumerate(accumulate(cell.histogram())) if 2*n >= width*height)
    if median < 100:
        return box
    # Keep isolated strokes (commas, periods, signs and currency included).
    threshold = min(155, median - 30)
    ink = cell.point([255 if v < threshold else 0 for v in range(256)])
    pixels = ink.tobytes()

    def margin(length, extent, column, reverse):
        # Only long, dense strokes near the four edges can be ruling lines.
        for offset in range(length // 6, -1, -1):
            index = length - offset - 1 if reverse else offset
            line = (pixels[index::width] if column
                    else pixels[index*width:(index+1)*width])
            if line.count(255) >= .75 * extent:
                return offset + 1
        return 0

    left, right = (margin(width, height, True, rev) for rev in (False, True))
    top, bottom = (margin(height, width, False, rev) for rev in (False, True))
    bounds = ink.crop((left, top, width-right, height-bottom)).getbbox()
    if not bounds:
        return box
    a, b, c, d = bounds
    # Skip a rule cut when the standard two-pixel trim would touch adjacent ink.
    if ((left and a < 2) or (top and b < 2) or
            (right and width-left-right-c < 2) or (bottom and height-top-bottom-d < 2)):
        return box
    # Retain two clear pixels inside the standard reader's two-pixel trim.
    return [x + left + max(0, a-4), y + top + max(0, b-4),
            min(end-right, x+left+c+4), min(foot-bottom, y+top+d+4)]
