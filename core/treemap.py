"""Dependency-free squarified treemap layout."""

def _worst_ratio(row, side):
    if not row or side <= 0:
        return float("inf")
    total = sum(area for _, area in row)
    smallest = min(area for _, area in row)
    largest = max(area for _, area in row)
    if smallest <= 0 or total <= 0:
        return float("inf")
    side_sq = side * side
    total_sq = total * total
    return max((side_sq * largest) / total_sq, total_sq / (side_sq * smallest))


def layout_treemap(items, x, y, width, height):
    """Return (item, x, y, width, height) tiles with area proportional to size."""
    clean = [(item, max(0.0, float(item.get("size", 0)))) for item in items]
    clean = [(item, size) for item, size in clean if size > 0]
    if not clean or width <= 0 or height <= 0:
        return []
    clean.sort(key=lambda pair: pair[1], reverse=True)
    total = sum(size for _, size in clean)
    scale = width * height / total
    remaining = [(item, size * scale) for item, size in clean]
    output = []
    left, top, w, h = float(x), float(y), float(width), float(height)
    row = []

    def place_row(entries, rx, ry, rw, rh):
        area = sum(area for _, area in entries)
        rectangles = []
        if rw >= rh:
            strip_h = area / rw if rw else 0
            cursor = rx
            for item, item_area in entries:
                tile_w = item_area / strip_h if strip_h else 0
                rectangles.append((item, cursor, ry, tile_w, strip_h))
                cursor += tile_w
            return rectangles, rx, ry + strip_h, rw, max(0.0, rh - strip_h)
        strip_w = area / rh if rh else 0
        cursor = ry
        for item, item_area in entries:
            tile_h = item_area / strip_w if strip_w else 0
            rectangles.append((item, rx, cursor, strip_w, tile_h))
            cursor += tile_h
        return rectangles, rx + strip_w, ry, max(0.0, rw - strip_w), rh

    while remaining:
        candidate = remaining[0]
        side = min(w, h)
        if not row or _worst_ratio(row + [candidate], side) <= _worst_ratio(row, side):
            row.append(candidate)
            remaining.pop(0)
        else:
            tiles, left, top, w, h = place_row(row, left, top, w, h)
            output.extend(tiles)
            row = []
    if row:
        tiles, left, top, w, h = place_row(row, left, top, w, h)
        output.extend(tiles)
    return output
