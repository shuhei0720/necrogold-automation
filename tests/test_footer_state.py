"""TEST030: 白いゾーン/フロア文字を、重なる赤いハートと分けて判定。"""
import unittest
from unittest.mock import patch
from PIL import Image,ImageChops
from tools.reference import gold_scan as gold
from test_gold_scan import floor,fixture,FIXTURES

COLORS=((255,70,70),(60,255,60),(90,90,255))
FOOTER=(752,396,856,414)
ZONE=(791,399,804,414)
FLOOR=(842,399,855,414)


def tinted(image,color,background=False):
    result=image.copy();mask=image.crop(FOOTER).convert('L').point([0]*90+[255]*166)
    if background:mask=ImageChops.invert(mask)
    crop=image.crop(FOOTER);crop.paste(color,(0,0,crop.width,crop.height),mask);result.paste(crop,FOOTER[:2])
    return result


class FooterStateTests(unittest.TestCase):
    def test_bright_colored_background_does_not_erase_white_footer(self):
        for color in COLORS:
            image=tinted(floor(),color,background=True)
            self.assertGreaterEqual(Image.new('RGB',(1,1),color).convert('L').getpixel((0,0)),90)
            self.assertFalse(gold._matches(image.convert('L'),'zone_one'))
            self.assertEqual('floor',gold.analyze_image(image)['state'])

    def test_colored_fake_glyphs_never_authorize_floor(self):
        for color in COLORS:
            image=tinted(floor(),color)
            self.assertTrue(gold._matches(image.convert('L'),'zone_one'))
            self.assertTrue(gold._matches(image.convert('L'),'floor_one'))
            self.assertEqual('unknown',gold.analyze_image(image)['state'])

    def test_missing_wrong_or_obscured_digits_stay_unknown(self):
        for box in (ZONE,FLOOR,FOOTER):
            for color in ((0,0,0),*COLORS,(160,160,160)):
                image=tinted(floor(),COLORS[0],background=True);image.paste(color,box)
                self.assertEqual('unknown',gold.analyze_image(image)['state'])
            # The wrong neutral symbol keeps approximately the same occupied area.
            image=tinted(floor(),COLORS[0],background=True)
            glyph=floor().crop(box);image.paste(glyph.transpose(Image.ROTATE_180),box[:2])
            self.assertEqual('unknown',gold.analyze_image(image)['state'])

    def test_other_state_gates_and_full_union_are_unchanged(self):
        # TEST173 premise change (FR-173-FLOOR-LABEL-BRIGHT-WALL): a label in front of a bright neutral wall is
        # read by a second look. The gates of the first look, 'neutral_background' among them, are kept here
        # without it; tests/test_native_label_bright_wall173.py has the same picture read by the product.
        with patch.object(gold,'_matches_over_wall',return_value=False):self.first_look_gates()

    def test_other_state_gates_hold_with_the_second_look(self):
        self.first_look_gates(neutral_background='floor')

    def first_look_gates(self,neutral_background='unknown'):
        base=tinted(floor(),COLORS[0],background=True)
        for fault in ('icon','death','neutral_background'):
            image=base.copy()
            if fault=='icon':image.paste(0,FIXTURES['icon'][0])
            elif fault=='death':fixture(image,'death')
            else:image=tinted(floor(),(160,160,160),background=True)
            self.assertEqual(neutral_background if fault=='neutral_background' else 'unknown',gold.analyze_image(image)['state'])
        fixture(base,'continue');self.assertEqual('pause',gold.analyze_image(base)['state'])
        self.assertEqual('unknown',gold.analyze_image(Image.new('RGB',(414,896)))['state'])
        for color in ((89,89,89),(90,90,90),(200,100,100),(202,100,100)):
            image=tinted(floor(),color)
            self.assertEqual('floor' if color in ((90,90,90),(200,100,100)) else 'unknown',gold.analyze_image(image)['state'])

if __name__=='__main__':unittest.main()
