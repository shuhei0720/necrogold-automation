"""One drawn gold shop, as the game shows it with item names hidden.

Made-up pictures from public drawing data (item, chest, sign and merchant
sprites); they say nothing about the accuracy on a phone.  The left item's
centre is at ``left`` and the shop's cell line at ``sy`` in the 896x414
picture, so a shop at cell (ax, ay) is drawn at (448+36*ax, 159+36*ay).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT, CELL = 896, 414, 36
FLOOR, WALL, MORTAR, FACE, INK = (27, 17, 15), (205, 160, 40), (80, 58, 15), (220, 210, 10), (245, 245, 245)
# The digits as the game draws them at this size: five pixels wide, one between (a 1 shows as one column).
DIGITS = {'0': ('11111', '11011', '11011', '11011', '11011', '11011', '11111'),
          '1': ('00100',) * 7,
          '2': ('11111', '00011', '00011', '11111', '11000', '11000', '11111'),
          '5': ('11111', '11000', '11000', '11111', '00011', '00011', '11111'),
          '8': ('11111', '11011', '11011', '11111', '11011', '11011', '11111')}
PRICE_TOP, CHEST_TOP, ITEM_TOP = 78, 49, 35
INPUTS = {'goods': 'tests/data/shop_drawing_products.json', 'chest': 'tests/data/shop_drawing_chest.json',
          'signs': 'tools/ring_native/goldshop_auth_features094.json', 'ring': 'tools/ring_native/target_ring_features.json'}


def load(root=ROOT):
    data = {name: json.loads((Path(root) / path).read_text()) for name, path in INPUTS.items()}
    return {'goods': data['goods']['entries'], 'chest': data['chest']['entry'], 'ring': data['ring']['icons'],
            'glyph': data['signs']['shop_glyphs'][0], 'merchant': data['signs']['merchant_icons'][0]}


DATA = load()


def cell(ax, ay):
    return 448 + CELL * ax, 159 + CELL * ay


def put(pixels, x, y, colour):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        at = 4 * (y * WIDTH + x)
        pixels[at:at + 4] = bytes((*colour, 255))


def box(pixels, x0, y0, width, height, colour):
    for y in range(y0, y0 + height):
        for x in range(x0, x0 + width):
            put(pixels, x, y, colour)


def rows(pixels, x0, y0, lines, colour):
    for y, line in enumerate(lines):
        bits = int(line, 16)
        for x in range(bits.bit_length()):
            if bits >> x & 1:
                put(pixels, x0 + x, y0 + y, colour)


def sprite(pixels, x0, y0, icon):
    for x, y, r, g, b in icon['bright']:
        put(pixels, x0 + x, y0 + y, (r, g, b))
    for x, y in icon['dark']:
        put(pixels, x0 + x, y0 + y, (0, 0, 0))


def price(pixels, cx, top, text='100'):
    start = cx - 3 * len(text) + 1
    for index, digit in enumerate(text):
        for y, line in enumerate(DIGITS[digit]):
            for x, bit in enumerate(line):
                if bit == '1':
                    put(pixels, start + 6 * index + x, top + y, INK)


def clear_slot(pixels, cx, sy):
    """The floor of one place for goods, above its price."""
    box(pixels, cx - 18, sy + 24, 36, 44, FLOOR)


def goods(pixels, cx, sy, what):
    """``what`` is a number of an ordinary item, 'chest', 'ring' or None (nothing there)."""
    if what is None:
        return
    if what == 'chest':
        entry, top = DATA['chest'], sy + CHEST_TOP
        shape = entry['container_shape']
        box(pixels, cx - 18, top, shape['width'], shape['height'], (60, 60, 60))
        rows(pixels, cx - 18, top, shape['dark_rows_hex'], (12, 8, 7))
        rows(pixels, cx - 18, top, shape['gold_rows_hex'], (220, 160, 15))
        sprite(pixels, cx - 18, top, entry['icons'][0])
        return
    icon = DATA['ring'][0] if what == 'ring' else DATA['goods'][what]['icons'][0]
    sprite(pixels, cx - icon['width'] // 2, sy + ITEM_TOP, icon)


def sign(pixels, cx, sy, glyph=True):
    box(pixels, cx - 15, sy - 14, 30, 29, FACE)
    if glyph:
        rows(pixels, cx - 12, sy - 3, DATA['glyph']['rows_hex'], (0, 0, 0))


def shop(left=301, sy=117, items=(0, 1, 2), signs=(0,), glyph=True, merchant=True, walls=True,
         prices=('100', '100', '100'), price_tops=(PRICE_TOP,) * 3, background=(0, 0, 0)):
    """The whole picture.  ``signs`` are the places (0 or 2) that show a sign; a price of
    None is not drawn; ``price_tops`` are measured from ``sy``."""
    pixels = bytearray(bytes((*background, 255)) * (WIDTH * HEIGHT))
    for y in range(sy - 35, sy + 111):
        for x in range(left - 90, left + 163):
            if left - 54 <= x < left + 126:
                phase = ((x - left) // 6 + (y - sy) // 6) % 3
                put(pixels, x, y, (25 + 4 * phase, 17 + 2 * phase, 15 + 2 * phase))
            elif walls:
                put(pixels, x, y, WALL if (x - left) % 12 and (y - sy) % 6 else MORTAR)
    for place in signs:
        sign(pixels, left + CELL * place, sy, glyph)
    if merchant:
        sprite(pixels, left + CELL - 18, sy - 39, DATA['merchant'])
    for place in range(3):
        goods(pixels, left + CELL * place, sy, items[place])
        if prices[place] is not None:
            price(pixels, left + CELL * place, sy + price_tops[place], prices[place])
    return pixels
