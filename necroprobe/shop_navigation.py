"""A plain Python reading of one picture (cells, gold, goods).

The product reads pictures in patches/loopctrl/ngg2/NG2Perception.c; this is
the separate reading its tests compare it with. Nothing starts it.
"""
from dataclasses import dataclass

from PIL import Image, ImageChops, ImageFilter, ImageStat


SIZE = (896, 414)
ORIGIN = (448, 207)
TILE = 36
DIRECTIONS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}
_POSITIVE = [0] + [255] * 255
_HUD = ((0, 0, 143, 140), (663, 0, 896, 80), (717, 315, 896, 414),
        (0, 380, 896, 414), (429, 0, 465, 45),
        (866, 45, 896, 290))
_SIGNATURE_SIZE = (224, 104)


def _add(point, delta):
    return point[0] + delta[0], point[1] + delta[1]


def _overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _colour_mask(channels, sign=False):
    red, green, blue = channels
    mask = red.point([255 if value > (57 if sign else 52) else 0 for value in range(256)])
    low_g, high_g, high_b = (865, 1050, 240) if sign else (685, 920, 580)
    for left, right in ((green, red.point([value * low_g // 1000 for value in range(256)])),
                        (red.point([(value * high_g + 999) // 1000 for value in range(256)]), green),
                        (green.point([(value * high_b + 999) // 1000 for value in range(256)]), blue)):
        mask = ImageChops.darker(mask, ImageChops.subtract(left, right).point(_POSITIVE))
    if not sign:
        mask = ImageChops.darker(mask, ImageChops.subtract(
            blue, green.point([value * 7 // 100 for value in range(256)])).point(_POSITIVE))
    for box in _HUD:
        mask.paste(0, box)
    return mask


@dataclass
class Scene:
    tiles: dict
    gold: set
    goods: str
    protected: set
    signature: bytes

    def summary(self):
        return {"tiles": [[*point, kind] for point, kind in sorted(self.tiles.items())],
                "gold": [list(p) for p in sorted(self.gold)], "goods": self.goods,
                "protected": [list(p) for p in sorted(self.protected)]}


def _peaks(mask):
    density = mask.filter(ImageFilter.BoxBlur(14))
    result = []
    for _ in range(12):
        high = density.getextrema()[1]
        if high < 96:
            break
        top = density.point([255 if value == high else 0 for value in range(256)]).getbbox()
        y = top[1]
        row = density.crop((0, y, SIZE[0], y + 1))
        x = row.point([255 if value == high else 0 for value in range(256)]).getbbox()[0]
        result.append((x, y))
        density.paste(0, (max(0, x - 23), max(0, y - 23), min(SIZE[0], x + 24), min(SIZE[1], y + 24)))
    return result


def _price_line(white, cx, sign_y):
    """The core's reading of one price (``ng2_goods_price_line``): the lowest line of white in the
    band below the item, 7 rows or more without a gap and 18 pixels; ``(top, last)`` or ``None``."""
    counts = [white.crop((cx - 11, y, cx + 12, y + 1)).histogram()[255] for y in range(sign_y + 69, sign_y + 92)]
    last = max((k for k, count in enumerate(counts) if count), default=-1)
    top = last
    while top > 0 and counts[top - 1] and last - top < 7:
        top -= 1
    if last < 0 or last > 21 or last - top < 6 or sum(counts[top:last + 1]) < 18:
        return None
    return sign_y + 69 + top, sign_y + 69 + last


def _one_row(prices, sign_y):
    """The core's layout of three prices (``ng2_price_row_layout``): one row; a chest's price hangs lower."""
    def band(lines):
        return min(top for top, _ in lines) >= sign_y + 69 and max(last for _, last in lines) < min(
            sign_y + 89, min(top for top, _ in lines) + 9)
    if band(prices):
        return True
    return sum(sign_y + 82 <= top <= sign_y + 84 and sign_y + 88 <= last <= sign_y + 90
               and band(prices[:k] + prices[k + 1:]) and last > max(row for _, row in prices[:k] + prices[k + 1:])
               for k, (top, last) in enumerate(prices)) == 1


def _merchandise(gray, channels):
    """看板候補と同一baselineの価格3列、各商品画素を別々に要求。"""
    sign_mask = _colour_mask(channels, sign=True)
    peaks = _peaks(sign_mask) if sign_mask.getbbox() else []
    if not peaks:
        return "unknown", set()
    red, green, blue = channels
    low = ImageChops.darker(red, ImageChops.darker(green, blue))
    high = ImageChops.lighter(red, ImageChops.lighter(green, blue))
    white = ImageChops.darker(low.point([255 if v > 140 else 0 for v in range(256)]),
                            ImageChops.subtract(high, low).point([255 if v < 40 else 0 for v in range(256)]))
    bright = gray.point([255 if v > 55 else 0 for v in range(256)])
    partial = set()
    for x, y in peaks:
        for left in (x, x - 72):
            xs = (left, left + 36, left + 72)
            if xs[0] < 18 or xs[-1] >= 878:
                continue
            for dy in (-4, -2, 0, 2, 4, 6):
                sign_y = y + dy
                cells = {(round((cx - ORIGIN[0]) / TILE), round((sign_y + 48 - ORIGIN[1]) / TILE)) for cx in xs}
                # Protect both possible three-slot interpretations before the
                # prices become readable; missing prices never permit a step.
                partial.update(cells)
                if sign_y < 0 or sign_y + 92 > 414:
                    continue
                prices = [_price_line(white, cx, sign_y) for cx in xs]
                items = [bright.crop((cx - 17, sign_y + 24, cx + 18, sign_y + 66)).histogram()[255] for cx in xs]
                full_box = (xs[0] - 18, sign_y + 24, xs[-1] + 18, sign_y + 89)
                if (all(prices) and min(items) >= 24 and _one_row(prices, sign_y)
                        and not any(_overlap(full_box, box) for box in _HUD)):
                    return "visible", cells
    return ("partial", partial) if partial else ("unknown", set())


def _gates(tiles):
    result = {}
    for point, kind in tiles.items():
        if kind not in ("floor", "door", "dirt", "stone", "wood"):
            continue
        x, y = point
        for tangent, normal in (((1, 0), (0, 1)), ((0, 1), (1, 0))):
            if (tiles.get((x - tangent[0], y - tangent[1])) == "gold" and
                    tiles.get((x + tangent[0], y + tangent[1])) == "gold"):
                result[point] = (_add(point, normal), (x - normal[0], y - normal[1]))
    return result


def _shop_interior_floor(tiles, goods):
    """TEST149: the shop interior has no dirt wall. Mirror of
    ng2_shop_interior_floor (NG2ShopPriceGeometry.h): with goods on screen,
    when the GOLD/ITEM cells span exactly 7 columns (the shop with its side
    walls) and both end columns hold GOLD, DIRT strictly inside their
    bounding box is the unlit shop floor; a GOLD cell strictly inside
    contradicts the one room. Only DIRT changes. The middle column above the
    lowest item row (all of it without item cells) is the shopkeeper's and
    never changes (review P1-3)."""
    if goods == "unknown":
        return 0
    shop = [p for p, kind in tiles.items() if kind in ("gold", "item")]
    if not shop:
        return 0
    x0, x1 = min(x for x, _ in shop), max(x for x, _ in shop)
    y0, y1 = min(y for _, y in shop), max(y for _, y in shop)
    gold = [p for p, kind in tiles.items() if kind == "gold"]
    walls = {x for x, _ in gold}
    if (x1 - x0 != 6 or x0 not in walls or x1 not in walls
            or any(x0 < x < x1 and y0 < y < y1 for x, y in gold)):
        return 0
    middle = x0 + 3
    rows = [y for _, y in (p for p, kind in tiles.items() if kind == "item")]
    item_y = max(rows) if rows else None
    inside = [p for p, kind in tiles.items()
              if kind == "dirt" and x0 < p[0] < x1 and y0 < p[1] < y1
              and not (p[0] == middle and (item_y is None or p[1] < item_y))]
    for point in inside:
        tiles[point] = "floor"
    return len(inside)


def scan(image):
    if not isinstance(image, Image.Image) or image.size != SIZE or image.mode != "RGB":
        return Scene({}, set(), "unknown", set(), b"")
    gray = image.convert("L")
    channels = image.split()
    gold_mask = _colour_mask(channels)
    tiles = {(0, 0): "floor"}
    for j in range(-5, 5):
        for i in range(-11, 12):
            if i == j == 0:
                continue
            x, y = ORIGIN[0] + TILE * i, ORIGIN[1] + TILE * j
            box = (x - 12, y - 12, x + 13, y + 13)
            if any(_overlap(box, hud) for hud in _HUD):
                continue
            point = (i, j)
            if gold_mask.crop(box).histogram()[255] >= 280:
                tiles[point] = "gold"
                continue
            stats = ImageStat.Stat(image.crop(box))
            r, g, b = stats.median
            spread_enough = max(stats.stddev) >= 2
            if r < 6 or g < 3:
                continue
            # Positive dark-floor evidence. The old catch-all floor branch is
            # deliberately absent; warm dirt and bright grey stone stay blocked.
            dark_floor = (r <= 38 and 44 * r <= 100 * b <= 90 * r
                          and 40 * r <= 100 * g <= 90 * r and abs(g-b) <= max(2,.18*r))
            # TEST019: lit floor around the player reaches medians39..45.
            # TEST057: calibrate only lower B for observed small colour changes.
            # RGB R/B changes of one unit move 55*R-100*B by at most155.
            # The other hue, texture and brightness bounds still apply.
            bright_floor = (38 < r <= 52 and 55*r <= 100*b + 155 and 100*b <= 70*r
                            and 45*r <= 100*g <= 68*r and abs(g-b) <= max(2,.12*r))
            if (dark_floor or bright_floor) and spread_enough:
                tiles[point] = "floor"
            elif r > 40 and 100 * b > 53 * r and 100 * g > 69 * r:
                tiles[point] = "stone"
            elif 100 * b < 55 * r and 100 * g > 42 * r:
                tiles[point] = "dirt"
            elif (35 <= r <= 140 and g >= 8 and 18*r <= 100*g <= 42*r
                  and 100*b <= 25*r and spread_enough):
                tiles[point] = "wood"
    for point in _gates(tiles):
        if tiles[point] in ("dirt", "stone", "wood"):
            tiles[point] = "door"
    # 木色だけでは扉にしない。現在見える金壁に両側を挟まれたセルだけ。
    tiles = {p:kind for p,kind in tiles.items() if kind != "wood"}
    goods, items = _merchandise(gray, channels)
    protected = set(items)
    for point in items:
        protected.update(_add(point, delta) for delta in DIRECTIONS.values())
        tiles[point] = "item"
    _shop_interior_floor(tiles, goods)
    # Direct sparse sampling keeps 36px=9 samples, 32px tween=8 samples. This
    # neither stretches the image nor invents interpolated image pixels.
    raw = gray.tobytes()
    signature = b"".join(raw[y * SIZE[0]:(y + 1) * SIZE[0]:4] for y in range(0, SIZE[1], 4))
    return Scene(tiles, {p for p, kind in tiles.items() if kind == "gold"}, goods, protected, signature)
