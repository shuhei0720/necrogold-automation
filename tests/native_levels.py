"""Levels drawn as text for the small game (``tests/native_world.py``), and the ways one picture is misread."""
import random

from tests.native_world import DIRT, DOOR, FLOOR, GOLD, ITEM, PART, STONE, VECTORS, index

# The shop is in sight from the start.
SIGHT = {
    'left': [
        '   GGGGGG',
        '   g,,,,G',
        '   gIII,G',
        '   g,,,,D...#',
        '   g,,,,G..@#',
        '   GGGGGG...#',
        '        ####',
    ],
    'right': [
        '      GGGGGG',
        '      G,,,,g',
        '      G,IIIg',
        '#.....D,,,,g',
        '#.@...G,,,,g',
        '#.....GGGGGG',
        '#######',
    ],
    'up': [
        '   GGGGGGG',
        '   g,,,,,g',
        '   g,III,g',
        '   g,,,,,g',
        '   GGGDGGG',
        '   #.....#',
        '   #.....#',
        '   #.@...#',
        '   #######',
    ],
    'down': [
        '   #######',
        '   #.@...#',
        '   #.....#',
        '   #.....#',
        '   GGGDGGG',
        '   g,,,,,g',
        '   g,III,g',
        '   g,,,,,g',
        '   GGGGGGG',
    ],
    'dirt': [
        '   GGGGGG',
        '   g,,,,G',
        '   gIII,G ###d###',
        '   g,,,,D.dd...#',
        '   g,,,,G ###..@#',
        '   GGGGGG  #...#',
        '           ####',
    ],
    'corridor': [
        '   GGGGGG',
        '   g,,,,G#########',
        '   gIII,G........#',
        '   g,,,,D........@#',
        '   g,,,,G#########',
        '   GGGGGG',
    ],
    'deep': [
        '   #######',
        '   #.@...#',
        '   #.....#',
        '   #.....#',
        '   GGDGGGGG',
        '   g,,,,,,g',
        '   g,,,,,,g',
        '   g,,III,g',
        '   g,,,,,,g',
        '   GGGGGGGG',
    ],
    'side deep': [
        '   GGGGGGGG',
        '   g,,,,,,D..#',
        '   g,,,,,,G..#',
        '   g,,,,,,G.@#',
        '   g,,,,,,G###',
        '   g,,III,g',
        '   g,,,,,,g',
        '   GGGGGGGG',
    ],
    'far left': [
        '   GGGGGGGGGGG',
        '   g,,,,,,,,,D..#',
        '   g,III,,,,,G..#',
        '   g,,,,,,,,,G.@#',
        '   GGGGGGGGGGG###',
    ],
}
# The way to it is longer than one run's sixteen steps.
WINDING = [
    '   GGGGGG',
    '   g,,,,G#########',
    '   gIII,G.......#',
    '   g,,,,D######.#',
    '   g,,,,G#......#',
    '   GGGGGG#.######',
    '         #.....@#',
    '         ########',
]
# The door is behind the shop: the way round leads right.
BEHIND = [
    '#########',
    '#.......#',
    '#.GGDGG.#',
    '#.g,,,g.#',
    '#.gIIIg.#',
    '#.g,,,g.#',
    '#.GGGGG.#',
    '#.#####.#',
    '#....@..#',
    '#########',
]
# Nothing of the shop is in sight: only a passage in the room's upper or left wall.
PASSAGE = {
    'up': [
        '  GGGGGGG',
        '  g,,,,,g',
        '  g,III,g',
        '  g,,,,,g',
        '  GGGDGGG',
        '    #.#',
        '    #.#',
        ' ####.####',
        ' #.......#',
        ' #.......#',
        ' #...@...#',
        ' #########',
    ],
    'left': [
        '  GGGGGGG',
        '  g,,,,,G  ########',
        '  g,III,G  #......#',
        '  g,,,,,G###......#',
        '  g,,,,,D.....@...#',
        '  GGGGGGG###......#',
        '           ########',
    ],
    'corner': [
        '  GGGGGGG',
        '  g,,,,,g',
        '  g,III,g',
        '  g,,,,,g',
        '  GGDGGGG',
        '   #.#',
        '   #.#',
        '  ##.####',
        '  #.....#',
        '  #.....#',
        '  #...@.#',
        '  #######',
    ],
}
# A passage that leads nowhere, and a room without one.
EMPTY = [
    '    ###',
    '    #.#',
    '    #.#',
    ' ####.####',
    ' #.......#',
    ' #.......#',
    ' #...@...#',
    ' #########',
]
CLOSED = [
    ' #########',
    ' #.......#',
    ' #.......#',
    ' #...@...#',
    ' #.......#',
    ' #########',
]


def dark(scene, game):
    """The screen cannot be read: a flash, a dark area, a banner."""
    scene.state = 0


def no_gold(scene, game):
    """Whether gold is there cannot be read."""
    scene.gold_state = 0
    for i, tile in enumerate(scene.tiles):
        if tile == GOLD:
            scene.tiles[i] = 0


def less_gold(scene, game):
    """One gold wall reads as stone."""
    gold = [i for i, tile in enumerate(scene.tiles) if tile == GOLD]
    if gold:
        scene.tiles[gold[-1]] = STONE


def false_gold(scene, game):
    """Gold is said to be there and no cell shows it."""
    if scene.gold_state == 1:
        scene.gold_state, scene.gold_peak = 2, 140


def dirt_around(scene, game):
    """Every floor and door beside the player reads as a dirt wall."""
    for step in VECTORS.values():
        if scene.tiles[index(*step)] in (FLOOR, DOOR):
            scene.tiles[index(*step)] = DIRT


def dirt_ahead(scene, game):
    """The floor or door the next press leads to reads as a dirt wall."""
    planned = game.command or (game.taps[-1] if game.taps else None)
    ahead = index(*VECTORS[planned.direction]) if planned and planned.direction else None
    if ahead and scene.tiles[ahead] in (FLOOR, DOOR):
        scene.tiles[ahead] = DIRT


def unread_around(scene, game):
    """No cell beside the player can be read."""
    for step in VECTORS.values():
        scene.tiles[index(*step)] = 0


def far_wall(scene, game):
    """A cell far away changes."""
    scene.tiles[index(-9, 3)] = STONE


def less_goods(scene, game):
    """One of the three items is not seen."""
    items = [i for i, tile in enumerate(scene.tiles) if tile == ITEM]
    if items:
        scene.tiles[items[0]], scene.goods = FLOOR, PART


def closed_mouths(scene, game):
    """The passages of the room's walls read as dirt walls, the walls beside them as nothing."""
    for k in range(-2, 3):
        for x, y in ((k, -3), (-3, k)):
            scene.tiles[index(x, y)] = DIRT if scene.tiles[index(x, y)] == FLOOR else 0


MISREADINGS = (dark, no_gold, less_gold, false_gold, dirt_around, dirt_ahead, unread_around, far_wall, less_goods, closed_mouths)


def now_and_then(change, share, seed):
    """``see`` of a game: each picture of the floor is misread with the probability ``share``."""
    chance = random.Random(seed)

    def see(scene, game):
        if scene.state == 2 and chance.random() < share:
            change(scene, game)
    return see


def every(change, number):
    """``see`` of a game: every ``number``-th picture is misread."""
    count = [0]

    def see(scene, game):
        count[0] += 1
        if scene.state == 2 and count[0] % number == 0:
            change(scene, game)
    return see
