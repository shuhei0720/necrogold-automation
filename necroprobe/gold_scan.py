"""TEST-014: 896×414の原画像だけを判定する暫定の開幕金壁検出。

全画像のresize/rotateとPythonの全画素ループを行わない。金色の比較、
領域mask、27×27密度窓はPillowのnative演算。閾値は既知画像での暫定値で、
未知の端末画像での精度・所要時間は未確認。unknownはrestartの許可ではない。
"""
import base64
import io
import zlib

from PIL import Image, ImageChops, ImageFilter, ImageStat

SIZE = (896, 414)
FINGERPRINT_LENGTH = 48
# TEST-013の未加工JPEGから固定HUD/メニューの1bit maskを抽出。
# deathのみR12既存1792×828資料をオフライン896×414化して抽出。
# 生画像や外部パスは実行時に必要ない。
_TEMPLATE_DATA = {'continue': ((384, 104, 512, 132),
              180,
              0.74,
              'eNq9j7ENwjAQRX+iSHYRyS5dgSMxABvggiJjMAZdDuEhKBgmozBCBkAyd+eEBZC44vTfv/O3Dfxa3Sas9jhIY9fadj+LXBmhVWlXHkquI21lSdaLPFYOSEHzTm9lj+tEwol4LWHH17XTwoa4qb6gITQgU3gpPiSftjnd5wlP1Vp0o4BeuJFzoEz20H3ZRU9j5ZobPcZOuWd2L+Gz5l/qr83iTHaEf9cH8iMj6w=='),
 'restart': ((357, 256, 538, 284),
             180,
             0.74,
             'eNrN0DEOwjAMBdCfOgIPCHlkqIS5B0OOwjEYO3GuHqVH6NgBCZy4gUiIFZHF0ZPzaxf4m9PVItFKrPKdw8r0eDM13dTwUu60GAds55Ujg60wFxapX2NPcYasscK4BBnUWSWBJmNlUuOUOeImx3vX+/vMZebYLCiHwuo8GlNuEhNrULvsgPTa27kM0YQk52R8Aoa6ZY7t87ApjMMGbcjnrz5nnnC1Z3vo3HT/+DwBq5wVvQ=='),
 'icon': ((429, 6, 465, 42), 55, 0.8, 'eNpjYMAHmP8w/sEkmKlMMGKw8AMA5CwvxQ=='),
 'footer': ((752, 396, 856, 414),
            90,
            0.65,
            'eNqVzsEJhTAQBNAJEeJhC/AYCPyz4F0sZYXfhwEb+iWsXViMqGNOehH+3h47DAP8fy7e8buhXYHyDAcB9FHCNpl3+YGamSSodEhjRtoRCz4uo9uhBV+CMRM0OhhhcLOgJcYL3gtUjQis5g6bltfVJ7bzHl0='),
 'zone_one': ((791, 399, 804, 414), 90, 0.78, 'eNpjYIAANiBsA5Mgug0qCgAU7gGx'),
 'floor_one': ((842, 399, 855, 414), 90, 0.78, 'eNpjYIAANiBsA5Mgug0qCgAU7gGx'),
 'death': ((312, 312, 582, 336),
           140,
           0.64,
           'eNrN0j1OhUAQB/D/woaPhADmNRTGt4UHwN4EoonnIBav1Rs4aGNhrLXyKs+Eg3AEsHomRpxZQDQxsbFwCdnJ7m93ZheAv2jm5+GYX9dGdQAoQEscjAsyifcISuF0BxAWgUX4RyxWucxSuYiTRQw94BW9FcseaTqKdWvrGO6ULWQSnogpS15xH60fYteRkaEVkUg3CyPHC4o0eeo4cBzehVNoR4SxojTnOZ/L1MDFGxPYImwd8N9FNGYjonrOcJvL2mKnNSJOl6aJCHVfnRkWzaZ4JTPtoXEoJUxnUVsWKW6SbkXzjWubxWAWqJDjWpESITcdaNXIZDAtIJQsSHnbT/ES6y+Cr6fkXSjUNGfJnG/fZWplGNUiLjm+GgU5o4jgwyVUYfbIwpVb5wMdz4KTtNjnBweq6+v2t9+L8G/aBzi1QXA=')}


def _template(spec):
    box, cutoff, minimum, encoded = spec
    mask = Image.frombytes("1", (box[2] - box[0], box[3] - box[1]),
                           zlib.decompress(base64.b64decode(encoded))).convert("L")
    return box, [255 if value >= cutoff else 0 for value in range(256)], minimum, mask


_TEMPLATES = {name: _template(spec) for name, spec in _TEMPLATE_DATA.items()}
_POSITIVE = [0] + [255] * 255
_RED = [255 if value > 52 else 0 for value in range(256)]
_G_LOWER = [value * 685 // 1000 for value in range(256)]
_G_UPPER = [(value * 92 + 99) // 100 for value in range(256)]
_B_LOWER = [value * 7 // 100 for value in range(256)]
_B_UPPER = [(value * 58 + 99) // 100 for value in range(256)]
_EXCLUDED = ((0, 0, 143, 54), (663, 0, 896, 80), (717, 315, 896, 414),
             (405, 321, 485, 414), (0, 380, 896, 414))
_TERRAIN = tuple((224 + col * 56, 70 + row * 48, 280 + col * 56, 118 + row * 48)
                 if not (2 <= col <= 5 and 2 <= row <= 4) else None
                 for row in range(6) for col in range(8))


def _matches(gray, name):
    box, table, minimum, reference = _TEMPLATES[name]
    observed = gray.crop(box).point(table)
    intersection = ImageChops.darker(observed, reference).histogram()[255]
    union = ImageChops.lighter(observed, reference).histogram()[255]
    return intersection >= minimum * max(1, union)



def _vertical_icon(mask):
    """13px未満の縦成分を除く。欠けた棒を補わず、crop外は黒として扱う。"""
    width, height = mask.size
    eroded = mask
    for dy in range(-6, 7):
        eroded = ImageChops.darker(eroded, mask.crop((0, -dy, width, height-dy)))
    opened = eroded
    for dy in range(-6, 7):
        opened = ImageChops.lighter(opened, eroded.crop((0, -dy, width, height-dy)))
    return opened


def _matches_pause_icon_neutral(image, gray):
    """半透明のpause棒を保持し、背後の金壁の強い色だけ除く暫定判定。

    36×36原寸crop内の輝度>=55（不一致時は85）かつ2*最小RGB>=最大RGB。参照maskは
    切り詰めず、通常の全unionで形状を照合する。両閾値で不一致の場合のみ、
    商品名の短い縦成分を除いて再照合する。未知画像精度は未検証。
    """
    box, table, minimum, reference = _TEMPLATES['icon']
    with image.crop(box) as crop:
        red, green, blue = crop.split()
        low = ImageChops.darker(red, ImageChops.darker(green, blue))
        high = ImageChops.lighter(red, ImageChops.lighter(green, blue))
        neutral = ImageChops.subtract(high, low.point([min(255,2*v) for v in range(256)])).point(
            [255] + [0]*255)
        region = gray.crop(box)
        # 鉄扉の灰色が55を超えても、より明るい2本の棒の全形状を要求する。
        # 既存55を先に維持し、背景を切り捨てた部分一致にはしない。
        masks = []
        for threshold in (table, [255 if value >= 85 else 0 for value in range(256)]):
            observed = ImageChops.darker(region.point(threshold), neutral)
            intersection = ImageChops.darker(observed, reference).histogram()[255]
            union = ImageChops.lighter(observed, reference).histogram()[255]
            if intersection >= minimum * max(1, union):return True
            masks.append(observed)
        # 観測された長い棒だけを保持する。参照外の長い白い形もunionに残す。
        for observed in masks:
            observed = _vertical_icon(observed)
            intersection = ImageChops.darker(observed, reference).histogram()[255]
            union = ImageChops.lighter(observed, reference).histogram()[255]
            if intersection >= minimum * max(1, union):return True
    return False



def _pause_bars(image):
    """TEST148: 半透明の白い棒は、背後が何でも印の形を保つ（C版と同じ整数の比較）。

    上端の商品の行の黄色い看板や商品名の上では棒が無彩色にならない（5e085d32の取得159）。
    y12〜35の各行で、左右の棒（x436〜441・x452〜457）の6列のうち5列以上の最小RGBが70以上、
    棒の最小RGBの平均が棒の間（x445〜448）より20以上明るく、棒の彩度の平均が棒の間の
    彩度+40以下。この行が18行以上、続けて外れるのは2行まで。暗い・無い・色付き・ずれた・
    途切れた棒は満たさない。受領画像の実測: 商品の行の下で21〜23行、それ以外は9行以下。
    """
    pixels = image.load()
    def row(y):
        gap = [pixels[x, y][:3] for x in range(445, 449)]
        gap_low = sum(min(p) for p in gap)
        gap_chroma = sum(max(p) - min(p) for p in gap)
        for x0 in (436, 452):
            bar = [pixels[x, y][:3] for x in range(x0, x0 + 6)]
            bright = sum(min(p) >= 70 for p in bar)
            low = sum(min(p) for p in bar)
            chroma = sum(max(p) - min(p) for p in bar)
            if bright < 5 or 2 * low < 3 * gap_low + 240 or 2 * chroma > 3 * gap_chroma + 480:
                return False
        return True
    rows = run = gap = 0
    for y in range(12, 36):
        if row(y):
            rows += 1
            run = 0
        else:
            run += 1
            gap = max(gap, run)
    return rows >= 18 and gap <= 2


def _matches_pause_icon(image, gray):
    """pauseの印: 無彩色の棒の形（従来）か、半透明の白い棒の明るさ（TEST148）。"""
    return _matches_pause_icon_neutral(image, gray) or _pause_bars(image)


def _pause_covered(image):
    """TEST171: pauseの印の上に、ゲームが描かない平らな板（通知の帯など）がある（C版と同じ整数の比較）。

    帯は半透明で、棒は透けて見えるので印の判定は通る（73fa4ca7の取得47、da732dccの取得89）。
    タップの行（y20〜29）の、棒の左・間・右（x380〜435・442〜451・458〜515）の1240画素で数える。
    数えるのは、RGBの差が24以下・最小RGBが24以上（ゲームの暗がりではない）・同じ区間の左隣との
    最小RGBの差が1以下の画素（ぼかした板。薄い模様でもここまで滑らかではない）。半分（620）以上で
    「隠れている」。受領画像の実測: 帯の画像は817以上、それ以外の床の画像は90以下。
    """
    pixels = image.load()
    flat = 0
    for y in range(20, 30):
        for start, end in ((380, 436), (442, 452), (458, 516)):
            left = None
            for x in range(start, end):
                pixel = pixels[x, y][:3]
                low = min(pixel)
                flat += max(pixel) - low <= 24 and low >= 24 and (left is None or abs(low - left) <= 1)
                left = low
    return 2 * flat >= 1240

def _enough(observed, reference, minimum):
    """参照の白い部分だけを見ない。全cropの余分な白画素もunionへ含める。"""
    intersection = ImageChops.darker(observed, reference).histogram()[255]
    union = ImageChops.lighter(observed, reference).histogram()[255]
    return intersection >= minimum * max(1, union)


def _matches_over_wall(light, table, minimum, reference):
    """TEST173: 後ろに明るい無彩色の壁がある白い文字（lightは無彩色の画素の輝度、それ以外は0）。

    文字は半透明の白で、後ろより必ず明るい。後ろの石の壁も明るいと、文字の間の壁の画素まで数えて
    一致の割合が下がる（a7170a48の取得111・228）。文字の形の外で一番明るい無彩色の画素より明るい画素だけで、
    同じ形・同じ割合で比べ直す（C版のng2_labelと同じ）。
    """
    beside = ImageChops.darker(light, ImageChops.invert(reference)).getextrema()[1]
    return bool(table[beside]) and _enough(light.point([255 if value > beside else 0 for value in range(256)]),
                                           reference, minimum)


def _matches_footer(image, gray, name):
    """白い文字を照合し、背後の赤いハート等を輝度だけで数字に含めない。"""
    box, table, minimum, reference = _TEMPLATES[name]
    with image.crop(box) as crop:
        red, green, blue = crop.split()
        low = ImageChops.darker(red, ImageChops.darker(green, blue))
        high = ImageChops.lighter(red, ImageChops.lighter(green, blue))
        neutral = ImageChops.subtract(high, low.point([min(255, 2*v) for v in range(256)])).point(
            [255] + [0]*255)
        light = ImageChops.darker(gray.crop(box), neutral)
        return (_enough(light.point(table), reference, minimum)
                or _matches_over_wall(light, table, minimum, reference))


def _gold_peak(image):
    red, green, blue = image.split()
    mask = red.point(_RED)
    # R>52, .685R<G<.92R, .07G<B<.58G。整数LUTで厳密な不等式。
    for left, right in ((green, red.point(_G_LOWER)), (red.point(_G_UPPER), green),
                        (green.point(_B_UPPER), blue), (blue, green.point(_B_LOWER))):
        mask = ImageChops.darker(mask, ImageChops.subtract(left, right).point(_POSITIVE))
    for box in _EXCLUDED:
        mask.paste(0, box)
    # 画面上端は除外しない。BoxBlurの端延長で上端に残った金壁も保持。
    return mask.filter(ImageFilter.BoxBlur(13)).getextrema()[1]


def _fingerprint(gray):
    # 文字・プレイヤーの中央領域を除き、地形の広い変化だけを照合する。
    return [round(ImageStat.Stat(gray.crop(box)).mean[0]) if box else 0 for box in _TERRAIN]


def analyze(raw):
    """画像を安全側へ分類。寸法不一致・不正画像・未対応画面はunknown。"""
    answer = {"state": "unknown", "gold": "unknown", "fingerprint": [],
              "gold_peak": 0, "restart_label": False}
    if type(raw) is not bytes or not 0 < len(raw) <= 4 * 1024 * 1024:
        return answer
    try:
        with Image.open(io.BytesIO(raw)) as source:
            if source.size != SIZE:
                return answer
            return analyze_image(source)
    except (OSError, ValueError, TypeError):
        return answer


def covered_floor(source):
    """TEST171: 床の条件はそろっているのに、pauseの印の上の板だけで床と読まれない画像か（受領記録の分類用）。"""
    if not isinstance(source, Image.Image) or source.size != SIZE:
        return False
    image = source if source.mode == "RGB" else source.convert("RGB")
    try:
        with image.convert("L") as gray:
            return (not _matches(gray, "continue") and _matches_pause_icon(image, gray) and _pause_covered(image)
                    and all(_matches_footer(image, gray, name) for name in ("footer", "zone_one", "floor_one"))
                    and not _matches(gray, "death"))
    finally:
        if image is not source:
            image.close()


def analyze_image(source, *, scan_gold=True):
    """原寸画像を分類。scan_gold=Falseも全状態条件を保ち、開幕検索値だけ省く。"""
    answer = {"state": "unknown", "gold": "unknown", "fingerprint": [],
              "gold_peak": 0, "restart_label": False}
    if type(scan_gold) is not bool or not isinstance(source, Image.Image) or source.size != SIZE:
        return answer
    image = source if source.mode == "RGB" else source.convert("RGB")
    try:
        with image.convert("L") as gray:
            if _matches(gray, "continue"):
                answer.update(state="pause", restart_label=_matches(gray, "restart"))
            elif (_matches_pause_icon(image, gray) and not _pause_covered(image)
                  and all(_matches_footer(image, gray, name) for name in ("footer", "zone_one", "floor_one"))
                  and not _matches(gray, "death")):
                answer['state'] = 'floor'
                if scan_gold:
                    from .native_scan import scan
                    result = scan(image.tobytes())
                    peak, fingerprint = result if result is not None else (_gold_peak(image), _fingerprint(gray))
                    answer.update(gold="candidate" if peak >= 135 else "clear" if peak < 100 else "unknown",
                                  gold_peak=peak, fingerprint=fingerprint)
            return answer
    finally:
        if image is not source:
            image.close()


def changed(a, b):
    """ハッシュ差や小さなanimationで新ランとしない。複数行・列の地形差を要求。"""
    if not all(type(value) is list and len(value) == FINGERPRINT_LENGTH
               and all(type(item) is int and 0 <= item <= 255 for item in value) for value in (a, b)):
        return False
    cells = [index for index, (old, new) in enumerate(zip(a, b)) if abs(old - new) >= 12]
    return len(cells) >= 6 and len({index % 8 for index in cells}) >= 3 and len({index // 8 for index in cells}) >= 2
