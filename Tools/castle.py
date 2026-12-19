"""Vespera, a Renaissance hill town, built in metres from small reusable architectural forms.

All placement is deterministic. A facade's local X runs across its face and its
local Y goes into the building. North is positive world Y.
"""
from math import cos, sin, radians, degrees, atan2, hypot, pi
from random import Random

FOOT, STONE, ASHLAR, IVORY = '564842', 'a68c74', 'c1a887', 'e8d5b1'
ROOF, TILE, SLIT = 'ba5535', '99402b', '342d32'
OCHRE, UMBER, PEACH, CREAM, ROSE, MINT = 'dab577','bb6947','dc996f','ead9b7','c36857','90a18b'
STUCCO = (OCHRE,PEACH,CREAM,ROSE,MINT,UMBER)
LEAF, OLIVE, GRASS, FIR = '507542', '98a15b', '80904c', '254536'
MARBLE, FLAG, PATH, WATER = 'faefd5', 'a08d7a', 'beaa92', '4fadaa'
BEAM, WOOD, PINE = '553935', '845342', 'bc885c'
GOLD, ORE = 'dfad62', '95633c'
RED, TEAL, LIT = '973f35', '266369', 'ffbd64'


class Bay:
    """Local facade coordinates, including rotation around the vertical axis."""
    def __init__(self, scene, x=0, y=0, z=0, heading=0):
        self.s, self.x, self.y, self.z, self.a = scene, x, y, z, heading
        self.i, self.j = cos(radians(heading)), sin(radians(heading))

    def p(self, x, y, z):
        return self.x+x*self.i-y*self.j, self.y+x*self.j+y*self.i, self.z+z

    def at(self, x, y=0, z=0, a=0):
        return Bay(self.s, *self.p(x, y, z), self.a+a)

    def b(self, x, y, z, w, d, h, col, *, a=0, p=0, r=0, hard=False, g=0):
        self.s.box(*self.p(x, y, z), w, d, h, '#'+col,
                   yaw=self.a+a, pitch=p, roll=r, solid=hard, glow=g)

    def c(self, x, y, z, w, d, h, col, *, a=0, p=0, r=0, g=0):
        self.s.cyl(*self.p(x, y, z), w, d, h, '#'+col,
                   yaw=self.a+a, pitch=p, roll=r, glow=g)

    def k(self, x, y, z, w, d, h, col, *, a=0, p=0, r=0, g=0):
        self.s.cone(*self.p(x, y, z), w, d, h, '#'+col,
                    yaw=self.a+a, pitch=p, roll=r, glow=g)

    def e(self, x, y, z, w, d, h, col, *, a=0, p=0, r=0, g=0):
        self.s.ball(*self.p(x, y, z), w, d, h, '#'+col,
                    yaw=self.a+a, pitch=p, roll=r, glow=g)

    def l(self, x, y, z, radius=6, power=1):
        self.s.light(*self.p(x, y, z), '#'+LIT, radius, power)

    def stroke(self, x1, z1, x2, z2, y, w, d, col, g=0):
        """Beam running between two points on a facade."""
        self.b((x1+x2)*.5, y, (z1+z2)*.5, hypot(x2-x1,z2-z1), d, w,
               col, p=-degrees(atan2(z2-z1,x2-x1)), g=g)


def lamp(t, h=0, *, lights=False, big=1):
    """A copper-framed oil lamp. Base of the reservoir sits at h."""
    s = big
    t.b(0,0,h+.075*s,.48*s,.48*s,.15*s,ORE)
    t.b(0,0,h+.46*s,.35*s,.35*s,.65*s,LIT,g=1.45)
    for i in (-1,1):
        for j in (-1,1):
            t.b(.185*i*s,.185*j*s,h+.45*s,.045*s,.045*s,.65*s,BEAM)
    t.b(0,0,h+.8*s,.52*s,.52*s,.1*s,ORE)
    t.k(0,0,h+1.02*s,.69*s,.69*s,.38*s,ORE)
    if lights:
        t.l(0,0,h+.44*s,6*s,1.3)


def lamppost(t, banner=None, lights=False):
    t.b(0,0,.29,.7,.7,.58,FOOT)
    t.b(0,0,.63,.81,.81,.18,ASHLAR)
    t.b(0,0,2.3,.32,.32,3.25,BEAM)
    t.b(0,0,1.2,.52,.52,2.4,FOOT,hard=True)
    for z in (1.23,2.76,3.68):
        t.b(0,0,z,.39,.39,.11,ORE)
    t.b(0,0,3.9,3,.27,.25,BEAM)
    t.b(0,0,4.06,3.1,.32,.09,ORE)
    for i in (-1,1):
        t.stroke(0,3,1.12*i,3.89,0,.15,.2,WOOD)
        t.b(1.23*i,0,3.64,.06,.06,.46,ORE)
    lamp(t.at(-1.23),2.46,lights=lights,big=.87)
    if banner:
        pennant(t.at(1.02,0,3.55),.87,2.05,banner,False)
    else:
        lamp(t.at(1.23),2.46,big=.87)


def pennant(t, w, h, col, detail=True):
    """Split swallowtail with a golden eight-point Morning Star."""
    t.b(0,0,.08,w*1.22,.14,.14,GOLD)
    t.b(0,0,-h*.435,w,.105,h*.87,col)
    for i in (-1,1):
        t.b(w*.37*i,0,-.92*h,.26*w,.105,.16*h,col)
        t.b(w*.431*i,0,-.431*h,.038*w,.119,.86*h,GOLD)
    t.b(0,0,-.38*h,w*.35,.135,w*.35,GOLD,p=45)
    if detail:
        for p in (0,45):
            t.b(0,0,-.38*h,.09*w,.145,.7*w,GOLD,p=p)
            t.b(0,0,-.38*h,.09*w,.145,.7*w,GOLD,p=p+90)
        t.b(0,0,-.38*h,.18*w,.16,.18*w,col,p=45)
        t.b(0,0,-.76*h,.9*w,.12,h*.022,GOLD)


def doorway(t,w=2.4,h=3.2,seal=RED):
    """Closed doors sit flush against a solid building, no invisible barriers."""
    t.b(0,-.08,h*.5,w+.3,.23,h,SLIT)
    for i in range(8):
        t.b((i-3.5)*w/8,-.195,h*.49,w*.116,.12,h*.98,WOOD if i%3 else ORE)
    for i in (-1,1):
        for z in (.24,.78):
            t.b(i*.31*w,-.27,z*h,w*.38,.11,.18,FOOT)
        t.c(i*.104*w,-.35,h*.43,.16*w,.16*w,.15,GOLD,r=90)
        t.b(i*.55*w,-.15,h*.5,.24,.41,h,ASHLAR)
    t.b(0,-.19,h+.09,w*1.4,.63,.31,IVORY)
    t.b(0,-.22,h+.33,w*1.45,.69,.19,MARBLE)
    t.b(0,-.25,h+.97,1.05,.13,1.05,seal,p=45)
    t.b(0,-.34,h+.97,.61,.08,.61,GOLD,p=45)
    t.b(0,-.61,.046,w*1.42,1.2,.092,ASHLAR)


def road(t, start, end, width, rng, *, marks=0, h=.009, color=PATH):
    dx,dy = end[0]-start[0],end[1]-start[1]
    length = hypot(dx,dy)
    r = t.at(*start,0,degrees(atan2(-dx,dy)))
    r.b(0,length*.5,h-.03,width,length,.06,color)
    for i in (-1,1):
        x = width*.5*i
        pos = 0
        while pos < length-.1:
            jump = min(rng.uniform(1.3,3.3),length-pos)
            r.b(x+rng.uniform(-.16,.17),pos+jump*.5,h-.017,
                rng.uniform(.43,.75),jump-.036,.047,IVORY,a=rng.uniform(-3,3))
            pos += jump
        if marks:
            # Wagon tracks cut through the travertine at the centre.
            r.b(i*marks,length*.5,h-.006,.105,length,.017,ASHLAR)
            r.b(i*(marks+.084),length*.5,h-.004,.061,length,.015,IVORY)
    for i in range(int(width*length*.073)):
        r.b(rng.uniform(-.42,.42)*width,rng.random()*length,h-.006,
            rng.uniform(.22,.73),rng.uniform(.28,.93),.018,IVORY,a=rng.uniform(-6,6))


def paving(t,radius,accent=ORE,raised=.036):
    """Carved inlay around a district. Markers stay low enough to walk across."""
    t.c(0,0,raised-.034,2*radius,2*radius,.068,ASHLAR)
    t.c(0,0,raised-.032,1.9*radius,1.9*radius,.075,IVORY)
    t.c(0,0,raised-.023,1.83*radius,1.83*radius,.074,PATH)
    for j in range(16):
        r = t.at(0,0,raised+ .012,j*22.5)
        r.b(0,radius*.922,.006,.085,radius*.158,.018,accent)
        if j%2==0:
            r.b(0,radius*.813,.006,.35,.35,.019,accent,a=45)
        if j%4==0:
            for s in (-1,1):
                r.b(s*.193,radius*.782,.007,.12,.62,.018,accent,a=29*s)


def ground(t):
    rng = Random(800)
    t.b(0,0,-1.5,137,124,3,FLAG,hard=True)
    # Parcels of bare earth, wagon tracks and the broad central processional way.
    for x in (-32,32):
        road(t,(x,-40),(x,44),6,rng,marks=.93)
    for y in (-20,20):
        road(t,(-59,y),(59,y),5.5,rng,h=.011)
        for i in (-1,1):
            road(t,(32*i,y),(11*i,y*.5),4.5,rng,h=.013)
    road(t,(-53,-36),(53,-36),4.65,rng,h=.012)
    road(t,(-42,37),(42,37),4.65,rng,h=.014)
    for i in (-1,1):
        road(t,(i*51,-2),(i*14,0),4.15,rng,h=.016)
        road(t,(i*5,-36),(i*29,-20),3.9,rng,h=.015)
        road(t,(i*7,37),(i*30,20),3.9,rng,h=.015)
    road(t,(0,-58),(0,49),9.15,rng,marks=1.03,color=PATH,h=.019)
    paving(t,16,ORE)
    for i in (-1,1):
        paving(t.at(-32,20*i),7.9,RED)
        paving(t.at(32,20*i),7.9,TEAL)
    for side in (-1,1):
        for x,y in ((50,0),(19,32),(32,0)):
            u=t.at(side*x,y)
            # Narrow tile border around the newer relief stations.
            u.b(0,0,.004,14.64,14.64,.041,ASHLAR)
            u.b(0,0,.005,14.27,14.27,.056,PATH)
            for i in range(4):
                a=u.at(0,0,0,i*90)
                a.b(0,7.19,.032,14.38,.094,.017,ORE)
                a.b(7.19,7.19,.038,.29,.29,.018,ORE,a=45)
    # A compass rose around the dispatch plinth.
    for i in range(8):
        u = t.at(0,0,.063,45*i)
        for s in (-1,1):
            u.b(s*.44,4.2,0,.15,4.3,.015,ORE,a=s*12)
        u.b(0,6.42,0,.59,.59,.015,GOLD,a=45)
    # Central promenade. Curb stones and alternating long slabs.
    for x in (-1,1):
        for y in list(range(-57,-16,2))+list(range(17,49,2)):
            t.b(x*4.43,y,.023,.43,1.966,.036,STONE)
            t.b(x*4.15,y,.022,.085,1.96,.028,ORE)


def clock(t,r):
    """The brass sun on the civic clock marks the end of the day's trade."""
    for depth,diam,col,glow in (
        (0,2.34,FOOT,0),(-.24,2.17,IVORY,0),(-.34,2.05,ORE,0),
        (-.42,1.97,LIT,1),(-.51,1.88,ROOF,0),
        (-.56,1.45,GOLD,0),(-.6,1.406,TEAL,0),(-.65,1.24,ROOF,0)):
        t.c(0,depth,0,diam*r,diam*r,.21,col,r=90,g=glow)
    for i in range(24):
        a = pi*i/12
        length = .212 if i%2==0 else .105
        t.b(.82*r*sin(a),-.68,.82*r*cos(a),.038*r,.17,length*r,
            LIT,p=i*15,g=1.4)
        if i%2==0:
            t.b(1.104*r*sin(a),-.52,1.104*r*cos(a),.108*r,.21,
                .108*r,GOLD,p=i*15+45)
    for i in range(8):
        a = pi*i/4
        t.b(.37*r*sin(a),-.8,.37*r*cos(a),.022*r,.14,.42*r,GOLD,p=i*45)
        t.b(.56*r*sin(a),-.81,.56*r*cos(a),.064*r,.14,.064*r,GOLD,p=i*45+45)
    t.stroke(-.53*r,.48*r,.14*r,-.119*r,-1.03,.059*r,.19,LIT,1.22)
    t.stroke(-.05*r,.1*r,.255*r,-.492*r,-1.16,.084*r,.19,LIT,1.22)
    t.c(0,-1.36,0,r*.265,r*.265,.34,ORE,r=90)
    t.c(0,-1.57,0,r*.17,r*.17,.16,LIT,r=90,g=1.46)


def crate(t,w=1.21,seal=None,hard=True):
    t.b(0,0,w*.476,w,w,w*.952,WOOD,hard=hard)
    for z in (.09,.862):
        t.b(0,0,z*w,w*1.04,w*1.04,.09*w,PINE)
    for x in (-.457,.457):
        t.b(x*w,0,.48*w,.108*w,w*1.04,.92*w,BEAM)
    t.stroke(-.39*w,.18*w,.39*w,.79*w,-.51*w,w*.13,.065*w,PINE)
    t.b(0,0,.977*w,w*1.019,w*1.019,.08*w,PINE)
    if seal:
        t.b(0,-.548*w,.51*w,.42*w,.07*w,.42*w,seal,p=45)
        t.b(0,-.591*w,.51*w,.22*w,.04*w,.22*w,GOLD,p=45)


def keg(t,h=1.3):
    t.c(0,0,h*.472,.698*h,.698*h,.944*h,WOOD)
    t.b(0,0,h*.443,.548*h,.548*h,.886*h,BEAM,hard=True)
    for z in (.124,.252,.784,.907):
        t.c(0,0,h*z,.735*h,.735*h,h*.058,FOOT)
    t.c(0,0,.972*h,.71*h,.71*h,h*.055,PINE)


def firebox(t,h=1.75):
    """A brazier on a column of dressed stone."""
    t.b(0,0,h*.37,1.05,1.05,h*.74,STONE,hard=True)
    t.b(0,0,.17,1.28,1.28,.34,FOOT)
    t.b(0,0,h*.65,1.21,1.21,.2,ASHLAR)
    t.c(0,0,h*.735,1.27,1.27,.14,ORE)
    t.c(0,0,h*.79,1.52,1.52,.24,SLIT)
    t.c(0,0,h*.86,1.63,1.63,.142,ORE)
    t.c(0,0,h*.916,1.37,1.37,.11,'ff7f4d',g=1.77)
    for i in range(8):
        u = t.at(0,0,h*.93,i*45)
        u.b(0,.736,.163,.112,.117,.46,FOOT)
        u.k(0,.309,.126,.33,.33,.43+.26*cos(i*1.61),'ff7f4d',r=i*4-10,g=1.52)
    t.k(0,0,h*.94+.29,.59,.59,.79,LIT,p=-8,g=1.92)
    t.l(0,0,h+.32,7,1.44)


def market(t,col,cargo=0):
    """Unoccupied trader's stand used to distribute hot food and blankets."""
    t.b(0,0,.57,5.36,2.03,1.14,BEAM,hard=True)
    t.b(0,0,1.13,5.58,2.17,.219,PINE)
    for i in range(-7,8):
        t.b(i*.35,-1.034,.57,.326,.086,.97,WOOD if i%3 else ORE)
    for s in (-1,1):
        t.b(s*2.49,0,2,.16,2.05,2.34,WOOD)
        t.b(s*2.51,0,3.29,.21,3.23,.26,BEAM,r=16)
        t.b(0,s*.98,1.773+.27*s,5.31,.21,.17,BEAM)
        t.b(s*2.47,-.987,1.76,.29,.25,3.53,BEAM)
    t.b(0,1,2.51,5.12,.18,2.68,WOOD)
    for i in range(-4,5):
        col2=col if i%2==0 else IVORY
        t.b(i*.668,0,3.69,.665,3.38,.16,col2,r=13)
        t.b(i*.668,-1.6,3.093,.665,.135,.45,col2)
        t.b(i*.668,-1.561,2.879,.46,.14,.45,col2,p=45)
    lamp(t.at(-2.01,-.58),1.26,lights=True,big=.79)
    for i in range(3):
        a = t.at(i*1.17-.75,-.11,1.24)
        if cargo==1:
            # Folded blankets and leather shoulder straps.
            for j in range(i+2):
                a.b(0,0,j*.199+.1,1.01,1.23,.188,(RED,IVORY,TEAL)[j%3])
            a.b(0,0,(i+2)*.099,.17,1.27,(i+2)*.205,BEAM)
        elif cargo==2:
            a.c(0,0,.38,.91,.91,.76,FOOT)
            a.c(0,0,.784,.91,.91,.071,ORE)
            a.c(0,0,.798,.79,.79,.09,WOOD)
            for j in range(5):
                a.e(.24*cos(j*1.256),.24*sin(j*1.256),.838,.23,.23,.21,ORE)
        else:
            a.b(0,0,.164,1.02,1.4,.328,ORE)
            for j in range(6):
                a.e((j%2-.5)*.484,(j//2-1)*.416,.358,.428,.51,.45,
                    (RED,PINE,TEAL)[i])


def handcart(t,accent=TEAL):
    """Relief cart with projecting runners and two braces."""
    t.b(0,0,.62,2.15,3.77,.42,WOOD,hard=True)
    for side in (-1,1):
        t.b(side*.89,0,.38,.16,4.11,.29,BEAM)
        for y in (-1.14,1.14):
            t.c(side*1.12,y,.56,1.12,1.12,.23,BEAM,p=90)
            t.c(side*1.24,y,.56,.92,.92,.11,WOOD,p=90)
            t.c(side*1.31,y,.56,.31,.31,.14,ORE,p=90)
        t.b(side*.89,-2.22,.39,.16,.66,.34,BEAM,r=-30)
        for z in (1.04,1.41):
            t.b(side*1.014,0,z,.145,3.73,.275,WOOD)
            t.b(0,side*1.835,z,2.12,.155,.275,PINE)
        for y in (-1.72,.12,1.72):
            t.b(side*1.038,y,1.06,.168,.167,1.21,BEAM)
    crate(t.at(.135,.865,.83),1.51,accent,False)
    for j in range(4):
        t.b(-.13,-.87,.95+j*.21,1.46,1.47,.2,(accent,IVORY)[j%2])
    for x in (-.51,.35):
        t.b(x,-.87,1.3,.114,1.5,.91,BEAM)


def chimney(t,h,w):
    t.b(0,0,h*.5,w,w,h,FOOT)
    for i in range(6):
        t.b(0,0,h*(.374+i*.118),w*1.13,w*1.13,.59,ORE)
        t.b(0,0,h*(.374+i*.118)+.46,w*1.06,w*1.06,.23,ASHLAR)
    t.b(0,0,h,w*1.22,w*1.22,.71,STONE)
    t.b(0,0,h+.52,w*1.31,w*1.31,.36,IVORY)
    for j in range(4):
        a = t.at(0,0,h-1.62,90*j)
        for i in (-.25,0,.25):
            a.b(w*i,-.497*w,0,w*.098,.17,1.52,'ff7f4d',g=1.33)


def smithy(t):
    """The west foundry, recognizable by its twin chimneys and copper pipework."""
    u = t.at(-46,-20,0,90)
    u.b(0,5.75,5,23,11.5,10,UMBER,hard=True)
    u.b(0,5.75,.67,23.5,12,1.34,FOOT)
    for side in (-1,1):
        # Three-valley roof and a chimney, different heights for easy orientation.
        chimney(u.at(side*6.83,8.18),23+4.5*side,3.61)
        for i in (-1,1):
            u.b(side*5.68+i*2.99,5.86,11.42,7.31,12.54,.49,ORE,p=32*i)
            u.b(side*5.68+i*2.99,5.86,11.69,7.31,12.54,.24,ROOF,p=32*i)
        for i in range(-3,4):
            height = 3.12-.89*abs(i)
            u.b(side*5.68+i*1.46,5.75,10+height*.5,1.47,11.5,height,WOOD)
        for x in (2.68,10.44):
            u.b(side*x,-.31,5.6,.89,1.05,11.2,FOOT,hard=True)
            for z in (1,1.51,4,6.2,9.1):
                u.b(side*x,-.34,z,1.12,1.19,.27,ASHLAR)
        for dx in (-1.21,1.21):
            lancet(u.at(side*6.33+dx,0,5.06),1.29,3.5,True)
        pennant(u.at(6.56*side,-.85,10.97),1.26,2.76,RED,False)
        # Heat exchanger. Overhead pipes branch into the forge and two stacks.
        for z in (2.84,4.03):
            u.c(side*6.33,-.51,z,.49,.49,8.67,ORE,p=90)
            for x in (2.36,4,6.51,8.8,10.61):
                u.c(side*x,-.51,z,.65,.65,.2,GOLD,p=90)
        u.c(side*10.61,-.53,2.24,.62,.62,4.48,ORE)
        u.e(side*10.61,-.53,4.03,.77,.77,.77,GOLD)
        for x in (5.61,7.73):
            u.b(side*x,-.42,1.09,1.39,1.33,2.18,BEAM,hard=True)
            u.c(side*x,-.42,1.19,1.89,1.89,2.38,ORE)
            for z in (.33,1.81,2.24):
                u.c(side*x,-.42,z,2.02,2.02,.18,FOOT)
            u.c(side*x,-.42,2.56,.37,.37,.66,GOLD)
        side_wall = u.at(side*11.5,5.77,0,90*side)
        doorway(side_wall,2.4,3.53,RED)
        for dx in (-3.77,0,3.77):
            lancet(side_wall.at(dx,0,5.3),1.33,2.73,True,True)
    u.b(0,-.31,7.57,4,.85,12.51,FOOT,hard=True)
    u.b(0,-.37,13.56,4.91,1.28,.63,ASHLAR)
    u.b(0,-.39,14,5.1,1.34,.27,IVORY)
    u.b(0,-.92,2.63,5,.8,5.26,STONE,hard=True)
    u.b(0,-1.39,2.35,3.78,.5,4.69,SLIT)
    u.b(0,-1.64,2.16,2.84,.21,3.77,'ff7f4d',g=1.12)
    u.b(0,-1.79,1.29,2.77,.11,2,LIT,g=1.26)
    for i in range(-3,4):
        u.b(i*.397,-1.912,2.16,.091,.14,3.77,SLIT)
    arch(u.at(0,-1.18),4.15,3.89,6.44,1.26,.46,ORE)
    u.l(0,-2.26,2.67,9,2.3)
    # A high flux of molten ore marks the casting channel.
    u.b(0,-3.35,.352,2.77,4.22,.704,FOOT,hard=True)
    u.b(0,-3.35,.721,1.9,4.04,.101,'ff7f4d',g=1.43)
    for side in (-1,1):
        u.b(1.164*side,-3.35,.84,.457,4.23,.32,ASHLAR)
    u.b(0,-5.35,.792,2.79,.43,.27,STONE)
    # Large flywheel above the hearth.
    u.c(0,-.77,9.86,3.41,3.41,.31,ORE,r=90)
    u.c(0,-1,9.86,2.83,2.83,.24,SLIT,r=90)
    for i in range(12):
        a = pi*i/6
        u.b(1.9*sin(a),-.95,9.86+1.9*cos(a),.53,.36,.69,ORE,p=i*30)
        if i<6:
            u.b(0,-1.25,9.86,.194,.23,2.94,GOLD,p=i*30)
    u.c(0,-1.57,9.86,1,1,.66,ORE,r=90)
    u.c(0,-1.89,9.86,.46,.46,.11,LIT,r=90,g=.77)
    # Stacked timber for the furnace on the north side.
    lumber(t.at(-53,-34,0,21))
    lumber(t.at(-53.86,-31,0,-5))
    for i in range(4):
        crate(t.at(-42.3+i*1.7,-29.1,0,7),1.38,RED if i==2 else None)
    for dx in (-2,0,2):
        t.b(-32+dx,-9.48,1.12,1.93,1.56,2.24,FOOT,hard=True)
        for j in range(4):
            t.b(-32+dx,-9.48,j*.49+.62,2.04,1.68,.42,ORE)
        t.b(-32+dx,-9.48,2.37,2.06,1.71,.17,IVORY)
    # Smith's anvil and hammer.
    a = t.at(-23.4,-26.5,0,17)
    a.c(0,0,.54,1.51,1.51,1.08,WOOD)
    a.b(0,0,.48,1.26,1.26,.96,BEAM,hard=True)
    a.b(0,0,1.16,.98,.83,.16,FOOT)
    a.b(0,0,1.32,.49,.52,.33,SLIT)
    a.b(0,0,1.57,1.27,.68,.25,FOOT)
    a.k(.91,0,1.57,.42,.42,.76,FOOT,p=90)
    a.b(-.38,0,1.79,.14,.91,.13,WOOD,a=-34)
    a.b(-.56,-.24,1.828,.41,.18,.26,SLIT,a=-34)
    for i in range(3):
        keg(t.at(-42.37,-11.08+i*1.53),1.53 if i==1 else 1.32)


def lumber(t):
    t.b(0,0,.61,4.82,1.78,1.22,BEAM,hard=True)
    for m in range(4):
        for i in range(5-m):
            y = (i-2+m*.5)*.437
            t.c(0,y,m*.39+.36,.48,.48,4.99,BEAM,p=90)
            for side in (-1,1):
                t.c(side*2.511,y,m*.39+.36,.376,.376,.06,PINE,p=90)
        if m==3:
            t.c(0,0,1.71,.55,.68,5.01,BEAM,p=90)
    for side in (-1,1):
        t.b(side*1.81,0,.18,.36,2.64,.31,ORE)
        for i in (-1,1):
            t.b(side*1.81,1.14*i,.65,.21,.21,1.31,WOOD)


def rose(t,r):
    t.c(0,-.15,0,2.18*r,2.18*r,.48,IVORY,r=90)
    t.c(0,-.36,0,2*r,2*r,.34,SLIT,r=90)
    t.c(0,-.56,0,1.94*r,1.94*r,.13,TEAL,r=90,g=.38)
    for i in range(12):
        a = i*30
        sx,sy = sin(radians(a)),cos(radians(a))
        t.b(.652*r*sx,-.677,.652*r*sy,.25*r,.15,.46*r,LIT,p=a,g=.62)
        t.b(.81*r*sx,-.702,.81*r*sy,.177*r,.15,.177*r,LIT,p=a+45,g=.62)
        t.b(.624*r*sx,-.787,.624*r*sy,.033*r,.14,.56*r,ORE,p=a)
    t.c(0,-.85,0,.76*r,.76*r,.28,GOLD,r=90)
    t.c(0,-1,0,.65*r,.65*r,.19,RED,r=90)
    for i in range(4):
        t.b(0,-1.11,0,.072*r,.18,.565*r,LIT,p=i*45,g=1.13)


