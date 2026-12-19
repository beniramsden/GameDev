"""Frostwake's citadel, built in metres from small reusable architectural forms.

All placement is deterministic. A facade's local X runs across its face and its
local Y goes into the building. North is positive world Y.
"""
from math import cos, sin, radians, degrees, atan2, hypot, pi
from random import Random

FOOT, STONE, ASHLAR, IVORY = '38415a', '5c6980', '8492a7', 'b7c2cb'
ROOF, SLIT = '233952', '192b40'
BEAM, WOOD, PINE = '553935', '845342', 'bc885c'
SNOW, PATH, ICE = 'd8e7ef', 'a5b6c2', '83b9d1'
FIR, GOLD, ORE = '1a4144', 'dfad62', '95633c'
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
    t.b(0,0,h+.8*s,.52*s,.52*s,.1*s,GOLD)
    t.k(0,0,h+1.02*s,.69*s,.69*s,.38*s,ROOF)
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
    t.b(0,0,4.06,3.1,.32,.09,SNOW)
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


def arch(t, w, spring, crown, depth, strip, col=IVORY):
    """A pair of mirrored ogee ribs. Local opening starts at the origin."""
    for side in (-1,1):
        xx = side*w*.5
        t.b(xx,0,spring*.5,strip,depth,spring,col)
        t.b(xx,0,spring,strip*1.6,depth*1.11,strip*.8,col)
        last = (xx,spring)
        for x,z in ((.91,.32),(.59,.66),(0,1)):
            here = (xx*x,spring+z*(crown-spring))
            t.stroke(*last,*here,0,strip,depth,col)
            last = here
    t.b(0,0,crown,strip*1.2,depth*1.1,strip*1.2,GOLD,p=45)


def lancet(t, w, h, lit=True, ornate=False):
    """Simple lancet on a wall at local y=0 with a carved sill at z=0."""
    t.b(0,-.08,h*.41,w,.2,h*.82,SLIT)
    t.b(0,-.08,h*.825,w*.707,.2,w*.707,SLIT,p=45)
    t.b(0,-.16,0,w*1.31,.43,.13*w,ASHLAR)
    if lit:
        t.b(0,-.192,h*.42,w*.72,.065,h*.73,LIT,g=.65)
        t.b(0,-.192,h*.786,w*.51,.065,w*.51,LIT,p=45,g=.65)
        t.b(0,-.238,h*.42,w*.077,.07,h*.85,BEAM)
        t.b(0,-.24,h*.61,w,.09,w*.11,BEAM)
    if ornate:
        arch(t.at(0,-.152),w*1.16,h*.69,h*.88+.44*w,.255,.119*w)
        t.b(0,-.23,.1*w,w*1.4,.45,.084*w,SNOW)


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
    t.b(0,-.22,h+.33,w*1.45,.69,.19,SNOW)
    t.b(0,-.25,h+.97,1.05,.13,1.05,seal,p=45)
    t.b(0,-.34,h+.97,.61,.08,.61,GOLD,p=45)
    t.b(0,-.61,.046,w*1.42,1.2,.092,ASHLAR)


def spire(t, w, h, col=ROOF):
    """Tall copper needle roof with a snow collar and a bright brass finial."""
    t.c(0,0,0,w*1.05,w*1.05,.085*w,FOOT)
    t.k(0,0,h*.21,w*1.17,w*1.17,h*.4,col)
    t.k(0,0,h*.237,w*1.06,w*1.06,h*.39,SNOW)
    t.k(0,0,h*.54,.815*w,.815*w,h*.85,col)
    t.c(0,0,h*.67,.32*w,.32*w,.04*w,ORE)
    t.c(0,0,h*.83,.12*w,.12*w,.35*h,GOLD)
    t.e(0,0,h*.982,.19*w,.19*w,.19*w,GOLD)
    t.k(0,0,h*1.08,.085*w,.085*w,h*.2,GOLD)


def tower(t,w,h,style='needle',facing=(0,),detailed=False):
    """Square foundations hold a cylindrical upper storey or a watch platform."""
    t.b(0,0,h*.5,w,w,h,STONE,hard=True)
    t.b(0,0,.53,w+.63,w+.63,1.06,FOOT)
    t.b(0,0,1.16,w+.78,w+.78,.22,ASHLAR)
    for x in (-1,1):
        for y in (-1,1):
            t.b(x*w*.46,y*w*.46,h*.49,.119*w,.119*w,h*.98,ASHLAR)
    for z in (.56,.91):
        t.b(0,0,z*h,w*1.1,w*1.1,.32,FOOT)
        t.b(0,0,z*h+.23,w*1.12,w*1.12,.14,IVORY)
    t.b(0,0,h,w*1.11,w*1.11,.42,ASHLAR)
    t.b(0,0,h+.27,w*1.15,w*1.15,.15,SNOW)
    for a in facing:
        side = t.at(0,0,0,a).at(0,-w*.5)
        for x in (-.184,.184):
            lancet(side.at(x*w,0,h*.636),w*.157,h*.19,True,detailed)
        if detailed:
            lancet(side.at(0,0,h*.18),w*.24,h*.25,False,True)
        else:
            side.b(0,-.08,h*.38,w*.076,.2,h*.14,SLIT)
    if style=='needle':
        spire(t.at(0,0,h+.4),w*1.22,w*1.67)
    elif style=='crown':
        for x in (-.45,-.15,.15,.45):
            for y in (-.45,-.15,.15,.45):
                if max(abs(x),abs(y))<.4:
                    continue
                t.b(x*w,y*w,h+.95,w*.19,w*.19,1.26,STONE)
                t.b(x*w,y*w,h+1.65,w*.208,w*.208,.18,SNOW)
        t.c(0,0,h+w*.27,w*.68,w*.68,w*.51,STONE)
        spire(t.at(0,0,h+w*.52),.8*w,1.45*w)
    elif style=='flat':
        return
    else:
        raise ValueError(style)


def cottage(t,w,d,h,accent,*,door=True):
    """Snow-laden half timbered shelter with an enclosed upper storey."""
    t.b(0,d*.5,h*.5,w,d,h,ASHLAR,hard=True)
    t.b(0,d*.5,h+.058*w,w*.39,d+.17,.154*w,WOOD)
    t.b(0,d*.5,h+.056*w,w*.26,d+.17,.235*w,WOOD)
    t.b(0,d*.5,h+.045*w,w*.685,d+.12,.09*w,WOOD)
    t.b(0,d*.5,.59,w+.28,d+.28,1.18,FOOT)
    t.b(0,d*.5,1.27,w+.43,d+.43,.18,IVORY)
    for side in (-1,1):
        t.b(side*(w*.5-.13),d*.5,h*.52,.38,d+.33,h,BEAM)
        t.b(side*w*.251,d*.5,h+.086*w,w*.573,d+1.26,.54,ROOF,p=side*31)
        t.b(side*w*.251,d*.5,h+.086*w+.285,w*.575,d+1.37,.26,SNOW,p=side*31)
        t.stroke(0,h+w*.22,w*.497*side,h-.064*w,-.27,.3,.4,BEAM)
    t.b(0,d*.5,h+.254*w,.4,d+1.41,.37,SNOW)
    t.b(0,-.115,h*.76,w+.46,.38,.38,BEAM)
    for x in (-.34,.34):
        t.b(w*x,-.14,h*.5,.24,.33,h,BEAM)
        lancet(t.at(w*x,0,1.45),.14*w,2.05,True)
    t.b(w*.275,d*.57,h+.85,1.42,1.27,w*.49,FOOT)
    t.b(w*.275,d*.57,h+.85+w*.23,1.71,1.48,.44,ASHLAR)
    t.b(w*.275,d*.57,h+1.12+w*.23,1.78,1.52,.14,SNOW)
    if door:
        doorway(t,2.18,3.1,accent)
    else:
        pennant(t.at(0,-.27,h-.2),1.72,h*.71,accent)
    for x in (-.33,.33):
        t.stroke(0,h*.74,w*x,h+.4,-.13,.22,.33,BEAM)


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
            # Long sled runners cut through the packed snow at the centre.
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
    t.b(0,0,-1.5,137,124,3,SNOW,hard=True)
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


def fir(t,h,snow=True,solid=True):
    t.c(0,0,h*.294,h*.074,h*.074,h*.59,BEAM)
    if solid:
        t.b(0,0,h*.23,h*.064,h*.064,h*.46,BEAM,hard=True)
    for i in range(4 if solid else 2):
        z = (.174+i*.158) if solid else (.14+i*.32)
        w = (.5-i*.083) if solid else (.56-i*.198)
        cone = (.385-i*.011) if solid else .548
        t.k(0,0,h*(z+cone*.5),h*w,h*w,h*cone,FIR,a=i*31)
        if snow:
            t.k(0,0,h*(z+cone*.651),h*w*.82,h*w*.82,h*cone*.79,SNOW,a=i*31)


def crag(t,h,w,col,cap=True,lean=0):
    t.k(0,0,h*.5,w,w*.84,h,col,p=lean)
    if cap:
        # Larger radius on the cap creates a faceted shelf of snow.
        t.k(h*.305*sin(radians(lean)),0,h*.5+h*.305*cos(radians(lean)),
            w*.415,w*.357,h*.407,SNOW,p=lean)


def horizon(t):
    rng = Random(41)
    # A deep ravine separates this spur from the others.
    t.b(0,0,-14,134,120,25,FOOT)
    t.b(0,0,-61,800,800,2,STONE)
    for i in range(44):
        a = 360*i/44+rng.uniform(-2,2)
        u = t.at(0,0,0,a).at(0,rng.uniform(173,245),-61)
        h = rng.uniform(116,204)
        w = rng.uniform(130,192)
        crag(u,h,w,STONE if i%3 else ASHLAR,True,rng.uniform(-17,17))
        for j in (-1,1):
            crag(u.at(w*.203*j,-w*.1,0,j*42),h*.78,w*.514,
                 FOOT if i%2 else STONE,True,j*rng.uniform(-11,6))
    for i in range(38):
        a = 360*i/38
        if 14<a<346:
            r = t.at(0,0,0,a).at(0,rng.uniform(114,136),-61)
            crag(r,rng.uniform(75,118),rng.uniform(65,87),FOOT,True,rng.uniform(-8,8))
            for x in range(-1,2):
                u = r.at(x*6,-26,53+rng.uniform(-2,2),rng.uniform(-40,40))
                fir(u,rng.uniform(18,33),i%2==0,False)
    # Separated northern dock, at the height of the receding aerial cable.
    t.b(0,135,-24,42,31,64,FOOT)
    t.b(0,125,8.5,18,14,1,WOOD)
    t.b(0,131,19,26,8,21,STONE)
    t.b(0,126.9,14.37,12,.22,11,SLIT)
    t.b(0,126.82,19.73,15,.31,.49,LIT,g=.9)
    for side in (-1,1):
        tower(t.at(14*side,130,8),6,27,'needle')
        pennant(t.at(side*9.5,126.78,26),3,11,RED)
        for p in range(3):
            t.b(side*7,120+2*p,9.91,.28,.28,1.82,BEAM)
        t.b(side*7,122,10.8,.32,4.7,.28,BEAM)
    spire(t.at(0,131,29),17,21)
    t.c(0,131,29,18,18,2,ASHLAR)


def curtain(t,length):
    """Simple defensive wall, its inner face coinciding with the play boundary."""
    t.b(0,1.5,3.38,length,3,6.76,STONE,hard=True)
    t.b(0,-.08,.78,length,.27,1.53,FOOT)
    t.b(0,-.116,1.67,length,.32,.19,ASHLAR)
    t.b(0,-.128,6.03,length,.42,.37,FOOT)
    t.b(0,1.5,6.806,length,3.65,.19,SNOW)
    count = round(length/3.5)
    for j in range(count):
        x = length*((j+.5)/count-.5)
        t.b(x,.68,7.48,1.83,1.51,1.47,STONE)
        t.b(x,.68,8.31,2,1.67,.24,SNOW)
        if j%3==1:
            t.b(x,.18,3.26,1.16,1.38,6.5,ASHLAR)
            t.b(x,.18,6.34,1.45,1.6,.34,IVORY)
        elif j%3==2:
            t.b(x,-.06,4,.37,.17,1.91,SLIT)


def walls(t):
    curtain(t.at(0,-58,0,180),130)
    for side in (-1,1):
        curtain(t.at(side*65,0,0,-side*90),116)
        curtain(t.at(side*38,58),54)
        for y in (-55,55):
            tower(t.at(side*61,y,0,-90*side),8,15,'needle',(0,-90,90))
        tower(t.at(side*61,0,0,-90*side),7.75,18,'crown',(0,-90,90),True)
        tower(t.at(side*11,-55,0,180),6.5,13,'crown',(0,side*90))
    # South postern. Shuttered after the storm.
    gate = t.at(0,-57,0,180)
    gate.b(0,.38,5,15,1.18,10,FOOT,hard=True)
    gate.b(0,-.19,4.3,9,.63,8.6,SLIT)
    for j in range(14):
        x = (j-6.5)*.574
        gate.b(x,-.37,4.24,.557,.47,8.45,WOOD if j%4 else BEAM)
    for y in (1,3.1,5.8,7.98):
        gate.b(0,-.72,y,8.16,.26,.25,FOOT)
    for side in (-1,1):
        gate.b(side*2,-.82,4.27,3.34,.31,.42,BEAM)
        lamp(gate.at(side*5.39,-.49),3.1,lights=True,big=1.42)
    gate.b(0,-.14,10,16,2.68,.48,SNOW)
    arch(gate.at(0,-.54),9.62,6.39,10,.87,.67)
    # The cliff edge below the car tracks.
    t.b(0,58.3,.56,22,.64,1.12,FOOT,hard=True)
    t.b(0,58.27,1.13,22,.74,.18,SNOW)
    for x in range(-10,11,2):
        t.b(x,58.11,.687,.39,.6,1.39,ORE)
        t.b(x,58.11,1.44,.48,.73,.14,SNOW)


def clock(t,r):
    """Storm clock. The brass sun is stuck just short of sunrise."""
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


def station(t):
    """North terminus. The suspended keep straddles the three active lines."""
    t.b(0,54,31,26,9,26,STONE)
    t.b(0,54,18.54,27,10.26,1.13,FOOT)
    t.b(0,54,19.36,27.1,10.4,.52,ASHLAR)
    t.b(0,54,19.69,27.5,10.56,.18,SNOW)
    t.b(0,54,44.4,26,10,1.01,ASHLAR)
    t.b(0,54,45,26.35,10.26,.26,SNOW)
    # A pair of deep pointed trusses stop short of the cable clearances.
    for y in (50,57):
        for s in (-1,1):
            t.stroke(12*s,9,8*s,15,y,1.33,1.4,ASHLAR)
            t.stroke(8*s,15,0,18.5,y,1.33,1.4,ASHLAR)
            t.stroke(12*s,7.4,8*s,13.41,y,.46,1.54,GOLD)
            t.stroke(8*s,13.41,0,16.94,y,.46,1.54,GOLD)
            t.b(8*s,y,16.45,.62,1.55,4.92,IVORY)
        t.b(0,y,17.39,2,1.73,2,GOLD,p=45)
    for i in range(-3,4):
        t.b(i*3,49.27,21.12,2.41,.58,2.2,FOOT)
        t.b(i*3,48.91,21.12,1.98,.21,1.55,LIT,g=.71)
        for dx in (-.37,.37):
            t.b(i*3+dx,48.78,21.12,.117,.14,1.73,BEAM)
    # The central pinnacle and radial star clock.
    clock(t.at(0,49.34,32.5),7.74)
    t.c(0,54,47.43,15,15,5.16,ASHLAR)
    for i in range(12):
        r = t.at(0,54,0,i*30).at(0,-7.29)
        r.b(0,0,47.41,1.94,.23,3.79,FOOT)
        r.b(0,-.13,47.41,1.1,.18,3.15,LIT,g=.92)
    spire(t.at(0,54,50),17,23)
    for i in (-1,1):
        t.b(i*11.25,49,32,1.78,2,27,ASHLAR)
        for z in (24,28,32,36,40):
            t.b(i*11.25,48.91,z,2.19,2.38,.4,IVORY)
        spire(t.at(i*11.25,49,45.5),4.18,9.18)
        for dx in (5,8,11):
            u = t.at(dx*i,49.5)
            u.stroke(0,46,(-8+dx)*.6*i,45.6+(12-dx)*1.35,0,.7,.87,IVORY)
        main = t.at(i*16.58,52.17)
        tower(main,11,34,'crown',(0,90,-90),True)
        pennant(main.at(0,-5.95,17.95),4.33,13.7,RED)
        for x in (-3.84,3.84):
            main.b(x,-5.62,11,.73,.82,22,ASHLAR)
            main.b(x,-5.78,9,.7,.29,6.2,SLIT)
            lamp(main.at(x,-6.06),3.43,lights=(x*i<0),big=1.92)
        wing = t.at(i*25.46,54.2)
        tower(wing,7.32,26,'needle',(0,90*i),True)
        pennant(wing.at(0,-4.05,12.1),2.7,8.58,TEAL)
        wing.b(0,-4.12,1.03,7.24,.8,2.06,FOOT,hard=True)
        wing.b(0,-4.14,2.11,7.71,1.02,.24,SNOW)
        for x in (-2.63,2.63):
            wing.b(x,-3.88,13.8,1.2,1.64,27.6,IVORY)
            spire(wing.at(x,-3.88,27.8),1.68,4.1)
        # Side galleries, high enough to frame the observatory and loading yard.
        side = t.at(40*i,51)
        side.b(0,3.65,6.35,23,7.3,12.7,STONE,hard=True)
        side.b(0,3.65,12.62,23.25,7.46,.71,FOOT)
        side.b(0,3.65,13.11,23.55,7.72,.29,SNOW)
        side.b(0,-.15,1.05,23,.44,2.1,FOOT)
        side.b(0,-.15,2.29,23,.63,.29,ASHLAR)
        for x in range(-9,10,3):
            lancet(side.at(x,0,4.7),1.58,5.86,x%2==0,True)
            side.b(x,1,13.62,1.65,1.8,1.22,FOOT)
            side.b(x,1,14.33,1.87,2,.23,SNOW)
        tower(t.at(53*i,54),6.65,18,'needle',(0,))


def build(s):
    t = Bay(s)
    ground(t)
    horizon(t)
    walls(t)
    station(t)
    village(t)


def crate(t,w=1.21,seal=None,hard=True):
    t.b(0,0,w*.476,w,w,w*.952,WOOD,hard=hard)
    for z in (.09,.862):
        t.b(0,0,z*w,w*1.04,w*1.04,.09*w,PINE)
    for x in (-.457,.457):
        t.b(x*w,0,.48*w,.108*w,w*1.04,.92*w,BEAM)
    t.stroke(-.39*w,.18*w,.39*w,.79*w,-.51*w,w*.13,.065*w,PINE)
    t.b(0,0,.977*w,w*1.019,w*1.019,.08*w,SNOW)
    if seal:
        t.b(0,-.548*w,.51*w,.42*w,.07*w,.42*w,seal,p=45)
        t.b(0,-.591*w,.51*w,.22*w,.04*w,.22*w,GOLD,p=45)


def keg(t,h=1.3):
    t.c(0,0,h*.472,.698*h,.698*h,.944*h,WOOD)
    t.b(0,0,h*.443,.548*h,.548*h,.886*h,BEAM,hard=True)
    for z in (.124,.252,.784,.907):
        t.c(0,0,h*z,.735*h,.735*h,h*.058,FOOT)
    t.c(0,0,.972*h,.71*h,.71*h,h*.055,SNOW)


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
    t.b(0,.56,3.955,6.08,2.3,.15,SNOW,r=13)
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
    """Relief sled with projecting runners and two braces."""
    t.b(0,0,.62,2.15,3.77,.42,WOOD,hard=True)
    for side in (-1,1):
        t.b(side*.89,0,.26,.16,4.11,.33,BEAM)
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


def village(t):
    """South ward. Players begin between the hostels looking up the causeway."""
    for side,col in ((-1,RED),(1,TEAL)):
        cottage(t.at(22*side,-42,0,180),14,11,7.28,col)
        cottage(t.at(36*side,-43,0,180),10,10,5.3,col,door=False)
        cottage(t.at(52*side,-39,0,180-14*side),12,9,6.64,col)
        lamp(t.at(24*side,-41.68),1.64,lights=True,big=1.25)
        # Two gate towers frame the long open avenue to the cable station.
        f = t.at(10.37*side,-39,0,-90*side)
        tower(f,6.71,10.12,'needle',(0,-90,90))
        g = f.at(0,-3.68)
        pennant(g.at(0,0,6.69),2.12,4.68,col)
        for x in (-2.31,2.31):
            g.b(x,-.22,1.24,.86,.81,2.48,ASHLAR,hard=True)
            g.b(x,-.22,2.52,1,.96,.27,FOOT)
            lamp(g.at(x,-.22),2.66,lights=x*side<0,big=1.24)
        # Snow-covered inns and relief stalls, aligned with the shelter path.
        market(t.at(side*14.65,-28.66,0,-side*32),col,1 if side<0 else 2)
        market(t.at(side*26.21,-39.8,0,180),col,0 if side<0 else 1)
        cottage(t.at(44*side,-31,0,-side*12),9.7,7,5.61,col)
        handcart(t.at(19.63*side,-38.75,0,56*side),col)
        crate(t.at(22.21*side,-37.92),1.12,col)
        keg(t.at(18.04*side,-29.56))
        keg(t.at(17.53*side,-30.81),1.19)
        # The braziers let travellers orient themselves even in heavy snow.
        firebox(t.at(5.96*side,-29.82),1.62)
        lamppost(t.at(side*6.12,-21.32,0,0 if side>0 else 180),col,True)
        lamppost(t.at(side*35.65,-33.77,0,-side*90),col)
        lamppost(t.at(side*12.42,-47.42,0,180),col)
    handcart(t.at(-9.53,-32.34,0,-27),RED)
    crate(t.at(-7.59,-31.83,0,19),1.06,TEAL)
    crate(t.at(9.42,-32.73,0,-15),1.46,TEAL)
    keg(t.at(10.98,-33))
