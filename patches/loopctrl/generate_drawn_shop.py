#!/usr/bin/env python3
"""The drawn shop of the Runtime cases (tests/shop_drawing.py) as a C header.

It is one rectangle of the picture, stored as runs of one colour, so a case
can put it where the player's place shows it.
"""
import argparse
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('shop_drawing', ROOT / 'tests/shop_drawing.py')
drawing = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(drawing)
LEFT, TOP, WIDTH, HEIGHT = 90, 35, 253, 146    # of the rectangle, from the left item and the cell line
PLACE, SHOP = (-5, 0), dict(items=(0, 'chest', 2), price_tops=(78, 83, 78))    # its cell, seen from the origin


def header():
    left, sy = drawing.cell(*PLACE)
    pixels = bytes(drawing.shop(left=left, sy=sy, **SHOP))
    text = ['/* Drawn by generate_drawn_shop.py; not phone pixels. */', '#ifndef NG2_DRAWN_SHOP_H',
            '#define NG2_DRAWN_SHOP_H', '#include <stdint.h>',
            'typedef struct {uint16_t count;uint8_t r,g,b;} NG2DrawnShopRun;',
            'enum {ng2_drawn_shop_left=%d,ng2_drawn_shop_top=%d,ng2_drawn_shop_width=%d};' % (left - LEFT, sy - TOP, WIDTH),
            'static const NG2DrawnShopRun ng2_drawn_shop[] = {']
    for y in range(sy - TOP, sy - TOP + HEIGHT):
        row = pixels[4 * (y * drawing.WIDTH + left - LEFT):4 * (y * drawing.WIDTH + left - LEFT + WIDTH)]
        start = 0
        while start < WIDTH:
            colour, end = row[4 * start:4 * start + 3], start + 1
            while end < WIDTH and row[4 * end:4 * end + 3] == colour:
                end += 1
            text.append(' {%d,%d,%d,%d},' % (end - start, *colour))
            start = end
    return '\n'.join(text + ['};', '#endif', ''])


def generate(destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(header())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('header', type=Path)
    generate(parser.parse_args().header)
