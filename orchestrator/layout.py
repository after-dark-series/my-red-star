"""Application-owned layout contract for new ordinary A5 page plans."""

A5_WIDTH, A5_HEIGHT, DPI = 1748, 2480, 300
COLUMNS, ROWS = 2, (3,)
MARGIN_X, MARGIN_TOP, MARGIN_BOTTOM = 66, 75, 100
GUTTER_X, GUTTER_Y = 36, 35


def grid(rows):
    """Outer frame bounds; scene apertures subtract the catalog frame insets."""
    width = (A5_WIDTH - 2 * MARGIN_X - GUTTER_X) // 2
    available = A5_HEIGHT - MARGIN_TOP - MARGIN_BOTTOM - (rows - 1) * GUTTER_Y
    cells = []
    for row in range(rows):
        y0 = MARGIN_TOP + row * GUTTER_Y + round(row * available / rows)
        y1 = MARGIN_TOP + row * GUTTER_Y + round((row + 1) * available / rows)
        for column in range(COLUMNS):
            cells.append({'column': column + 1, 'row': row + 1,
                          'x': MARGIN_X + column * (width + GUTTER_X),
                          'y': y0, 'width': width, 'height': y1 - y0})
    return {'rows': rows, 'cells': cells}


def policy():
    return {
        'format': 'A5', 'width': A5_WIDTH, 'height': A5_HEIGHT, 'dpi': DPI,
        'columns': COLUMNS, 'rows': list(ROWS), 'language': 'cs',
        'margins': {'left': MARGIN_X, 'right': MARGIN_X,
                    'top': MARGIN_TOP, 'bottom': MARGIN_BOTTOM},
        'gutters': {'horizontal': GUTTER_X, 'vertical': GUTTER_Y},
        'merges': 'Adjacent cells may merge horizontally or vertically.',
        'subdivisions': 'Do not subdivide rows; reserve room for bubbles and narration.',
        'scope': 'New ordinary A5 plans only; preserve existing layouts and authored spreads.',
        'grids': [grid(rows) for rows in ROWS],
    }


def applies(page):
    return (page.get('throughPage') is None and int(page.get('width')) == A5_WIDTH
            and int(page.get('height')) == A5_HEIGHT)


def validate(page, boxes):
    """Check new layouts; existing plans are never silently migrated to this grid."""
    if not applies(page):
        return
    near = lambda a, b: abs(a - b) <= 1
    for rows in ROWS:
        cells = grid(rows)['cells']
        left, right = cells[0], cells[1]
        spans = [(left['x'], left['x'] + left['width']),
                 (right['x'], right['x'] + right['width']),
                 (left['x'], right['x'] + right['width'])]
        bands = [(c['y'], c['y'] + c['height']) for c in cells[::2]]
        def fits(box):
            x0, y0, x1, y1 = box
            if not any(near(x0, a) and near(x1, b) for a, b in spans):
                return False
            merged = any(near(y0, a) and near(y1, d)
                         for i, (a, _) in enumerate(bands) for _, d in bands[i:])
            return merged
        if all(fits(box) for box in boxes):
            return
    raise ValueError('New A5 frames must follow the application grid: two columns, at most three rows; no row subdivisions')
