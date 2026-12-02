"""Hand-built pixel handwriting for notebooks and labels (1 px pencil strokes on the game grid).

Glyphs are 5 rows tall (caps / digits / ascenders), lowercase x-height 4, one descender row.
write() puts a word ON a ruled notebook line, following the page's slant: each letter stays upright
and is lifted by the line's slope, so the words follow the page instead of floating flat on it.

    page = dict(x0=36, y0=269, slope=0.20, gap=12, drift=-3.6)   # line 0 start, slant, line gap, start drift
    write(draw, "BEAD SIZES", page, line=0, x=0, colour=(78, 70, 82))
"""
G = {
    # capitals + digits (rows 0-4)
    "A": [".#.", "#.#", "###", "#.#", "#.#"], "B": ["##.", "#.#", "##.", "#.#", "##."],
    "C": [".##", "#..", "#..", "#..", ".##"], "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "E": ["###", "#..", "##.", "#..", "###"], "I": ["###", ".#.", ".#.", ".#.", "###"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"], "O": [".#.", "#.#", "#.#", "#.#", ".#."],
    "P": ["##.", "#.#", "##.", "#..", "#.."], "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "S": [".##", "#..", ".#.", "..#", "##."], "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "Y": ["#.#", "#.#", ".#.", ".#.", ".#."], "Z": ["###", "..#", ".#.", "#..", "###"],
    "0": [".#.", "#.#", "#.#", "#.#", ".#."], "1": [".#", "##", ".#", ".#", ".#"],
    "6": [".##", "#..", "##.", "#.#", ".#."], "8": ["###", "#.#", "###", "#.#", "###"],
    "/": ["..#", "..#", ".#.", "#..", "#.."],
    # lowercase (row 0 = ascender only; x-height rows 1-4; row 5 = descender)
    "a": ["...", ".##", "#.#", "#.#", ".##"], "c": ["...", ".##", "#..", "#..", ".##"],
    "d": ["..#", ".##", "#.#", "#.#", ".##"], "e": ["...", ".#.", "###", "#..", ".##"],
    "f": [".##", ".#.", "###", ".#.", ".#."], "i": ["#", ".", "#", "#", "#"],
    "j": [".#", "..", ".#", ".#", ".#", "#."], "l": ["#", "#", "#", "#", "#"],
    "m": [".....", "####.", "#.#.#", "#.#.#", "#.#.#"], "n": ["...", "##.", "#.#", "#.#", "#.#"],
    "o": ["...", ".#.", "#.#", "#.#", ".#."], "r": ["...", "#.#", "##.", "#..", "#.."],
    "s": ["...", ".##", "##.", "..#", "##."], "t": [".#.", "###", ".#.", ".#.", "..#"],
    "u": ["...", "#.#", "#.#", "#.#", ".##"],
}
SPACE, KERN = 3, 1


def _line_y(page, line, x):
    sx = page["x0"] + page["drift"] * line
    return page["y0"] + page["gap"] * line + page["slope"] * (x - sx)


def _px(draw, x, y, c):
    draw.point((int(round(x)), int(round(y))), fill=c)


def write(draw, text, page, line, x, colour):
    """Write `text` on ruled line `line`, starting `x` px after that line's start."""
    cx = page["x0"] + page["drift"] * line + x
    for ch in text:
        if ch == " ":
            cx += SPACE
            continue
        g = G[ch]
        w = len(g[0])
        base = int(round(_line_y(page, line, cx + w / 2))) - 1          # each letter upright, riding the slanted rule
        for col in range(w):
            for row, bits in enumerate(g):
                if bits[col] == "#":
                    _px(draw, cx + col, base - (4 - row), colour)
        cx += w + KERN
    return cx


def sketch_circle(draw, page, line, x, r, colour):
    """A small pencil circle (a bead) resting on a ruled line."""
    import math
    cx = page["x0"] + page["drift"] * line + x + r
    cy = _line_y(page, line, cx) - 1 - r
    pts = set()
    for k in range(64):
        a = 2 * math.pi * k / 64
        pts.add((int(round(cx + r * math.cos(a))), int(round(cy + r * math.sin(a)))))
    for p in pts:
        draw.point(p, fill=colour)


def sketch_rect(draw, page, line, x, w, h, colour, holes=0):
    """A small pencil box (a mould) whose top and bottom follow the page slant, with round
    cavities drawn inside."""
    x0 = page["x0"] + page["drift"] * line + x
    for i in range(w + 1):
        xx = x0 + i
        yb = _line_y(page, line, xx) - 1
        _px(draw, xx, yb, colour)
        _px(draw, xx, yb - h, colour)
    for xx in (x0, x0 + w):
        yb = _line_y(page, line, xx) - 1
        for j in range(h + 1):
            _px(draw, xx, yb - j, colour)
    for k in range(holes):
        cx = x0 + (k + 1) * w / (holes + 1)
        cy = _line_y(page, line, cx) - 1 - h / 2
        for dx, dy in [(-1, -2), (0, -2), (1, -2), (-2, -1), (2, -1), (-2, 0), (2, 0), (-2, 1), (2, 1), (-1, 2), (0, 2), (1, 2)]:
            _px(draw, cx + dx, cy + dy, colour)
