"""Frostwake characters and machinery. Build once for both runtimes.

All distances are metres. Characters face local +X and cabinets face local -Y.
Use the same narrow selection of stone, timber and metals as the castle.
"""
from math import atan2, cos, degrees, hypot, radians, sin

BRASS, COPPER, GILT = '#dfad62', '#95633c', '#ffe79b'
INK, IRON, STEEL = '#151c29', '#283140', '#647389'
BASE, STONE, CARVED = '#38415a', '#5c6980', '#8492a7'
BEAM, OAK, PINE = '#553935', '#845342', '#bc885c'
FUR, SNOW, LIGHT = '#efe2c4', '#d8e7ef', '#ffbd64'
RED, TEAL, BLUE = '#973f35', '#266369', '#233952'
EMBER, FROST, LIT = '#ff7f4d', '#6eddff', '#89ffd2'

# Body colour, accessory colour, skin, hair, yaw.
PEOPLE = (
    ('Steward Mara', -5, -33, '#5d405d', '#d3b975', '#e4ab7a', '#dddace', -54),
    ('Smith Iva', -23, -23, RED, '#754632', '#9c6048', '#291f1f', -35),
    ('Cantor Sol', 23, -23, BLUE, '#287878', '#dc9670', '#70402e', -135),
    ('Porter Arno', -23, 23, '#516147', '#d98733', '#d69768', '#473738', -67),
    ('Surveyor Fen', 23, 23, TEAL, '#743953', '#c07854', '#42342c', -120),
    ('Courier Pip', 5, 2, '#975129', RED, '#edaf83', '#7a462d', -144),
    ('Engineer Vesa', -10, 36, BLUE, '#906047', '#8b5342', '#29262b', -49),
)

PIPES = (('Ember', -34.4, -21.9), ('Frost', -29.6, -21.9))
BELLS = (('Iron', 26.45, -21.4, '#637484'), ('Bronze', 29.95, -18.8, '#ba6a44'),
         ('Brass', 34.05, -18.8, '#dea54b'), ('Silver', 37.55, -21.4, '#c2d4e0'))
BALLAST = (('Top', -35.2, 17.8, 2), ('Middle', -32, 17.3, 3), ('Bottom', -28.8, 17.8, 5))
SCOPES = (('West', 28.5, 20), ('East', 35.5, 20))
RELAYS = (('Fir', -12, -10, '#429478'), ('Mill', 0, -15, '#c19463'),
          ('Fox', 12, -10, '#e16533'), ('Sun', 12, 10, '#edac42'),
          ('Star', 0, 15, '#728dd1'), ('Crow', -12, 10, '#70558d'))
WINCHES = (('West', -6, 40), ('East', 6, 40))


def build(s):
    characters(s)
    pipes(s)
    scales(s)
    bells(s)
    scopes(s)
    for i, (title, x, y, *_) in enumerate(PEOPLE, 1):
        s.hot(i, x, y, 1.45, title)
    for i, (title, x, y) in enumerate(PIPES, 10):
        s.hot(i, x, y-.11, 1.2, title + ' console')
    for i, (title, x, y, _) in enumerate(BELLS, 21):
        s.hot(i, x, y-.52, 1.37, title + ' bell')
    for i, (title, x, y, mass) in enumerate(BALLAST, 31):
        s.hot(i, x, y-.11, 1.2, f'{title} truck | {mass} t')
    for i, (title, x, y) in enumerate(SCOPES, 41):
        s.hot(i, x, y, 1.47, title + ' scope')
    s.hot(50, 0, 0, 1.15, 'Dispatch table')
    for i, (title, x, y, _) in enumerate(RELAYS, 51):
        s.hot(i, x, y, 1.38, title + ' relay')
    for i, (title, x, y) in enumerate(WINCHES, 61):
        s.hot(i, x, y-.52, 1.32, title + ' brake')


class Frame:
    """A rigid frame to share small assemblies at several orientations."""
    def __init__(self, s, x=0, y=0, z=0, yaw=0, tag=''):
        self.s = s
        self.x, self.y, self.z, self.yaw, self.tag = x, y, z, yaw, tag
        self.c, self.sn = cos(radians(yaw)), sin(radians(yaw))

    def point(self, x, y, z):
        return self.x + x*self.c - y*self.sn, self.y + y*self.c + x*self.sn, self.z + z

    def at(self, x=0, y=0, z=0, yaw=0, tag=None):
        return Frame(self.s, *self.point(x, y, z), yaw + self.yaw, self.tag if tag is None else tag)

    def _part(self, kind, x, y, z, w, d, h, color, yaw=0, **kw):
        kw.setdefault('tag', self.tag)
        kind(*self.point(x, y, z), w, d, h, color, self.yaw + yaw, **kw)

    def box(self, *args, **kw):
        self._part(self.s.box, *args, **kw)

    def cyl(self, *args, **kw):
        self._part(self.s.cyl, *args, **kw)

    def ball(self, *args, **kw):
        self._part(self.s.ball, *args, **kw)

    def cone(self, *args, **kw):
        self._part(self.s.cone, *args, **kw)

    def rod(self, start, end, diameter, color, **kw):
        x, y, z = start
        X, Y, Z = end
        dx, dy, dz = X-x, Y-y, Z-z
        self.cyl((x+X)/2, (y+Y)/2, (z+Z)/2, diameter, diameter, hypot(dx, dy, dz), color,
                 degrees(atan2(dy, dx)), pitch=degrees(atan2(hypot(dx, dy), dz)), **kw)

    def light(self, x, y, z, radius=4, power=1):
        self.s.light(*self.point(x, y, z), LIGHT, radius, power)


def lantern(f, r=.09):
    """Folding storm lamp with bail and four bars, centred at the flame."""
    f.cyl(0, 0, 0, 1.76*r, 1.76*r, r*1.95, LIGHT, glow=1.8)
    for z in (-1, 1):
        f.cyl(0, 0, z*r, r*2.15, r*2.15, r*.32, IRON)
        for x in (-1, 1):
            f.cyl(.64*x*r, .64*z*r, 0, .18*r, .18*r, 2*r, COPPER)
    f.cone(0, 0, 1.49*r, r*2.27, r*2.27, r*.96, BRASS)
    f.cyl(0, 0, 2*r, .32*r, .32*r, .7*r, INK)


def person(f, i, coat, accent, skin, hair):
    """Winter uniform, different work aprons and tools for each occupation."""
    player = bool(f.tag)
    boots, leather = '#34232a', '#5c3930'
    if not player:
        # A square collision core approximates coat and shoulders. The sleeves,
        # carried tools and shadow are strictly cosmetic.
        f.box(0, 0, .91, .39, .48, 1.07, coat, solid=True)
        f.cyl(0, 0, .019, .76, .77, .02, BASE)
        f.cyl(0, 0, .033, .606, .606, .016, COPPER)
    for sign, a, b in ((1, 'L', 'A'), (-1, 'R', 'B')):
        leg = f.at(0 if player else .045*sign, .123*sign, tag=f.tag+':'+a if player else '')
        leg.cyl(0, 0, .631, .222, .217, .54, INK)
        leg.cyl(0, 0, .247, .213, .193, .383, boots)
        leg.cyl(0, 0, .416, .236, .215, .071, leather)
        leg.cyl(0, 0, .177, .239, .211, .045, accent)
        leg.box(.058, 0, .113, .316, .204, .138, boots)
        leg.box(.053, 0, .061, .337, .207, .049, INK)
        leg.box(.203, 0, .131, .053, .196, .081, COPPER)
        arm = f.at(0, .293*sign, tag=f.tag+':'+b if player else '')
        arm.ball(0, 0, 1.37, .245, .197, .218, coat)
        arm.rod((0, 0, 1.38), (-.046, .042*sign, 1.065), .186, coat)
        arm.cyl(-.015, .012*sign, 1.297, .205, .197, .038, accent, pitch=8)
        arm.rod((-.043, .042*sign, 1.098), (.118, .043*sign, .905), .171, coat)
        arm.cyl(.103, .044*sign, .944, .177, .172, .074, FUR, pitch=-38)
        arm.ball(.162, .044*sign, .869, .177, .139, .196, boots, pitch=-25)
        arm.ball(.224, .013*sign, .907, .09, .093, .085, leather)

    # Greatcoat, belt, bandolier, guard's badge.
    f.cyl(0, 0, .821, .487, .566, .349, coat)
    f.cyl(0, 0, .677, .497, .573, .05, accent)
    f.cyl(0, 0, 1.212, .44, .533, .461, coat)
    f.box(.218, 0, 1.222, .023, .024, .415, accent)
    f.cyl(0, 0, 1.009, .471, .567, .1, leather)
    f.box(.249, 0, 1.009, .032, .126, .083, BRASS)
    f.box(.27, 0, 1.009, .017, .08, .045, boots)
    f.box(.206, -.018, 1.23, .052, .069, .522, leather, roll=39)
    f.box(.236, -.111, 1.341, .022, .075, .073, BRASS, roll=45)
    f.box(.145, .215, .943, .134, .132, .194, leather)
    f.box(.207, .215, .975, .028, .14, .08, OAK)
    f.ball(.224, .219, .949, .025, .029, .029, BRASS)
    for zz in (1.123, 1.191, 1.259, 1.327):
        f.ball(.235, .036, zz, .022, .029, .03, BRASS)

    # Deep hood, ear flaps, cheeks, breezeworn faces. The wardens are masked
    # and carry glacier goggles while inhabitants have uncovered faces.
    hood = player or i in (2, 4)
    f.ball(-.085, 0, 1.545, .405, .485, .493, coat if hood else hair)
    f.ball(.043, 0, 1.638, .32, .366, .394, hair)
    f.ball(.096, 0, 1.613, .261, .322, .336, skin)
    f.box(.213, 0, 1.581, .058, .051, .065, skin, pitch=-10)
    for side in (-1, 1):
        f.ball(.02, side*.164, 1.609, .091, .07, .118, skin if not hood else accent)
        f.cyl(.028, side*.19, 1.618, .105, .105, .036, COPPER, roll=90)
        f.ball(.218, side*.073, 1.594, .028, .078, .034, '#ba6151')
        if player or i == 7:
            f.cyl(.227, side*.078, 1.655, .143, .143, .063, BRASS, pitch=90)
            f.cyl(.266, side*.078, 1.655, .117, .117, .033, '#1a3244', pitch=90)
            f.box(.285, side*.078-.01, 1.669, .012, .061, .029, '#78c0d2', roll=38)
        else:
            f.ball(.221, side*.07, 1.639, .028, .044, .047, INK)
            f.ball(.235, side*.069-.009, 1.647, .009, .013, .012, FUR)
            f.box(.215, side*.073, 1.679, .025, .088, .017, hair, roll=8*side)
    f.cyl(.025, 0, 1.463, .49, .514, .121, FUR)
    f.cyl(.05, 0, 1.522, .458, .47, .102, accent, roll=5)
    f.box(.217, .151, 1.345, .063, .108, .285, accent, roll=-9)
    f.box(.224, .135, 1.225, .059, .119, .033, BRASS, roll=-9)
    if player:
        f.cyl(.055, 0, 1.565, .451, .429, .074, accent)
        f.ball(-.042, 0, 1.729, .472, .493, .326, coat)
        f.cyl(-.013, 0, 1.754, .525, .516, .072, FUR)
        f.box(.255, 0, 1.757, .04, .069, .069, BRASS, roll=45)
    else:
        if i in (3, 4):
            f.ball(.158, 0, 1.516, .216, .297, .22, hair)
            f.ball(.147, 0, 1.558, .191, .271, .046, hair)
        else:
            f.box(.211, 0, 1.537, .03, .081, .013, '#83493e')
        if i in (1, 3, 4):
            f.cyl(-.025, 0, 1.842, .366, .404, .174 if i == 3 else .126, coat)
            f.cyl(-.024, 0, 1.765, .473, .503, .117, FUR)
            f.box(.218, 0, 1.775, .033, .087, .087, BRASS, roll=45)
        else:
            f.ball(-.034, 0, 1.752, .442, .438, .246, accent)
            f.cyl(-.009, 0, 1.751, .449, .471, .08, coat)
            f.box(.205, 0, 1.734, .182, .353, .031, leather, pitch=8)
    if player or i in (4, 6):
        # Pack with a lashed woollen blanket and a storm lamp.
        f.box(-.262, 0, 1.186, .176, .369, .429, leather)
        f.box(-.349, 0, 1.195, .066, .313, .323, OAK)
        f.box(-.378, 0, 1.266, .05, .325, .149, accent)
        f.box(-.41, 0, 1.218, .02, .067, .067, BRASS, roll=45)
        f.cyl(-.312, 0, 1.444, .17, .17, .562, FUR, roll=90)
        for yy in (-.157, .157):
            f.cyl(-.312, yy, 1.444, .177, .177, .051, leather, roll=90)
            f.box(-.391, yy, 1.183, .027, .041, .428, leather)
        lantern(f.at(-.351, 0, .925), .074)
    if player or i in (1, 3, 5, 7):
        lantern(f.at(.164, .34, .664))
    if i == 2 and not player:
        f.box(.239, 0, .851, .043, .35, .561, accent)
        f.cyl(.165, .337, .75, .069, .069, .697, PINE)
        f.box(.165, .337, .469, .386, .147, .164, STEEL)
        f.box(.165, .337, .469, .142, .155, .181, IRON)
    elif i == 5 and not player:
        f.cyl(.174, -.335, .751, .106, .109, .569, COPPER)
        for zz in (.52, 1.018):
            f.cyl(.174, -.335, zz, .13, .131, .057, BRASS)


def characters(s):
    for i, (_, x, y, coat, accent, skin, hair, yaw) in enumerate(PEOPLE, 1):
        person(Frame(s, x, y, yaw=yaw), i, coat, accent, skin, hair)
    for i, coat, accent in ((0, RED, '#e56139'), (1, TEAL, '#58bdd4')):
        person(Frame(s, tag='p'+str(i)), 0, coat, accent, '#5d4137', '#36272c')


def status(f, bit, slot=0, r=.125):
    """A porcelain jewel in a brass bezel. Cabinet front faces south."""
    f.cyl(0, 0, 0, 2.66*r, 2.66*r, .73*r, COPPER, roll=90)
    f.cyl(0, -.31*r, 0, 2.35*r, 2.35*r, .36*r, BRASS, roll=90)
    f.ball(0, -.56*r, 0, 2*r, r, 2*r, LIGHT, glow=.66, tag=f'N{slot}:{bit}')
    f.ball(0, -.56*r, 0, 2*r, r, 2*r, LIT, glow=1.58, tag=f'B{slot}:{bit}')


def console(f, paint, color, n=0):
    """A pillar with knurled faceted knob and index holes."""
    f.box(0, 0, .47, .72, .61, .98, BEAM, solid=True)
    f.box(0, 0, .106, .87, .75, .205, BASE)
    f.box(0, 0, .237, .813, .696, .092, CARVED)
    f.box(0, -.316, .619, .579, .043, .66, paint)
    for side in (-1, 1):
        f.box(.31*side, -.315, .61, .062, .07, .66, COPPER)
    f.box(0, -.345, .615, .307, .028, .307, BRASS, pitch=45)
    f.box(0, -.365, .615, .251, .026, .251, INK, pitch=45)
    f.cyl(0, -.386, .615, .159, .159, .021, color, roll=90, glow=.48)
    f.box(0, 0, .982, .872, .72, .132, COPPER)
    f.box(0, 0, 1.09, .895, .736, .105, IRON, roll=14)
    f.cyl(0, 0, 1.141, .475, .475, .082, BRASS, roll=14)
    f.cyl(0, -.016, 1.189, .381, .381, .052, INK, roll=14)
    f.cyl(0, -.029, 1.224, .273, .273, .061, paint, roll=14)
    f.cyl(0, -.04, 1.253, .203, .203, .039, color, roll=14, glow=.71)
    for sign in (-1, 1):
        f.cyl(.30*sign, 0, 1.20, .104, .104, .175, COPPER, roll=14)
        f.ball(.30*sign, -.022, 1.29, .141, .141, .127, color, glow=.21)
    for k in range(n):
        f.cyl(.117*(k-(n-1)*.5), -.256, 1.087, .052, .052, .034, FUR, roll=14, glow=.31)


def cabinet(f, bit, half):
    """Oaken backboard and finial. The 1.2m drum keeps the back walkable."""
    f.box(0, 0, 1.785, 2*half+.32, .81, 3.57, BEAM, solid=True)
    f.box(0, -.415, 1.991, 2*half, .081, 3.01, INK)
    f.box(0, 0, .218, 2*half+.63, 1.108, .435, BASE)
    f.box(0, 0, .473, 2*half+.46, 1.122, .152, CARVED)
    f.box(0, 0, 3.59, 2*half+.61, 1.071, .171, COPPER)
    f.box(0, 0, 3.688, 2*half+.72, 1.145, .121, BLUE)
    f.box(0, 0, 3.804, 2*half+.78, 1.21, .135, SNOW)
    f.cyl(0, -.56, 3.663, 1.057, 1.057, .193, BLUE, roll=90)
    f.cyl(0, -.674, 3.663, .93, .93, .061, BRASS, roll=90)
    f.cyl(0, -.709, 3.663, .85, .85, .064, INK, roll=90)
    status(f.at(0, -.742, 3.663), bit, r=.253)
    for side in (-1, 1):
        f.box(0, side*.449, 1.91, .177, .064, 2.621, BEAM)
        f.box(.5*half*side, .435, 1.977, .171, .067, hypot(2.628, half*.81), OAK,
              pitch=side*degrees(atan2(half*.81, 2.628)))
        p = f.at(half*side, 0, 0)
        p.box(0, 0, 2.077, .22, .993, 3.001, OAK)
        p.box(0, -.525, 2.077, .118, .069, 3.02, COPPER)
        for z in (.632, 3.381):
            p.box(0, 0, z, .273, 1.107, .172, IRON)
            p.cyl(0, -.576, z, .113, .113, .051, BRASS, roll=90)
        p.cone(0, 0, 4.075, .31, .31, .74, BRASS)
        lantern(p.at(0, -.646, 2.773), .143)
        p.light(0, -1.105, 2.58, 5, .91)


def pipes(s):
    f = Frame(s, -32, -17.71)
    cabinet(f, 1, 2.392)
    for i, (_, x, y) in enumerate(PIPES):
        console(Frame(s, x, y), (RED, TEAL)[i], (EMBER, FROST)[i])

    # Gilt supply and return pipes meet the centres of the two end plates.
    for side, z, color in ((-1, 2.923, EMBER), (1, 1.063, FROST)):
        x = side*1.902
        f.cyl(x, -.56, z*.5+.136, .186, .186, z-.272, COPPER)
        f.cyl(side*1.645, -.56, z, .186, .186, .518, BRASS, pitch=90)
        f.ball(x, -.56, z, .233, .233, .233, BRASS)
        for zz in (.627, z-.214):
            f.cyl(x, -.56, zz, .237, .237, .101, BRASS)
        f.cyl(side*1.561, -.641, z, .071, .071, .327, color, pitch=90, glow=.56)
        f.cyl(x, -.65, z, .129, .129, .086, color, roll=90, glow=.91)
    for j in range(9):
        p = f.at((j%3-1)*.93, -.478, 1.993+(1-j//3)*.93)
        p.box(0, 0, 0, .911, .066, .911, IRON)
        p.cyl(0, -.037, 0, .805, .805, .037, BLUE, roll=90)
        for side in (-1, 1):
            for z in (-.369, .369):
                p.cyl(.369*side, -.061, z, .046, .046, .058, COPPER, roll=90)
        for k, bit in enumerate((1, 2, 4, 8)):
            arm = p.at(tag=f'B{10+j}:{bit}')
            theta = k*90
            sn, cs = round(sin(radians(theta))), round(cos(radians(theta)))
            arm.cyl(.229*sn, -.123, .229*cs, .164, .164, .475, BRASS, pitch=theta)
            arm.cyl(.322*sn, -.123, .322*cs, .19, .19, .057, COPPER, pitch=theta)
        p.cyl(0, -.137, 0, .333, .333, .189, COPPER, roll=90)
        p.cyl(0, -.238, 0, .253, .253, .039, BRASS, roll=90)
        p.cyl(0, -.265, 0, .123, .123, .029, INK, roll=90)
        p.ball(0, -.284, 0, .13, .065, .13, EMBER, glow=1.07, tag=f"B9:{1<<j}")
        for slot, side, col in ((19, -1, EMBER), (20, 1, FROST)):
            cursor = p.at(side*.409, -.198, 0, tag=f'R{slot}:{j}')
            cursor.box(0, 0, 0, .051, .051, .858, col, glow=1.62)
            for z in (-.404, .404):
                cursor.box(-.153*side, 0, z, .331, .051, .051, col, glow=1.62)


def scales(s):
    f = Frame(s, -32, 22.62)
    cabinet(f, 4, 3.757)
    for i, (_, x, y, mass) in enumerate(BALLAST):
        console(Frame(s, x, y), TEAL, GILT, mass)
        z = 2.911-i*.92
        f.box(0, -.577, z-.324, 6.909, .47, .126, STEEL)
        f.box(0, -.825, z-.319, 6.916, .053, .081, BRASS)
        f.cyl(0, -.504, z+.128, .079, .079, 6.991, COPPER, pitch=90)
        for side in (-1, 1):
            f.box(side*3.408, -.699, z-.151, .182, .356, .315, IRON)
            f.box(side*3.391, -.886, z-.127, .136, .023, .065, BRASS)
            if side == 1:
                f.box(side*3.391, -.884, z-.127, .063, .023, .136, BRASS)
        for pos in range(-3, 4):
            p = f.at(pos*.933, -.718, z)
            p.box(0, -.136, -.313, .03, .02, .114, FUR)
            if pos == 0:
                p.box(0, .198, .071, .086, .022, .531, TEAL)
            for k in range(abs(pos)):
                p.cyl((k-(abs(pos)-1)/2)*.093, .248, .372, .051, .051, .057, GILT, roll=90, glow=.36)
            truck = p.at(tag=f'R{31+i}:{pos}')
            truck.box(0, .011, .066, .705, .303, .406, COPPER)
            truck.box(0, -.16, .059, .642, .052, .317, TEAL)
            truck.box(0, .009, .272, .751, .32, .048, BRASS)
            truck.box(0, .004, -.143, .741, .36, .088, OAK)
            for side in (-1, 1):
                truck.cyl(.213*side, -.152, -.188, .174, .174, .121, INK, roll=90)
                truck.cyl(.213*side, -.213, -.188, .079, .079, .044, BRASS, roll=90)
            for k in range(mass):
                truck.cyl((k-(mass-1)/2)*.112, -.199, .069, .079, .079, .019, GILT, roll=90, glow=.5)


def bells(s):
    for i, (_, x, y, metal) in enumerate(BELLS):
        f = Frame(s, x, y)
        f.box(0, 0, .297, 2.273, 1.18, .594, BASE, solid=True)
        f.box(0, 0, .602, 2.304, 1.234, .156, STONE)
        f.box(0, 0, .694, 2.368, 1.26, .081, SNOW)
        f.box(0, -.622, .317, 1.329, .083, .343, INK)
        for n in range(i+1):
            f.box((n-i/2)*.208, -.681, .313, .082, .041, .186, GILT, glow=.33)
        height = 3.09 - i*.173
        for side in (-1, 1):
            p = f.at(side*.897, 0, 0)
            p.box(0, 0, height*.5+.384, .246, .341, height-.64, BEAM)
            p.box(0, 0, .877, .368, .422, .456, OAK)
            p.box(0, 0, 1.106, .386, .446, .091, BRASS)
            p.box(0, 0, height-.338, .273, .396, .213, COPPER)
            p.cyl(0, -.211, height-.338, .156, .156, .09, BRASS, roll=90)
            p.box(-.226*side, 0, height-.541, .151, .204, .712, OAK, pitch=-side*39)
            p.box(-.481*side, 0, height+.493, .162, 1.048, 1.464, BLUE, pitch=-side*65)
            p.box(-.526*side, 0, height+.589, .094, 1.122, 1.526, SNOW, pitch=-side*65)
        f.box(0, 0, height, 2.347, .531, .251, OAK)
        f.box(0, 0, height+.219, 2.562, .982, .158, BEAM)
        f.cone(0, 0, height+.985, .236, .236, .68, BRASS)
        status(f.at(0, -.306, height+.106), 2)
        # Flared cast body with a free striker, progressively smaller for
        # higher notes. The last note remains highlighted for the other player.
        r = .653-.071*i
        f.cyl(0, 0, height-.328, .178, .178, .461, COPPER)
        f.cyl(0, 0, 1.373, .099, .099, .649, INK)
        f.ball(0, 0, 1.052, .236, .236, .25, BRASS)
        f.ball(0, 0, height-.647, 1.411*r, 1.411*r, .719, metal)
        f.cyl(0, 0, (height+.851)*.5, 1.41*r, 1.41*r, height-2.13, metal)
        f.cone(0, 0, 1.897, 1.977*r, 1.977*r, 1.185, metal)
        f.cyl(0, 0, 1.304, 2*r, 2*r, .14, metal)
        for z, scale in ((1.269, 2.058), (1.429, 1.809), (height-.671, 1.447)):
            f.cyl(0, 0, z, scale*r, scale*r, .045, BRASS)
        f.cyl(0, 0, 1.349, 2.042*r, 2.042*r, .065, GILT, glow=.99, tag=f'R3:{21+i}')
        f.rod((0, -.523, .802), (0, -.679, 1.166), .057, OAK)
        f.cyl(0, -.657, 1.18, .14, .14, .418, COPPER, pitch=90)
        f.cyl(0, -.657, 1.18, .149, .149, .272, FUR, pitch=90)
        f.light(0, -1, 1.73, 3.6, .66)


def scopes(s):
    for i, (_, x, y) in enumerate(SCOPES):
        f = Frame(s, x, y)
        f.box(0, 0, .311, 1.462, 1.462, .622, BASE, solid=True)
        f.box(0, 0, .142, 1.588, 1.588, .146, CARVED)
        f.box(0, 0, .633, 1.517, 1.517, .112, STONE)
        f.cyl(0, 0, .729, 1.578, 1.578, .136, COPPER)
        f.cyl(0, 0, .805, 1.478, 1.478, .061, BLUE)
        f.cyl(0, 0, 1.037, .371, .371, .426, BRASS)
        f.cyl(0, 0, 1.271, .762, .762, .194, TEAL)
        f.cyl(0, 0, 1.382, .665, .665, .063, COPPER)
        for side in range(4):
            p = f.at(yaw=side*90)
            p.box(0, -.748, .433, .326, .044, .326, BLUE, pitch=45)
            status(p.at(0, -.782, .433), 8, r=.109)
            status(p.at(0, -.387, 1.277), 1<<i, slot=7, r=.063)
        for k in range(8):
            p = f.at(yaw=-45*k)
            p.box(0, .551, .85, .081, .308, .039, EMBER if k == 0 else BRASS)
            p.box(0, .175, 1.157, .073, .714, .063, COPPER, roll=39)
            t = p.at(tag=f'R{41+i}:{k}')
            # A glint on the compass rose marks the current bearing.
            t.cyl(0, .68, .878, .149, .149, .057, LIT, glow=1.11)
            t.box(0, 0, 1.542, .365, .18, .295, BRASS)
            for side in (-1, 1):
                t.cyl(side*.221, 0, 1.664, .272, .272, .104, COPPER, pitch=90)
                t.cyl(side*.281, 0, 1.664, .141, .141, .028, BRASS, pitch=90)
            # The spyglass axis rises 24 degrees above its bearing.
            for along, length, diameter, colour in (
                (-.738, .051, .255, INK), (-.652, .18, .188, BRASS),
                (-.444, .318, .244, IRON), (-.312, .079, .324, COPPER),
                (.165, 1.002, .389, BRASS), (.131, .622, .403, TEAL),
                (.611, .196, .459, COPPER), (.759, .173, .506, BRASS),
                (.851, .033, .434, BLUE), (.873, .027, .358, FROST),
            ):
                t.cyl(0, along*cos(radians(24)), 1.661+along*sin(radians(24)),
                      diameter, diameter, length, colour, roll=-66, glow=.52 if colour == FROST else 0)
        f.light(0, -.516, 1.73, 3.51, .42)
