"""Vespera characters and machinery. Build once for both runtimes.

All distances are metres. Characters face local +X and cabinets face local -Y.
Use the same narrow selection of stone, timber and metals as the town.
"""
from math import atan2, cos, degrees, hypot, radians, sin

BRASS, COPPER, GILT = '#dfad62', '#95633c', '#ffe79b'
INK, IRON, STEEL = '#151c29', '#283140', '#647389'
BASE, STONE, CARVED = '#564842', '#a68c74', '#c1a887'
BEAM, OAK, PINE = '#553935', '#845342', '#bc885c'
LINEN, TILE, LIGHT = '#efe2c4', '#ba5535', '#ffbd64'
RED, TEAL, BLUE = '#973f35', '#266369', '#233952'
EMBER, FROST, LIT = '#ff7f4d', '#6eddff', '#89ffd2'

# Body colour, accessory colour, skin, hair, yaw.
PEOPLE = (
    ('Steward Mara', -5, -33, '#832a4e', '#e6b451', '#da9870', '#5c3b34', -54),
    ('Smith Iva', -23, -23, RED, '#754632', '#9c6048', '#291f1f', -35),
    ('Cantor Sol', 23, -23, BLUE, '#4270a8', '#dc9670', '#70402e', -135),
    ('Porter Arno', -23, 23, '#416453', '#d98733', '#d69768', '#473738', -67),
    ('Surveyor Fen', 23, 23, TEAL, '#d19042', '#c07854', '#42342c', -120),
    ('Courier Pip', 5, 2, '#d7742d', RED, '#edaf83', '#7a462d', -144),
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
    dispatch(s)
    brakes(s)
    railway(s)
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


def oval(f, start, end, diameter, color, extra=.04, depth=1):
    """Rounded tapered fabric and anatomical forms with a long axis."""
    x,y,z=start
    xx,yy,zz=end
    dx,dy,dz=xx-x,yy-y,zz-z
    f.ball(x+dx*.5,y+dy*.5,z+dz*.5,diameter,diameter*depth,hypot(dx,dy,dz)+extra,
           color,degrees(atan2(dy,dx)),pitch=degrees(atan2(hypot(dx,dy),dz)))


def face(f, i, skin, hair, coat, accent, simple):
    """Ochre portrait palette, sculpted jaw, brow planes and tilted berets."""
    brown='#402d29'
    beard=i in (3,4,10,12,15)
    blush='#bc7054' if skin not in ('#9c6048','#8b5342') else '#854336'
    shadow=hair if hair!='#e2cfbe' else '#6a5041'
    f.ball(-.016,0,1.648,.265,.238,.284,hair)
    f.ball(.032,0,1.64,.225,.216,.271,skin)
    f.ball(.062,0,1.573,.165,.179,.171,skin)
    f.ball(.088,0,1.527,.093,.109,.064,skin)
    f.ball(.145,0,1.612,.031,.031,.074,skin,pitch=-16)
    f.ball(.156,0,1.587,.041,.033,.029,skin,pitch=-9)
    f.ball(.142,0,1.547,.013,.057,.012,'#853d37',roll=(i%3-1)*5)
    if not simple:
        f.ball(.14,0,1.54,.013,.048,.011,blush)
    for sign in (-1,1):
        f.ball(.005,sign*.105,1.614,.048,.035,.074,skin,roll=-sign*6)
        f.ball(.024,sign*.117,1.581,.025,.022,.03,BRASS)
        f.ball(.086,sign*.052,1.588,.076,.078,.08,skin)
        # Eyes look slightly inward so an interlocutor reads the gaze.
        y=sign*.046
        f.ball(.136,y,1.633,.024,.044,.024,'#fff0db',yaw=sign*12)
        f.ball(.146,y-.003*sign,1.633,.013,.02,.023,brown)
        brow=(10,-12,8,4,-6,9,-12,7)[i%8]
        f.ball(.137,sign*.049,1.661,.015,.064,.014,shadow,yaw=sign*16,roll=sign*brow)
        if not simple:
            f.ball(.152,y-.003*sign,1.634,.009,.012,.017,INK)
            f.ball(.158,y-.006*sign,1.638,.006,.006,.007,'#fff7e6',glow=.226)
            f.ball(.143,y,1.645,.012,.047,.006,shadow,yaw=sign*14,roll=sign*5)
            f.ball(.145,sign*.017,1.583,.022,.023,.017,skin)
            # Lateral corner of the mouth.
            f.ball(.138,sign*.024,1.549,.009,.014,.006,'#713931',roll=sign*8)
        # A centre part swept around the ear into either curls or a braided bun.
        f.ball(.047,sign*.070,1.717,.197,.108,.091,hair,pitch=-21,roll=sign*13)
        f.ball(-.007,sign*.044,1.741,.244,.134,.113,hair,pitch=4,roll=-sign*11)
        f.ball(.019,sign*.094,1.674,.121,.054,.121,hair,pitch=24)
        f.ball(-.057,sign*.079,1.618,.153,.097,.175,hair,pitch=13)
        if beard:
            f.ball(.096,sign*.057,1.529,.092,.057,.147,hair,pitch=-34)
            f.ball(.143,sign*.024,1.557,.036,.063,.027,hair,roll=-sign*17)
        if i in (1,5,8,11,14,17):
            f.ball(-.102,sign*.081,1.669,.102,.077,.177,hair,pitch=23)
            f.ball(-.157,sign*.043,1.685,.136,.109,.147,hair)
            for n in range(5):
                f.ball(-.091+.039*n,sign*(.103-.0013*(n-2)**2),1.726-.008*n,
                       .045,.036,.041,LINEN if n%2 else BRASS)
    if beard:
        f.ball(.1,0,1.499,.119,.157,.112,hair)
    if i in (1,5,8,11,14,17):
        for k in range(9):
            theta=radians((k-4)*15)
            f.ball(.122*cos(theta),.133*sin(theta),1.744-.041*abs(sin(theta)),
                   .031,.031,.028,accent if k%2 else LINEN)
        f.ball(-.097,0,1.739,.227,.24,.106,accent,pitch=-19)
        f.ball(-.137,0,1.738,.165,.201,.124,coat)
        f.ball(.052,-.094,1.721,.063,.059,.055,accent)
        return
    # Slashed velvet cap canted to the left, two ostrich plumes.
    f.cyl(-.006,0,1.728,.276,.267,.069,coat,roll=6)
    f.cyl(-.006,0,1.747,.289,.273,.027,accent,roll=6)
    f.ball(-.038,.018,1.765,.397,.388,.135,coat,roll=11,pitch=-7)
    f.ball(.097,-.101,1.747,.05,.044,.057,BRASS)
    if i not in (4,6,15):
        oval(f,(.07,-.106,1.763),(-.103,-.154,1.927),.034,LINEN,.039,1.72)
        oval(f,(.07,-.106,1.763),(-.064,-.142,1.879),.028,accent,.038,1.35)


def hands(f, start, end, cloth, accent, skin, sign, simple):
    """The elbow, wrist and palm follow two individually posed arm segments."""
    x,y,z=end
    oval(f,start,end,.133,cloth,.067)
    f.ball(*start,.148,.145,.137,cloth)
    ax,ay,az=start
    for t,col,size in ((.22,accent,.133),(.75,LINEN,.128)):
        u=t+.122
        f.rod((ax+(x-ax)*t,ay+(y-ay)*t,az+(z-az)*t),
              (ax+(x-ax)*u,ay+(y-ay)*u,az+(z-az)*u),size,col)
    f.ball(x,y,z,.112,.071,.109,skin,pitch=-21)
    f.ball(x+.034,y-sign*.03,z+.019,.059,.038,.045,skin,pitch=-28)
    if not simple:
        for k in range(4):
            f.ball(x+.045,y+sign*.005,z-.041+k*.021,.079-.009*abs(k-2),.042,.027,
                   skin,pitch=-13)


def person(f, i, coat, accent, skin, hair):
    """Doublets, velvet giorneas, gathered sleeves and embroidered gowns."""
    player=bool(f.tag)
    simple=i>=8
    boots, leather='#36232a','#683e2e'
    gown=i in (1,3,5,8,11,14,17)
    if not player:
        # The collision box sits inside the fitted bodice, clear of the face.
        f.box(0,0,1.151,.159,.249,.434,coat,solid=True)
    if gown:
        f.cyl(0,0,.414,.451,.511,.591,coat)
        f.ball(0,0,.674,.451,.51,.843,coat)
        for n in range(16):
            angle=22.5*n
            g=f.at(yaw=angle)
            oval(g,(.279,0,.093),(.127,0,1.105),.108,coat if n else accent,.064,1.218)
        f.cyl(0,0,.126,.617,.625,.051,accent)
        f.cyl(0,0,.178,.606,.614,.022,BRASS)
        f.ball(.172,0,.083,.259,.128,.112,boots)
    for sign,a,b in ((1,'L','A'),(-1,'R','B')):
        if not gown:
            leg=f.at(0 if player else .052*sign,.113*sign,0,
                     yaw=sign*7,tag=f.tag+':'+a if player else '')
            leg.ball(0,0,.742,.225,.208,.374,coat)
            leg.cyl(.005,0,.61,.183,.188,.054,accent)
            leg.ball(.017,0,.501,.149,.154,.323,INK,pitch=-4)
            leg.ball(-.011,0,.308,.161,.154,.269,boots,pitch=6)
            leg.cyl(.011,0,.217,.127,.139,.238,boots)
            leg.cyl(.009,0,.421,.184,.17,.072,leather)
            leg.cyl(.007,0,.159,.148,.15,.059,leather)
            leg.ball(.06,0,.104,.298,.166,.137,boots,pitch=8)
            leg.ball(.07,0,.067,.302,.17,.062,INK)
            leg.ball(.129,0,.137,.057,.121,.044,COPPER)
        arm=f.at(tag=f.tag+':'+b if player else '')
        shoulder=(0,.197*sign,1.374)
        elbow=(-.039,.274*sign,1.081)
        wrist=(.121,.277*sign,.858)
        if i in (1,5,8,11,13,15,17) and sign<0:
            elbow=(.035,-.278,1.104)
            wrist=(.287,-.173,1.236 if i!=1 else 1.153)
        elif i in (2,6,9,10,12,16) and sign>0:
            elbow=(.029,.267,1.101)
            wrist=(.267,.243,1.321)
        elif i in (3,4,7,10,12,14):
            elbow=(-.028,sign*.249,1.115)
            wrist=(.167,sign*.189,.997)
        arm.ball(*shoulder,.197,.178,.226,coat,roll=sign*17)
        oval(arm,shoulder,elbow,.154,coat,.112,1.108)
        for offset in (-.077,.077):
            oval(arm,(.017+offset,.219*sign,1.439),
                 (offset,.254*sign,1.218),.033,accent,.017,1.13)
        arm.cyl(0,.236*sign,1.225,.181,.171,.053,accent,roll=sign*11)
        hands(arm,elbow,wrist,coat,accent,skin,sign,simple)
        if sign>0 and (player or i==7):
            lamp=arm.at(*wrist)
            lantern(lamp.at(0,0,-.217),.088)
            lamp.cyl(0,0,-.04,.022,.022,.096,BRASS)
        if sign<0 and i in (1,3,8,13,15):
            book=arm.at(*wrist,yaw=11)
            book.box(.053,.096,-.039,.074,.227,.311,LINEN,pitch=17)
            for side in (-1,1):
                book.box(.053+.04*side,.096,-.039-.012*side,.016,.236,.333,leather,pitch=17)
            book.box(.043,.219,-.04,.108,.028,.32,leather,pitch=17)
            book.box(.119,.082,-.042,.014,.079,.079,BRASS,pitch=17,roll=45)
        if sign<0 and i==2:
            arm.cyl(.145,-.277,.748,.039,.039,.491,PINE)
            arm.box(.145,-.277,.499,.247,.091,.104,IRON)
            arm.box(.145,-.277,.499,.084,.106,.118,STEEL)
        if sign<0 and i==5:
            arm.cyl(.316,-.179,1.143,.081,.081,.363,COPPER,pitch=19)
            arm.cyl(.371,-.179,1.314,.093,.093,.059,BRASS,pitch=19)
        if sign>0 and i in (8,9,10,11,12,16):
            arm.ball(wrist[0]+.086,wrist[1],wrist[2]+.059,.147,.136,.13,
                     RED if i%2 else '#e88828')
    # Tailored silhouettes: encased hips, wasp waist, raised shoulders.
    f.ball(-.017,0,.915,.39,.437,.406,coat)
    f.ball(0,0,1.175,.324,.369,.554,coat)
    f.ball(0,0,1.328,.345,.478,.307,coat)
    f.cyl(0,0,1.068,.363,.393,.08,leather)
    f.cyl(0,0,1.103,.366,.395,.017,accent)
    f.box(.182,0,1.068,.039,.096,.062,BRASS)
    f.box(.204,0,1.068,.024,.051,.036,leather)
    f.cyl(0,0,1.471,.122,.139,.163,skin)
    f.ball(-.015,0,1.44,.286,.381,.122,LINEN)
    f.ball(.117,0,1.391,.136,.177,.154,LINEN,pitch=-45)
    f.ball(.176,0,1.293,.037,.193,.344,accent)
    for sign in (-1,1):
        oval(f,(.125,.147*sign,1.414),(.174,0,1.245),.024,BRASS,.015)
        oval(f,(.152,.119*sign,1.367),(.153,.07*sign,1.099),.027,accent,.031)
    for zz in (1.144,1.194,1.244):
        f.ball(.19,0,zz,.021,.027,.026,BRASS)
    f.ball(.196,0,1.286,.038,.062,.067,BRASS)
    f.ball(.212,0,1.287,.027,.042,.044,TEAL)
    if i==2:
        f.ball(.155,0,.929,.136,.337,.683,leather)
        f.ball(.166,0,1.234,.091,.236,.322,leather)
    if player or i in (4,6):
        f.box(-.213,0,1.152,.131,.288,.371,leather)
        f.ball(-.276,0,1.207,.11,.29,.25,OAK)
        f.box(-.316,0,1.152,.037,.063,.068,BRASS)
        f.cyl(-.244,0,1.373,.117,.117,.437,LINEN,roll=90)
        for side in (-1,1):
            f.cyl(-.244,.121*side,1.373,.126,.126,.044,leather,roll=90)
            oval(f,(-.214,.121*side,1.353),(.077,.156*side,1.428),.066,leather,.023)
    face(f.at(yaw=(i%3-1)*5),i,skin,hair,coat,accent,simple)


def characters(s):
    for i, (_, x, y, coat, accent, skin, hair, yaw) in enumerate(PEOPLE, 1):
        person(Frame(s,x,y,yaw=yaw),i,coat,accent,skin,hair)
    for i, coat, accent, skin, hair in ((0,'#bb432d','#ecb53c','#9c6048','#31211d'),
                                       (1,'#185f68','#69bfc3','#e5a476','#613729')):
        person(Frame(s,tag='p'+str(i)),0,coat,accent,skin,hair)
    # Sellers, customers, neighbours, wine merchants and the artist's patrons.
    for n,(x,y,yaw,coat,accent) in enumerate((
        (-14,-33,84,'#526139','#e49b36'),(-14,-31,-97,'#ae363c','#aa8150'),
        (14,-33,91,'#724f34','#d39757'),(14,-31,-84,'#c94632','#83b0ac'),
        (18,-7,6,'#38538a','#ca7939'),(20,-7,176,'#a04165','#c98936'),
        (-36,35,88,'#55714e','#df9e52'),(-36,37,-86,'#5d324d','#ac634f'),
        (40,32,8,'#bc713d','#995234'),(42,32,173,'#0c7168','#d4af50'))):
        skin=('#de9b6a','#9c6048','#bf7950','#ebaa73')[n%4]
        hair=('#39241d','#60341f','#92512c','#e2cfbe','#311d18')[n%5]
        person(Frame(s,x,y,yaw=yaw),8+n,coat,accent,skin,hair)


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
        f.cyl(.117*(k-(n-1)*.5), -.256, 1.087, .052, .052, .034, LINEN, roll=14, glow=.31)


def cabinet(f, bit, half):
    """Oaken backboard and finial. The 1.2m drum keeps the back walkable."""
    f.box(0, 0, 1.785, 2*half+.32, .81, 3.57, BEAM, solid=True)
    f.box(0, -.415, 1.991, 2*half, .081, 3.01, INK)
    f.box(0, 0, .218, 2*half+.63, 1.108, .435, BASE)
    f.box(0, 0, .473, 2*half+.46, 1.122, .152, CARVED)
    f.box(0, 0, 3.59, 2*half+.61, 1.071, .171, COPPER)
    f.box(0, 0, 3.688, 2*half+.72, 1.145, .121, BLUE)
    f.box(0, 0, 3.804, 2*half+.78, 1.21, .135, TILE)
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
            p.box(0, -.136, -.313, .03, .02, .114, LINEN)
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
        f.box(0, 0, .694, 2.368, 1.26, .081, CARVED)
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
            p.box(-.526*side, 0, height+.589, .094, 1.122, 1.526, TILE, pitch=-side*65)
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
        f.cyl(0, -.657, 1.18, .149, .149, .272, LINEN, pitch=90)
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


def effigy(f, i, color):
    """Six carved finials identify the posts even without the HUD."""
    if i == 0:
        f.cyl(0, 0, .129, .127, .127, .254, PINE)
        for k in range(3):
            diameter = .761-.139*k
            f.cone(0, 0, .366+.19*k, diameter, diameter, .467, color)
            f.cone(0, 0, .479+.19*k, diameter*.673, diameter*.673, .322, '#6ca267')
    elif i == 1:
        f.cyl(0, 0, .289, .361, .361, .582, color)
        f.cone(0, 0, .731, .567, .567, .361, RED)
        f.box(0, -.18, .17, .12, .033, .243, BEAM)
        for angle in (37, 127, 217, 307):
            sn, cs = sin(radians(angle)), cos(radians(angle))
            f.box(.21*sn, -.272, .529+.21*cs, .043, .057, .431, BRASS, pitch=angle)
            f.box(.337*sn, -.303, .529+.337*cs, .115, .044, .219, LINEN, pitch=angle)
        f.cyl(0, -.327, .529, .125, .125, .111, COPPER, roll=90)
    elif i == 2:
        f.ball(0, 0, .226, .437, .347, .446, color)
        f.ball(0, -.039, .499, .664, .434, .519, color)
        for side in (-1, 1):
            f.cone(side*.218, .0, .733, .214, .196, .426, color, pitch=side*17)
            f.cone(side*.228, -.053, .755, .116, .122, .305, INK, pitch=side*17)
            f.ball(side*.137, -.199, .406, .36, .185, .164, LINEN, roll=0, pitch=side*-18)
            f.ball(side*.123, -.251, .538, .079, .059, .097, INK)
        f.ball(0, -.261, .388, .218, .281, .136, LINEN)
        f.ball(0, -.383, .421, .126, .084, .083, INK)
        f.ball(-.211, .157, .254, .242, .379, .616, color, pitch=-42)
        f.ball(-.428, .157, .477, .228, .25, .264, LINEN, pitch=-42)
    elif i == 3:
        f.cyl(0, 0, .166, .088, .088, .337, BRASS)
        f.ball(0, 0, .501, .527, .287, .527, color, glow=.67)
        for angle in range(0, 360, 30):
            sn, cs = sin(radians(angle)), cos(radians(angle))
            f.cone(.342*sn, 0, .501+.342*cs, .125, .081, .342, BRASS, pitch=angle, glow=.39)
    elif i == 4:
        for k in range(8):
            sn, cs = sin(k*.7853981634), cos(k*.7853981634)
            size = .401 if k%2 else .556
            f.cone(size*.41*sn, 0, .502+size*.41*cs, .244, .157, size,
                   color if k%2 else LINEN, pitch=k*45, glow=.35)
        f.ball(0, 0, .502, .241, .251, .241, GILT, glow=.66)
    elif i == 5:
        f.box(0, 0, .102, .618, .176, .144, BEAM)
        for x in (-.068, .068):
            f.cyl(x, 0, .178, .042, .042, .225, BRASS)
        f.ball(0, 0, .42, .379, .317, .567, INK, pitch=26)
        f.ball(.121, -.017, .721, .321, .331, .334, INK)
        for y in (-.141, .141):
            f.ball(-.064, y, .422, .591, .126, .243, color, pitch=-19)
            f.ball(.172, y-.015, .753, .062, .054, .062, GILT, glow=.64)
        f.box(-.239, 0, .265, .497, .237, .071, INK, pitch=-24)
        f.cone(.347, -.018, .709, .138, .137, .256, BRASS, pitch=96)


def dispatch(s):
    f = Frame(s)
    f.box(0, 0, .427, 1.432, 1.432, .854, BEAM, solid=True)
    f.cyl(0, 0, .159, 2.091, 2.091, .312, BASE)
    f.cyl(0, 0, .303, 1.945, 1.945, .132, CARVED)
    f.cyl(0, 0, .612, 1.971, 1.971, .556, BLUE)
    f.cyl(0, 0, .932, 2.151, 2.151, .177, COPPER)
    f.cyl(0, 0, 1.043, 2.263, 2.263, .071, BRASS)
    f.cyl(0, 0, 1.092, 2.187, 2.187, .036, TEAL)
    f.cyl(0, 0, 1.124, .755, .755, .062, BRASS)
    f.cyl(0, 0, 1.154, .673, .673, .043, INK)
    f.ball(0, 0, 1.178, .542, .542, .368, LIGHT, glow=.58, tag='N0:16')
    f.ball(0, 0, 1.178, .542, .542, .368, LIT, glow=1.128, tag='B0:16')
    f.light(0, 0, 1.38, 3.9, .5)

    for i, (_, x, y, paint) in enumerate(RELAYS):
        # Miniature network in the same alignment as the surrounding posts.
        angle = degrees(atan2(y, x))+90
        p = f.at(yaw=angle)
        p.box(0, -.55, 1.116, .064, .533, .032, BRASS)
        p.cyl(0, -.768, 1.131, .333, .333, .043, BLUE)
        p.cyl(0, -.768, 1.172, .252, .252, .066, paint)
        p.ball(0, -.768, 1.206, .189, .189, .085, GILT, glow=.38, tag=f'N2:{1<<i}')
        p.ball(0, -.768, 1.206, .189, .189, .085, LIT, glow=1.68, tag=f'B2:{1<<i}')
        p.box(0, -.987, .634, .29, .051, .289, BRASS, pitch=45)
        p.box(0, -1.028, .634, .222, .046, .222, paint, pitch=45)

        post = Frame(s, x, y)
        post.box(0, 0, .486, .599, .599, .972, BLUE, solid=True)
        post.cyl(0, 0, .13, 1.094, 1.094, .233, BASE)
        post.cyl(0, 0, .282, .99, .99, .136, CARVED)
        post.cyl(0, 0, .409, .724, .724, .178, COPPER)
        post.cyl(0, 0, .894, .782, .782, .091, BRASS)
        post.cyl(0, 0, 1.042, .921, .921, .238, paint)
        post.cyl(0, 0, 1.194, 1.07, 1.07, .086, COPPER)
        post.cyl(0, 0, 1.294, .812, .812, .136, LIGHT, glow=.67, tag=f'N2:{1<<i}')
        post.cyl(0, 0, 1.294, .812, .812, .136, LIT, glow=1.39, tag=f'B2:{1<<i}')
        post.cyl(0, 0, 1.399, .956, .956, .101, BRASS)
        post.cyl(0, 0, 1.468, .873, .873, .067, CARVED)
        for k in range(4):
            a = post.at(yaw=k*90)
            a.box(0, -.322, .68, .23, .051, .23, paint, pitch=45)
            a.box(0, -.356, .68, .119, .023, .119, BRASS, pitch=45)
            a.ball(0, -.463, 1.041, .183, .033, .185, BRASS)
        effigy(post.at(0, 0, 1.493), i, paint)
        post.light(0, 0, 1.49, 3.667, .54)


def brakes(s):
    for i, (_, x, y) in enumerate(WINCHES):
        f = Frame(s, x, y)
        f.box(0, 0, .344, 2.004, 1.421, .688, BASE, solid=True)
        f.box(0, 0, .687, 2.123, 1.54, .103, BEAM)
        f.box(0, -.715, .406, 1.485, .09, .411, IRON)
        for k in range(3):
            f.cyl((k-1)*.411, -.782, .412, .26, .26, .083, COPPER, roll=90)
            f.cyl((k-1)*.411, -.83, .412, .18, .18, .044, INK, roll=90)
            for cars in range(k+1, 4):
                f.ball((k-1)*.411, -.858, .412, .179, .089, .179, LIT,
                       glow=1.15, tag=f'R6:{cars}')
        for side in (-1, 1):
            f.box(side*.748, .112, 1.018, .188, .631, .736, OAK)
            f.box(side*.748, .112, 1.354, .24, .77, .148, COPPER)
            f.cyl(side*.897, .111, 1.274, .34, .34, .18, BRASS, pitch=90)
            f.cyl(side*.589, .111, 1.274, .984, .984, .118, IRON, pitch=90)
            f.cyl(side*.518, .111, 1.274, .878, .878, .071, BRASS, pitch=90)
        for k in range(-6, 7):
            f.cyl(.076*k, .111, 1.274, .729, .729, .068, STEEL if k%2 else IRON, pitch=90)
        f.cyl(0, .112, 1.274, .199, .199, 1.981, COPPER, pitch=90)
        f.box(0, -.543, 1.031, .238, .212, .697, BLUE)
        f.cyl(0, -.527, 1.328, .211, .211, .393, COPPER, roll=90)
        for k in range(8):
            sn, cs = sin(radians(k*45)), cos(radians(k*45))
            f.cyl(.287*sn, -.771, 1.328+.287*cs, .066, .066, .59, BRASS, pitch=k*45)
            f.ball(.588*sn, -.771, 1.328+.588*cs, .112, .112, .112, OAK)
            t = radians(k*45+22.5)
            f.box(.429*sin(t), -.779, 1.328+.429*cos(t), .399, .08, .077, COPPER, pitch=k*45+22.5)
        status(f.at(0, -.846, 1.328), 1<<i, slot=5)
        f.light(0, -.716, 1.762, 4, .544)


def passenger(p, n):
    coat = (TEAL, RED, BLUE, '#675473', '#735132', '#475b55', '#885136')[n%7]
    skin = ('#d7986f', '#815341', '#c37757', '#edbb95')[n%4]
    hat = (BLUE, OAK, BEAM, '#736966', RED)[n%5]
    p.cyl(0, 0, 1.154, .451, .419, .619, coat)
    p.ball(0, 0, 1.411, .564, .399, .311, coat)
    p.ball(0, -.032, 1.661, .317, .311, .377, skin)
    p.cyl(0, -.033, 1.52, .373, .391, .145, LINEN)
    p.ball(0, -.019, 1.773, .364, .369, .22, hat)
    p.cyl(0, -.03, 1.746, .381, .385, .073, hat)
    for sign in (-1, 1):
        p.ball(.061*sign, -.179, 1.667, .031, .031, .041, INK)


def cabin(f, car):
    paint = (RED, TEAL, '#73506a')[car]
    f.box(0, 0, .147, 2.736, 2.936, .201, INK)
    f.box(0, 0, .256, 2.791, 3.003, .087, PINE)
    f.box(0, 0, 2.464, 2.941, 3.192, .148, BLUE)
    f.box(0, 0, 2.604, 2.811, 3.03, .163, TILE)
    for row in range(3):
        for col in range(3):
            n = car*9+row*3+col
            passenger(f.at((col-1)*.79, (row-1)*.881, .317+.038*((n*3)%4), yaw=n*23%37-18), n)
    for side in (-1, 1):
        f.rod((0, side*.317, 4.37), (side*1.046, side*.73, 2.613), .173, IRON)
        f.rod((0, side*.317, 4.37), (-side*1.046, side*.73, 2.613), .173, IRON)
        f.box(0, 0, 3.201, .166, 1.591, .145, COPPER, roll=side*31)
        f.cyl(0, .487*side, 4.626+side*.058, .422, .422, .436, INK, pitch=90)
        for end in (-1, 1):
            f.cyl(.237*end, .487*side, 4.626+side*.058, .491, .491, .081, STEEL, pitch=90)
            f.cyl(.295*end, .487*side, 4.626+side*.058, .233, .233, .07, BRASS, pitch=90)
    f.box(0, 0, 4.161, .539, 1.449, .243, IRON, roll=6.843)
    for k in range(4):
        p = f.at(yaw=k*90)
        width = 2.73 if k%2 == 0 else 2.944
        p = p.at(0, -1.411 if k%2 == 0 else -1.307)
        p.box(0, 0, .779, width, .13, 1.031, paint)
        p.box(0, 0, 2.319, width, .155, .199, paint)
        p.box(0, 0, 1.301, width, .192, .079, BRASS)
        p.box(0, 0, .375, width, .176, .087, COPPER)
        p.box(0, 0, 2.214, width, .18, .062, BRASS)
        for sign in (-1, 1):
            p.box((width*.5-.074)*sign, 0, 1.369, .165, .173, 2.163, BEAM)
            p.box((width*.5-.074)*sign, -.081, 1.354, .069, .056, 1.967, BRASS)
            p.box(.439*sign, 0, 1.754, .096, .11, .944, BEAM)
            p.box(.873*sign, -.082, .835, .556, .052, .618, COPPER)
            p.box(.873*sign, -.122, .835, .479, .043, .523, paint)
            p.box(1.033*sign, 0, .728, .341, .193, .387, paint)
        p.cyl(0, -.079, .818, .682, .682, .087, BRASS, roll=90)
        p.cyl(0, -.136, .818, .607, .607, .065, BLUE, roll=90)
        for j in range(car+1):
            p.box((j-car/2)*.12, -.181, .818, .046, .026, .266, GILT, glow=.46)
        if k in (0, 2):
            for side in (-1, 1):
                lantern(p.at(side*1.158, -.144, 2.049), .106)


def railway(s):
    # The entire travel envelope is over the fenced dock or beyond the wall.
    # Cable pitch is 0.12, matching the animated descent in both clients.
    s.box(0, 47.31, .487, 12.289, 5.687, .974, BASE, solid=True)
    s.box(0, 47.31, .965, 12.367, 5.778, .086, BEAM)
    s.box(0, 47.31, 1.002, 12.431, 5.822, .062, OAK)
    s.box(0, 54.042, .637, 11.723, 7.928, 1.274, IRON, solid=True)
    for j in range(-8, 9):
        s.box(j*.712, 44.443, .485, .665, .121, .782, STONE if j%2 else BASE)
        s.box(j*.712, 44.373, .755, .176, .043, .18, BRASS, pitch=45)
    for i, x in enumerate((-3.75, 0, 3.75)):
        cabin(Frame(s, x, 92, 6.4, tag='car'), i)
        rail = Frame(s, x, 47, 5.4)
        rail.rod((0, -2.473, -.29676), (0, 75, 9), .126, INK)
        for sign in (-1, 1):
            rail.rod((sign*.635, -2.473, .419), (sign*.635, 75, 9.716), .086, IRON)
            rail.box(sign*1.449, 3.389, -3.65, .177, 8.489, .709, BEAM)
            rail.box(sign*1.449, 3.389, -3.259, .245, 8.601, .123, BRASS)
            rail.cyl(sign*.483, -2.33, -.303, .937, .937, .174, COPPER, pitch=90)
            rail.cyl(sign*.587, -2.33, -.303, .736, .736, .114, INK, pitch=90)
            rail.cyl(sign*.668, -2.33, -.303, .231, .231, .135, BRASS, pitch=90)
        rail.cyl(0, -2.33, -.303, .793, .793, .937, STEEL, pitch=90)
    for y in (44.67, 53.7, 80, 104):
        p = Frame(s, 0, y)
        h = 5.4+(y-47)*.12
        foot = 0 if y<58 else -13
        p.box(0, 0, h+.732, 15.951, .639, .582, BEAM)
        p.box(0, 0, h+1.047, 16.127, .667, .148, COPPER)
        p.box(0, 0, h+1.183, 16.239, .731, .153, OAK)
        for side in (-1, 1):
            x = 7.302*side
            p.box(x, 0, (h+foot)*.5, .694, .783, h-foot+1.216, BEAM, solid=y<58)
            p.box(x, 0, foot+.708, 1.064, 1.146, 1.416, BASE)
            p.box(x, 0, foot+1.461, 1.118, 1.193, .17, CARVED)
            p.rod((x, 0, h-1.629), (x-2.104*side, 0, h+.652), .331, OAK)
            p.box(x, 0, h-1.712, .873, .942, .266, COPPER)
            p.cone(x, 0, h+1.72, .73, .73, 1.384, BRASS)
            lantern(p.at(x, -.598, h-.898), .174)
            if y < 58:
                p.light(x, -1, h-1.16, 5, 1)
        for x in (-3.75, 0, 3.75):
            p.box(x, 0, h+.423, .663, .516, .671, IRON)
            p.box(x, 0, h+.123, .844, .411, .173, BRASS)
            if y<45:
                p.box(x, -.359, h+.758, 1.126, .103, .446, BLUE)
                for j in range((-3.75, 0, 3.75).index(x)+1):
                    p.box(x+(.156*j-(x+3.75)/3.75*.078), -.419, h+.758,
                          .074, .044, .23, GILT, glow=.47)
