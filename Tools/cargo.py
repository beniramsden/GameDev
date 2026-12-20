"""The customs market and the cablemen's line thrower at the north quay."""
from math import cos, radians, sin
from props import Frame

INK, IRON, OAK, BEAM = '#202232', '#485160', '#aa5e3b', '#5f382a'
RUBY, SCARLET, AZURE, SEA = '#922635', '#df523d', '#166287', '#24a795'
IVORY, PAPER, BUTTER, GOLD = '#ffefc4', '#fff2d8', '#f8bc41', '#c4873c'
MARBLE, BRICK, TILE = '#dcc19f', '#b95033', '#285b67'
SIGNAL, READY = '#ffad37', '#5fffc6'
NAMES = ('Violin', 'Chalice', 'Locket', 'Letter', 'Doll')


def build(s):
    claims(Frame(s, -19, 32))
    range_house(Frame(s, 19, 32))


def number(f, n, width=.44):
    """Roman numerals in relief on the face of a numbered bay."""
    f.box(0, 0, 0, width*1.6, .05, width, INK)
    for sign in [-1, 1]:
        f.box(0, 0, sign*.47*width, 1.64*width, .072, .055*width, GOLD)
    if n >= 4:
        for sign in [-1, 1]:
            f.box((.17*sign + (n == 4)*.16)*width, -.04, 0,
                  width*.09, .04, width*.7, IVORY, pitch=sign*26)
        if n == 4:
            f.box(-.43*width, -.04, 0, width*.095, .04, width*.66, IVORY)
    else:
        for i in range(n):
            f.box((i-(n-1)/2)*.28*width, -.04, 0, width*.1, .04, width*.66, IVORY)


def column(f, height, color=MARBLE):
    f.box(0, 0, height/2, .32, .32, height, color, solid=True)
    for z, w, h, c in [(.15, .47, .3, MARBLE), (.34, .44, .09, IVORY),
                        (.42, .39, .07, GOLD), (height-.26, .38, .08, GOLD),
                        (height-.13, .45, .17, IVORY), (height, .53, .1, MARBLE)]:
        f.box(0, 0, z, w, w, h, c)


def valance(f, n, w, c):
    for i in range(n):
        x = (i-(n-1)/2)*w
        color = c if i % 2 == 0 else IVORY
        f.box(x, 0, 0, w, .06, .23, color)
        f.ball(x, 0, -.1, w*.99, .07, .26, color)
        if not i % 2:
            f.ball(x, -.01, -.25, .085, .085, .11, BUTTER)


def parcel(f, item):
    # Outlines and colours remain distinct even from the far side of a chest.
    if item == 1:
        f.ball(0, 0, .15, .32, .23, .31, '#d56b27')
        f.box(.03, 0, .41, .075, .1, .49, BEAM, pitch=8)
        f.ball(.026, 0, .35, .253, .193, .24, '#e78232')
    elif item == 2:
        f.cyl(0, 0, .17, .09, .09, .31, GOLD)
        f.cone(0, 0, .348, .36, .36, .316, BUTTER, pitch=180)
        f.cyl(0, 0, .03, .27, .27, .06, GOLD)
    elif item == 3:
        f.ball(0, 0, .18, .37, .18, .37, GOLD)
        f.ball(0, -.063, .18, .244, .11, .244, SEA, glow=.35)
        f.ball(0, 0, .389, .09, .08, .09, BUTTER)
    elif item == 4:
        f.box(0, 0, .17, .45, .06, .345, PAPER, roll=-9)
        f.cyl(0, -.044, .17, .12, .12, .056, RUBY, roll=81)
    elif item == 5:
        f.cone(0, 0, .20, .34, .34, .47, AZURE)
        f.ball(0, 0, .421, .232, .232, .245, '#ecad78')
        f.ball(0, .018, .493, .257, .24, .14, INK)


def register(f, stripe):
    f.box(0, 0, .55, .91, .78, 1.1, BEAM, solid=True)
    f.box(0, 0, .13, 1.04, .87, .18, GOLD)
    f.box(0, -.406, .67, .64, .043, .75, stripe)
    f.box(0, -.43, .67, .31, .034, .31, GOLD, pitch=45)
    f.box(0, -.45, .67, .23, .027, .23, IVORY, pitch=45)
    f.box(0, 0, 1.15, 1.31, .9, .13, OAK, roll=11)
    for sign in [-1, 1]:
        f.box(sign*.278, 0, 1.24, .565, .81, .08, RUBY, roll=11)
        f.box(sign*.27, 0, 1.32, .50, .75, .09, PAPER, roll=11, pitch=-sign*6)
        for j in range(6):
            y = .19-.078*j
            f.box(sign*.28, y, 1.381+y*.194, .352, .018, .006,
                  RUBY if not j else BEAM, roll=11, pitch=-sign*6)
    f.cyl(.418, -.228, 1.357, .123, .123, .047, SCARLET, roll=11)
    f.rod((.505, .28, 1.45), (.7, .33, 1.82), .036, OAK)
    f.ball(.699, .33, 1.812, .161, .045, .49, IVORY, pitch=29)


def claims(f):
    # The open loggia is a landmark. All five seizure stands are accessible
    # from either aisle, including from the avenue to the south.
    for y in (-4.45, 4.45):
        for x in (-6.13, 6.13):
            column(f.at(x, y), 3.53)
    # Full height arcade only over the chests. Shorter cloth awning to south.
    for j in (-1, 1):
        f.box(0, 4.45+j*.82, 3.894, 13.13, 1.85, .14, BRICK, roll=-j*24)
        f.box(0, 4.45+j*1.63, 3.506, 13.35, .17, .211, BEAM)
        for t in range(33):
            f.cyl((t-16)*.396, 4.45+j*.82, 3.97, .097, .097, 1.83,
                  '#d6754a', roll=90-j*24)
    f.cyl(0, 4.45, 4.301, .215, .215, 13.38, SCARLET, pitch=90)
    f.box(0, 4.45, 3.52, 12.85, .42, .26, OAK)
    valance(f.at(0, 2.83, 3.307), 25, .52, SEA)
    for x in (-6.13, 6.13):
        for j in (-1, 1):
            f.rod((x, 4.45, 2.28), (x, 4.45+j*1.62, 3.48), .14, BEAM)
            f.rod((x, -4.45, 2.51), (x, -4.45+j*1.32, 3.19), .12, OAK)
    for j in range(25):
        x = (j-12)*.52
        for sign in (-1, 1):
            f.box(x, -4.45+sign*.73, 3.46, .52, 1.59, .07,
                  RUBY if not j % 2 else IVORY, roll=-sign*20)
    for sign in (-1, 1):
        valance(f.at(0, -4.45+sign*1.45, 3.138), 25, .52, RUBY)
    f.box(0, -4.45, 3.657, 13.1, .16, .142, GOLD)
    for i, name in enumerate(NAMES):
        x = (i-2)*2.4
        # The seal on the item appears in exactly one place at a time.
        stand = f.at(x, -4.45)
        stand.box(0, 0, .463, 1.09, .889, .926, OAK, solid=True)
        for j in (-1, 1):
            stand.box(0, .461*j, .525, .81, .06, .528, RUBY)
            stand.box(0, .495*j, .525, .206, .026, .206, BUTTER, pitch=45)
        for z in (.1, .939):
            stand.box(0, 0, z, 1.202, .98, .112, BEAM)
            stand.box(0, 0, z+.069, 1.167, .954, .035, GOLD)
        stand.cyl(0, 0, 1.057, .732, .732, .063, IVORY)
        stand.cyl(0, 0, 1.093, .615, .615, .028, RUBY)
        parcel(stand.at(z=1.109, tag=f'R{136+i}:{i+1}'), i+1)
        f.s.hot(100+i, *stand.point(0, 0, 1.38), name + ' stand')
        # Trunk with a raised lid, binding straps and brass rivets.
        trunk = f.at(x, 4.45)
        trunk.box(0, 0, .497, 1.48, .91, .994, BEAM, solid=True)
        trunk.box(0, .428, 1.413, 1.452, .138, .871, OAK, solid=True)
        trunk.box(0, .349, 1.399, 1.174, .035, .665, SEA)
        for k in range(4):
            trunk.box(0, -.458, .201+k*.208, 1.44, .055, .191, OAK)
        for j in [-1, 1]:
            trunk.box(j*.546, 0, .516, .13, 1.004, .952, GOLD)
            trunk.box(j*.546, .398, 1.409, .119, .22, .958, GOLD)
            for z in [.146, .886, 1.11, 1.711]:
                trunk.ball(j*.546, -.51 if z < 1 else .283, z, .083, .061, .083, BUTTER)
        trunk.box(0, 0, 1, 1.49, .96, .098, GOLD)
        trunk.box(0, -.08, 1.061, 1.21, .675, .061, TILE)
        number(trunk.at(0, -.511, .524), i+1)
        for item in range(1, 6):
            parcel(trunk.at(0, -.083, 1.096, tag=f'R{141+i}:{item}'), item)
        f.s.hot(105+i, *trunk.point(0, -.283, 1.25), 'Chest ' + str(i+1))
    for sign in (-1, 1):
        book = f.at(sign*5.65, 0, yaw=-90*sign)
        register(book, SEA if sign > 0 else RUBY)
        f.s.hot(111+(sign > 0), *book.point(0, 0, 1.36),
                'West testimony' if sign < 0 else 'East testimony')
    # The two-arm scales stand on a porphyry table in the centre of the court.
    for radius, color, z in ((2.24, TILE, .065), (2.05, GOLD, .068), (1.89, MARBLE, .071)):
        f.cyl(0, 0, z, radius*2, radius*2, .013, color)
    for i in range(16):
        rot = radians(i*22.5)
        f.box(2.14*cos(rot), 2.14*sin(rot), .075, .15, .15, .011, IVORY, yaw=i*22.5+45)
    f.box(0, 0, .53, 1.868, .874, 1.06, RUBY, solid=True)
    for z in (.184, 1.047):
        f.box(0, 0, z, 2.056, 1.02, .139, GOLD)
        f.box(0, 0, z+.079, 2.019, .969, .037, IVORY)
    f.cyl(0, 0, 1.835, .129, .129, 1.412, GOLD)
    f.cyl(0, 0, 2.321, .081, .081, 1.616, BUTTER, pitch=90)
    f.cone(0, 0, 1.326, .413, .413, .417, BUTTER)
    for sign in [-1, 1]:
        f.cyl(.726*sign, 0, 1.619, .413, .413, .063, GOLD)
        f.ball(.726*sign, 0, 2.326, .128, .128, .128, GOLD)
        for i in range(3):
            rot = radians(i*120)
            f.rod((.726*sign, 0, 2.3), (.726*sign+.199*cos(rot), .199*sin(rot), 1.657), .018, BUTTER)
    f.ball(0, 0, 2.561, .282, .282, .34, SIGNAL, glow=1.3, tag='N0:256')
    f.ball(0, 0, 2.561, .282, .282, .34, READY, glow=1.3, tag='B0:256')
    f.s.hot(110, *f.point(0, 0, 1.656), 'Customs scales')


def range_house(f):
    # Suspended grab on a five-bay practice rail. Bright hoop and tally marks
    # make movement legible from the gunner and the drum operator.
    for x in (-5.92, 5.92):
        column(f.at(x, 5.06), 4.131, BEAM)
        sign = x / abs(x)
        f.rod((x, 5.06, 2.56), (x-sign*1.612, 5.06, 4.1), .198, OAK)
        f.cyl(x, 5.06, 4.668, .141, .141, 1.337, GOLD)
        f.cone(x, 5.06, 5.446, .275, .275, .307, BUTTER)
        for k in range(5):
            f.box(x-sign*(k+.5)*.261, 5.06, 4.92+.068*sin(k*1.871),
                  .284, .068, .473-.041*k, AZURE if k != 1 else IVORY)
    for z, w, c in [(4.168, .271, OAK), (3.942, .122, GOLD), (3.765, .136, IRON)]:
        f.box(0, 5.06, z, 12.604, .387, w, c)
    for i in range(5):
        x = (i-2)*2.25
        bay = f.at(x, 5.06)
        bay.rod((-.554, 0, 4.236), (.554, 0, 4.236), .088, GOLD)
        number(bay.at(0, -.219, 4.221), i+1, .613)
        bay.box(0, 0, .404, 1.549, .564, .808, BEAM, solid=True)
        for j in range(7):
            bay.box((j-3)*.205, -.306, .409, .186, .049, .696,
                    AZURE if j % 2 == 0 else IVORY)
        bay.box(0, 0, .827, 1.623, .649, .102, GOLD)
        bay.cyl(0, 0, .993, .157, .157, .312, IRON)
        bay.ball(0, 0, 1.21, .266, .266, .266, SIGNAL, glow=1.35, tag=f'R164:{i+1}')
        # Gate and lamp move together, while the gauge below only shows aim.
        moving = bay.at(tag=f'R162:{i+1}')
        moving.box(0, -.253, 3.548, .791, .221, .435, GOLD)
        moving.cyl(0, -.265, 2.819, .191, .191, 1.102, IRON)
        moving.cyl(0, -.35, 2.498, .984, .984, .183, SIGNAL, glow=1.3, roll=90)
        moving.cyl(0, -.48, 2.498, .629, .629, .177, RUBY, roll=90)
        moving.cyl(0, -.561, 2.498, .239, .239, .12, IVORY, glow=.7, roll=90)
        for j, fraction in enumerate((.238, .551, .853)):
            # Luminous shuttle sailing along a parabolic arc.
            y = -2.75+7.44*fraction
            z = 1.491+fraction+4.2*fraction*(1-fraction)
            f.ball(x*fraction, y, z, .335, .54, .335, IVORY, glow=2.2, tag=f'R174:{(i+1)*10+j}')
    # Four wheels, twin laminated limbs, bowstrings and a recoil rail.
    gun = f.at(0, -4)
    gun.box(0, 0, .603, 1.476, 2.508, 1.206, BEAM, solid=True)
    for i in range(9):
        gun.box((i-4)*.187, 0, 1.214, .176, 2.641, .134, OAK)
    for side in (-1, 1):
        for y in (-.852, .858):
            wheel = gun.at(side*.843, y, .593)
            for d, length, color in [(1.154, .222, IRON), (.993, .278, OAK),
                                     (.728, .311, BEAM), (.412, .335, GOLD), (.246, .396, INK)]:
                wheel.cyl(0, 0, 0, d, d, length, color, pitch=90)
            for k in range(4):
                wheel.box(side*.155, 0, 0, .055, .943, .077, GOLD, roll=45*k)
        gun.box(side*.243, .021, 1.401, .214, 3.064, .214, GOLD)
        gun.box(side*.243, .021, 1.516, .163, 2.965, .033, BEAM)
        gun.cyl(side*.562, .873, 1.454, .329, .329, .553, IRON)
        for j in range(4):
            gun.cyl(side*.562, .873, 1.277+j*.122, .359, .359, .062, BUTTER)
        points = [(.446, .91), (1.018, 1.021), (1.543, .983), (2.119, .741)]
        for i in range(3):
            for h, color in ((0, BEAM), (.125, GOLD)):
                gun.rod((side*points[i][0], points[i][1], 1.486+h),
                        (side*points[i+1][0], points[i+1][1], 1.486+h), .139, color)
        gun.rod((side*2.119, .741, 1.534), (0, -.956, 1.531), .036, IVORY)
        # Short cheek walls keep the player from walking through the bow.
        gun.box(side*1.434, .875, .671, 1.363, .477, 1.342, AZURE, solid=True)
        for z in (.149, 1.299):
            gun.box(side*1.434, .875, z, 1.415, .543, .116, GOLD)
    gun.cyl(0, .253, 1.536, .149, .149, 2.34, IVORY, roll=-90)
    gun.cone(0, 1.719, 1.536, .329, .329, .611, IRON, roll=-90)
    gun.box(0, -1.333, 1.215, .991, .164, .418, INK)
    for i in range(3):
        gun.cyl((i-1)*.305, -1.435, 1.221, .214, .214, .034, IRON, roll=90)
        gun.cyl((i-1)*.305, -1.46, 1.221, .183, .183, .04, READY,
                roll=90, glow=1.2, tag=f'B175:{1<<i}')
    f.s.hot(120, *gun.point(0, -.107, 1.468), 'Line thrower')
    # Windlass with a hand crank, signal drum, windsock and moving gauge.
    crank = f.at(5, -4)
    crank.box(0, 0, .603, 1.379, 1.131, 1.206, BEAM, solid=True)
    for side in (-1, 1):
        crank.box(side*.621, 0, .853, .197, 1.212, 1.651, AZURE)
        crank.cyl(side*.482, 0, 1.485, .934, .934, .136, GOLD, pitch=90)
        crank.cyl(side*.661, 0, 1.485, .411, .411, .166, IRON, pitch=90)
    for i in range(9):
        crank.cyl((i-4)*.093, 0, 1.485, .727, .727, .087, IVORY if i%2 else MARBLE, pitch=90)
    crank.box(.854, 0, 1.204, .111, .112, .642, GOLD)
    crank.cyl(1.031, 0, .891, .131, .131, .417, OAK, pitch=90)
    crank.cyl(-.617, .401, 2.631, .108, .108, 2.541, BEAM)
    for i in range(6):
        crank.cyl(-.469+i*.26, .401, 3.663-.052*i, .506-.054*i, .506-.054*i,
                  .272, SCARLET if not i%2 else IVORY, pitch=79)
    for i in range(3):
        x = (i-1)*.389
        crank.cyl(x, -.589, .715, .285, .285, .083, IRON, roll=90)
        crank.cyl(x, -.643, .715, .243, .243, .043, SIGNAL, glow=1.5,
                  roll=90, tag=f'R165:{i+1}')
    crank.ball(-.606, .397, 3.944, .322, .322, .322, READY, glow=1.26, tag='B166:3')
    f.s.hot(121, *crank.point(0, 0, 1.563), 'Windlass')
