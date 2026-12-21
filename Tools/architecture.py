"""Shared Renaissance architecture kit for Vespera.

Dimensions in this module are normalized to support instancing. World-facing
masonry, plaster, pantiles and timber use the same surface maps as the city.
A single column, arch, canopy, urn or shrub is a single indexed mesh.
"""
from math import pi, sin, cos, sqrt, hypot, atan2, radians, degrees
from random import Random

TAU = 2*pi
WHITE = '#ffffff'
SHADE = '#c8bfb2'
RIM = '#e2d7c9'
DARK = '#ac9d8a'


class Form:
    """Indexed CCW surface builder. Lofted rings use a common direction."""
    def __init__(self):
        self.p=[]
        self.i=[]
        self.c=[]

    def vert(self, p, col=WHITE):
        self.p.append(p)
        self.c.append(col)
        return len(self.p)-1

    def loop(self, pts, col=WHITE):
        return [self.vert(p,col) for p in pts]

    def face(self, pts, col=WHITE):
        v=self.loop(pts,col)
        self.i.extend((v[0],v[i],v[i+1]) for i in range(1,len(v)-1))

    def join(self, a,b, closed=True, flip=False):
        if flip:
            a,b=b,a
        n=len(a)
        for i in range(n if closed else n-1):
            j=(i+1)%n
            self.i.extend(((a[i],a[j],b[j]),(a[i],b[j],b[i])))

    def loft(self, rings, closed=True, flip=False):
        for a,b in zip(rings,rings[1:]):
            self.join(a,b,closed,flip)

    def lathe(self, profile, n=16, cap=True, offset=(0,0,0), ripple=0):
        x,y,z=offset
        rings=[]
        for radius,h,*col in profile:
            ring=[]
            for i in range(n):
                a=i*TAU/n
                r=radius*(1+ripple*cos(a*(n//4)))
                ring.append((x+r*cos(a),y+r*sin(a),z+h))
            rings.append(self.loop(ring,*col))
        self.loft(rings)
        if cap:
            for ring in (rings[0][::-1],rings[-1]):
                if not ripple:
                    self.face([self.p[i] for i in ring])
                else:
                    # A radial fan is valid even when the flutes make the rim
                    # slightly concave in plan.
                    ids=self.loop([self.p[i] for i in ring])
                    center=self.vert((x,y,self.p[ring[0]][2]))
                    for i,v in enumerate(ids):
                        self.i.append((center,v,ids[(i+1)%n]))

    def branch(self, start, end, r, q, col, n=5):
        x,y,z=(e-s for e,s in zip(end,start))
        angle=atan2(y,x)
        tilt=atan2(hypot(x,y),z)
        a,b=cos(angle),sin(angle)
        ct,st=cos(tilt),sin(tilt)
        rings=[]
        for (cx,cy,cz),radius in ((start,r),(end,q)):
            ring=[]
            for j in range(n):
                u,v=radius*cos(j*TAU/n),radius*sin(j*TAU/n)
                ring.append((cx+a*ct*u-b*v,cy+b*ct*u+a*v,cz-st*u))
            rings.append(self.loop(ring,col))
        self.loft(rings)


def place(t,key,make,x,y,z,w,d,h,col,a=0,p=0,r=0):
    """Define each form once per scene and transform its instances in place."""
    seen=getattr(t.s,'_architecture',None)
    if seen is None:
        seen=set()
        t.s._architecture=seen
    if key not in seen:
        shape=Form()
        make(shape)
        t.s.define(key,shape.p,shape.i,shape.c if any(c!=WHITE for c in shape.c) else None)
        seen.add(key)
    t.s.mesh(key,*t.p(x,y,z),w,d,h,'#'+col,yaw=t.a+a,pitch=p,roll=r)


def _cornice(f):
    # Stepped return at the corner, with an ovolo moulding just below the lip.
    section=[(.461,0,SHADE),(.478,.062,WHITE),(.478,.14,WHITE),
             (.463,.161,SHADE),(.466,.28,RIM),(.479,.454,WHITE),
             (.492,.571,WHITE),(.492,.642,WHITE),(.482,.69,SHADE),
             (.482,.762,RIM),(.5,.786,WHITE),(.5,.936,WHITE),
             (.497,1,RIM)]
    rings=[]
    for w,z,col in section:
        pts=[]
        for i in range(4):
            a=i*pi/2
            for x,y in ((.96*w,-w),(w,-.96*w)):
                pts.append((x*cos(a)-y*sin(a),x*sin(a)+y*cos(a),z))
        rings.append(f.loop(pts,col))
    f.loft(rings)
    for ring in (rings[0][::-1],rings[-1]):
        f.face([f.p[i] for i in ring])


def cornice(t,z,w,d,h,col='e8d5b1'):
    place(t,'stone_cornice',_cornice,0,0,z,w,d,h,col)


def _shaft(f):
    # Slight entasis. Fine shallow flutes, not a cylinder with a flat cap.
    profile=((.49,0,SHADE),(.49,.026,RIM),(.464,.034,WHITE),(.456,.082,WHITE),
             (.47,.171,WHITE),(.462,.326,WHITE),(.439,.566,WHITE),(.387,.946,WHITE),
             (.384,.975,RIM),(.43,.991,WHITE),(.437,1,SHADE))
    f.lathe(profile,24,ripple=.032)


def _capital(f):
    f.lathe([(.538,0,RIM),(.586,.033,WHITE),(.594,.083,WHITE),(.56,.12,SHADE),
             (.552,.25,RIM),(.563,.349,WHITE),(.606,.442,WHITE),(.689,.499,RIM),
             (.73,.568,WHITE),(.771,.708,WHITE),(.792,.787,WHITE),(.78,.852,SHADE),
             (.83,.86,RIM),(.855,.892,WHITE),(.855,.949,WHITE),(.821,.997,WHITE)],12)


def column(t,h,w,hard):
    # The collision core is concealed inside the profiled stone base.
    t.b(0,0,.196*w,1.27*w,1.27*w,.392*w,'c1a887',hard=hard)
    cornice(t,.279*w,1.36*w,1.36*w,.235*w)
    place(t,'stone_torus',lambda f:f.lathe([
        (.66,0,SHADE),(.683,.081),(.694,.18),(.68,.315),(.634,.39),
        (.54,.444,SHADE),(.504,.53),(.492,.61),(.566,.68),(.589,.774),
        (.577,.881),(.508,.941),(.49,1)],12),
        0,0,.47*w,w,w,.448*w,'e8d5b1')
    length=max(.17,h-1.661*w)
    place(t,'stone_fluted',_shaft,0,0,.86*w,w,w,length,'faefd5')
    place(t,'stone_ionic',_capital,0,0,h-.826*w,w*.865,w*.865,.738*w,'e8d5b1')
    cornice(t,h-.164*w,1.56*w,1.56*w,.259*w,'faefd5')


def _arch(f,thin,filled):
    """One semicircular vault. Front and back are pierced by the opening."""
    # Section goes around the soffit, through the front moulding, then back
    # over the archivolt. The ellipse begins at x=-1 and ends at +1.
    k=.072 if thin else .159
    n=16 if filled else 10
    curve=[(-cos(i*pi/n),sin(i*pi/n)) for i in range(n+1)]
    def ring(radius,y,col=WHITE):
        return f.loop([(x*radius,y,z*radius) for x,z in curve],col)
    f.join(ring(1-k,.429,SHADE),ring(1-k,-.429,SHADE),False)
    for side in (-1,1):
        profile=[(1-k,.429,SHADE),(1-.869*k,.518,RIM),
                 (1-.715*k,.528,WHITE),(1-.679*k,.466,SHADE),
                 (1-.556*k,.442,RIM),(1+.488*k,.442,WHITE),
                 (1+.56*k,.503,RIM),(1+.674*k,.554,WHITE),
                 (1+.901*k,.554,WHITE),(1+k,.495,RIM),(1+k,.383,SHADE)]
        for lower,upper in ((0,1),(1,2),(2,3),(3,5),(5,7),(7,8),(8,10)):
            part=profile[lower:upper+1]
            f.loft([ring(r,side*y,c) for r,y,c in part],False,side>0)
        if filled:
            outer=ring(1-k,.366*side,RIM)
            top=f.loop([(x*(1-k),side*.366,1.141) for x,z in curve],WHITE)
            f.join(outer,top,False,side>0)
            for j in (-1,1):
                pts=[(j*(1-k),side*.366,0),(j*1.012,side*.366,0),
                     (j*1.012,side*.366,1.141),(j*(1-k),side*.366,1.141)]
                f.face(pts if j*side<0 else pts[::-1],RIM)
        # Thin joints between voussoirs, beveled central keystone.
        step=2 if filled else 4
        for j in range(1,n,step):
            a=pi*j/n
            def v(off,rad,y):
                return (-cos(a+off)*rad,side*y,sin(a+off)*rad)
            if j==n//2:
                pts=[v(-.045,1-k*1.32,.599),v(.045,1-k*1.32,.599),
                     v(.081,1+k*1.31,.599),v(-.081,1+k*1.31,.599)]
                f.face(pts if side<0 else pts[::-1],WHITE)
                lower=[(x,side*.389,z) for x,y,z in pts]
                f.join(f.loop(lower,RIM),f.loop(pts,WHITE),True,side>0)
            else:
                pts=[v(-.004,1-k*.606,.444),v(.004,1-k*.606,.444),
                     v(.006,1+k*.442,.444),v(-.006,1+k*.442,.444)]
                f.face(pts if side<0 else pts[::-1],DARK)
    f.join(ring(1+k,-.383,RIM),ring(1+k,.383,RIM),False)


def arcade(t,w,spring,crown,depth,strip,col,filled=False):
    thin=strip/w<.094
    place(t,'stone_arch'+str(int(thin))+str(int(filled)),
          lambda f:_arch(f,thin,filled),0,0,spring,w*.5,depth,crown-spring,col)


def _roof(f):
    # Four true slopes. The ridge remains straight even on a very long house.
    a,b,c,d=(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)
    i,j=(-.219,0,1),(.219,0,1)
    f.face([a,b,j,i])
    f.face([b,c,j])
    f.face([c,d,i,j])
    f.face([d,a,i])
    lower=[(x,y,-.071) for x,y,z in (a,b,c,d)]
    f.join(f.loop(lower,SHADE),f.loop((a,b,c,d),RIM))
    f.face(lower[::-1],DARK)
    for start,end in ((a,i),(b,j),(c,j),(d,i),(i,j)):
        x,y,z=start
        X,Y,Z=end
        dx,dy=X-x,Y-y
        norm=hypot(dx,dy)
        rings=[]
        for u,v,h in (start,end):
            pts=[]
            for k in range(7):
                lateral=.0121*cos(k*pi/6)/norm
                pts.append((u-lateral*dy,v+lateral*dx,h+.097*sin(k*pi/6)+.008))
            rings.append(f.loop(pts))
        f.loft(rings,False)
    # A scalloped pantile fascia above the closed soffit.
    for side in (-1,1):
        for j in range(18):
            pts=[]
            for k in range(5):
                a=k*pi/4
                pts.append(((j+.5+.499*cos(a))/18-.5,side*.51,.062*sin(a)-.012))
            f.face(pts if side<0 else pts[::-1],SHADE)
            back=[(x,side*.451,z+.118) for x,y,z in pts]
            f.join(f.loop(pts),f.loop(back),False,side<0)


def roof(t,w,d,h):
    short=min(w,d)
    rise=short*.214
    angle=0 if w>=d else 90
    place(t,'roof_terracotta',_roof,0,0,h+.087,max(w,d)+1.24,short+1.24,rise,'ba5535',angle)
    cornice(t,h-.47,w+.927,d+.927,.537)


def _cupola(f):
    f.lathe([(.504,0,SHADE),(.504,.011,RIM),(.491,.026,WHITE),(.483,.038),
             (.469,.094),(.446,.153),(.42,.221),(.379,.294),
             (.325,.364),(.269,.423),(.207,.476),(.13,.531),(.072,.562)],48,
             ripple=.017)


def _rib(f):
    # A moulded limestone rib laid down a meridian of the dome.
    rings=[]
    for r,z in ((.504,0),(.491,.026),(.483,.038),(.469,.094),(.446,.153),
                (.42,.221),(.379,.294),(.325,.364),(.269,.423),(.207,.476),(.13,.531)):
        radius=r*1.012
        w=.012 if r>.26 else .008
        points=[]
        for x,y in ((-.85,-.83),(-1,.6),(-.55,1),(.55,1),(1,.6),(.85,-.83)):
            points.append((x*w,-radius-w*y,z+w*y*z))
        rings.append(f.loop(points))
    f.loft(rings)


def cupola(t,d,lantern,roof):
    place(t,'stone_rotunda',lambda f:f.lathe([
        (.521,0,SHADE),(.544,.031,RIM),(.544,.057),(.516,.073,RIM),
        (.497,.084),(.497,.213),(.529,.222),(.536,.236),(.531,.251,RIM)],
        48),0,0,0,d,d,d,'ead9b7')
    place(t,'roof_dome',_cupola,0,0,.248*d,d,d,d,roof)
    for i in range(12):
        u=t.at(0,0,0,i*30)
        u.b(0,-.492*d,.134*d,.068*d,.021*d,.106*d,'342d32')
        u.c(0,-.492*d,.184*d,.068*d,.021*d,.026*d,'342d32',r=90)
        u.c(0,-.492*d,.183*d,.068*d,.068*d,.021*d,'342d32',r=90)
        u.b(0,-.51*d,.137*d,.006*d,.016*d,.138*d,'c1a887')
        v=t.at(0,0,0,30*i+15)
        v.c(0,-.501*d,.148*d,.026*d,.026*d,.134*d,'e8d5b1')
        place(v,'stone_meridian',_rib,0,0,.248*d,d,d,d,'faefd5')
    if lantern:
        place(t,'stone_lantern',lambda f:f.lathe([
            (.156,.747,SHADE),(.156,.777),(.138,.79,RIM),(.142,.815),
            (.099,.837),(.092,.931),(.127,.943),(.129,.969),(.08,.978)
            ],24),0,0,0,d,d,d,'e8d5b1')
        for i in range(8):
            u=t.at(0,0,0,45*i)
            u.b(0,-.094*d,.884*d,.039*d,.013*d,.092*d,'342d32')
            u.c(0,-.094*d,.923*d,.039*d,.039*d,.013*d,'342d32',r=90)
        place(t,'roof_dome',_cupola,0,0,.976*d,.215*d,.215*d,.176*d,roof)
        t.e(0,0,1.084*d,.052*d,.052*d,.052*d,'dfad62')


def _pediment(f):
    # Relief tympanum, cornice and receding recessed triangular field.
    contours=[]
    for rim,y,shade in ((.0,.22,SHADE),(.0,-.22,RIM),(.053,-.29,WHITE),
                        (.097,-.29,WHITE),(.109,-.148,SHADE),(.136,-.149,WHITE),
                        (.146,-.18,RIM),(.157,-.18,RIM),(.17,-.08,SHADE)):
        k=.5-rim*.78
        contours.append(f.loop([(-k,y,rim),(k,y,rim),(0,y,1-rim*1.23)],shade))
    f.loft(contours)
    f.face([f.p[i] for i in contours[-1]],RIM)
    f.face([f.p[i] for i in contours[0][::-1]],SHADE)


def pediment(t,w,h,d,col='e8d5b1'):
    place(t,'stone_gable',_pediment,0,0,0,w,d,h,col)


def _valance(f):
    # Loose, bottom-scalloped linen with folds running down each stripe.
    def point(u,v):
        outer=.011*cos(TAU*u)+.01*sin(4*pi*u)
        shift=.068*sin(pi*v)
        return (u-.5, .5-v+outer,1-v-shift+.017*cos(3*pi*u))
    for back in (False,True):
        rings=[]
        for i in range(5):
            rings.append(f.loop([point(j/8,i/4) for j in range(9)],RIM if back else WHITE))
        f.loft(rings,False,not back)
        lower=[]
        for j in range(9):
            x,y,z=point(j/8,1)
            lower.append((x,y-.019,z-.144-.205*max(0,sin(j*pi/8))**.48))
        last=f.loop(lower,SHADE if back else WHITE)
        f.join(rings[-1],last,False,not back)
        f.join(last,f.loop([(x,y,z-.025) for x,y,z in lower],SHADE),False,not back)


def canopy(t,w,d,h,count,col):
    for i in range(count):
        place(t,'cloth_valance',_valance,(i+.5-count*.5)*w/count,0,0,
              w/count,d,h,col if i%2==0 else 'f8edcf')


def _urn(f):
    f.lathe([(.325,0,SHADE),(.34,.061),(.332,.116),(.279,.136,RIM),
             (.245,.186),(.215,.251),(.258,.3,SHADE),(.313,.345),
             (.403,.452),(.465,.578),(.469,.658),(.452,.697),
             (.417,.748,RIM),(.342,.79),(.34,.823),(.412,.875),
             (.47,.905),(.48,.944),(.46,.981),(.439,1,RIM),
             (.387,.994),(.385,.916,SHADE),(.28,.752,DARK)],14,False)
    f.lathe([(.34,.809),(.34,.813)],20)
    for side in (-1,1):
        tube=[]
        for i in range(9):
            u=i*pi/8
            cx=side*(.413+.141*sin(u))
            cz=.714+.142*cos(u)
            pts=[]
            for j in range(6):
                v=j*TAU/6
                r=.033*cos(v)
                pts.append((cx+side*r*sin(u),.033*sin(v),cz+r*cos(u)))
            tube.append(f.loop(pts))
        f.loft(tube,True,side>0)


def urn(t,size,col):
    place(t,'stone_urn',_urn,0,0,0,size,size,size,col)
    t.c(0,0,.895*size,.73*size,.73*size,.083*size,'563526')


def _baluster(f):
    f.lathe([(.59,0),(.59,.133),(.387,.176),(.383,.222),(.45,.262),
             (.49,.357),(.442,.415),(.22,.604),(.191,.748),(.248,.813),
             (.427,.849),(.517,.883),(.499,1)],8)


def balcony(t,w):
    t.b(0,-.553,-.18,w,1.198,.269,'c1a887')
    cornice(t.at(0,-.552),-.416,w*1.079,1.396,.244)
    for i in range(7):
        place(t,'stone_balaustrata',_baluster,(i-3)*w/7,-1.038,-.108,
              .2,.2,.991,'faefd5')
    for side in (-1,1):
        t.b(w*.479*side,-1.031,.381,.234,.23,1.079,'e8d5b1')
        t.b(w*.479*side,-.572,.89,.26,1.15,.169,'faefd5')
    t.b(0,-1.037,.89,w,.291,.169,'faefd5')


def _leafy(f,seed=1,flowers=False,count=50):
    """Broadleaf spray. Overlapping leaf fans break up the shrub silhouette."""
    rng=Random(seed)
    for k in range(3):
        f.lathe([(.11,-.163,'#183e20'),(.238,-.099,'#355529'),(.27,.041,'#507538'),
                 (.199,.164,'#628344'),(.042,.229,'#7b9a4a')],6,False,
                 (.15*cos(k*TAU/3),.15*sin(k*TAU/3),-.03))
    for i in range(count):
        a=rng.random()*TAU
        h=rng.uniform(-.63,.86)
        dr=sqrt(1-h*h)
        r=rng.uniform(.325,.521)
        x,y,z=.8*r*dr*cos(a),.8*r*dr*sin(a),h*.31
        u,v=.079*sin(a),-.079*cos(a)
        tip=(x+.146*cos(a)*dr,y+.146*sin(a)*dr,z+.13*h)
        col=rng.choice(('#839657','#71833d','#536e35','#809943','#9dae65'))
        if flowers and i%4==0:
            col=rng.choice(('#e85461','#febb5c','#ea6685','#dc324d'))
            tip=(tip[0],tip[1],tip[2]+.112)
        mid=(x,y,z+.054)
        pts=[(x-.114*cos(a),y-.114*sin(a),z),(x+u,y+v,z),tip,(x-u,y-v,z)]
        ids=f.loop(pts+[mid],col)
        for j in range(4):
            f.i.append((ids[j],ids[(j+1)%4],ids[4]))


def _olive(f):
    rng=Random(77)
    f.branch((0,0,0),(-.11,.07,.967),.215,.193,'#66472d',9)
    f.branch((-.11,.07,.95),(.062,0,1.91),.194,.163,'#674329',8)
    for i in range(7):
        a=i*2.4
        u,v=cos(a),sin(a)
        h=2.73+.46*sin(a*2.7)
        f.branch((.04,0,1.74),(.68*u,.68*v,h-.317),.114,.076,'#674926',6)
        for j in (-1,1):
            d=u+j*v*.341
            e=v-j*u*.341
            f.branch((.68*u,.68*v,h-.317),(d*1.35,e*1.35,h+.377),.078,.03,'#745132',5)
            f.lathe([(.25,-.33,'#35502c'),(.81,.13,'#4a6933'),(.776,.627,'#5b7735'),
                     (.6,.889,'#799442'),(.092,1.04,'#8ca958')],7,False,
                    (d*1.109,e*1.109,h+.159))
            for k in range(28):
                angle=rng.uniform(-1.91,1.91)+a
                q=rng.uniform(-.841,1.038)
                r=.84*sqrt(max(0,1-q*q*.81))
                x=d*1.109+r*cos(angle)
                y=e*1.109+r*sin(angle)
                z=h+.546+.681*q
                col=rng.choice(('#889e48','#7d923d','#638237','#608437','#5d7a35'))
                if q<0:
                    col=rng.choice(('#517438','#53733a','#344c28'))
                if k==0:
                    f.lathe([(.061,-.11,'#d88e1c'),(.105,0,'#e7a211'),(.055,.091,'#fbcf3a')],5,False,(x,y,z))
                va=.137*sin(angle)
                vb=-.137*cos(angle)
                center=((x+.092*cos(angle)),(y+.092*sin(angle)),z+.08)
                pts=[(x+va,y+vb,z-.129),(x+.18*cos(angle),y+.18*sin(angle),z+.02),
                     (x-va,y-vb,z+.061),(x-.064*cos(angle),y-.064*sin(angle),z+.147)]
                ids=f.loop(pts+[center],col)
                for m in range(4):
                    f.i.append((ids[m],ids[(m+1)%4],ids[4]))


def olive(t):
    place(t,'leaf_olive',_olive,0,0,0,1,1,1,'ffffff')
    for i in range(13):
        v=t.at(0,0,0,i*137.5)
        v.e(1.798,.155*sin(i),3.021+.541*sin(i*2.7),.184,.181,.197,'fbb22f')


def _cypress(f):
    rng=Random(113)
    points=[]
    for i in range(15):
        a=i/14
        z=.142+.859*a
        radius=.006+.09*(sin(pi*(a**.66))**.54)
        ring=[]
        for j in range(10):
            b=j*TAU/10
            r=radius*rng.uniform(.783,1.16)
            ring.append((r*cos(b)+.016*a**2,r*sin(b),z+rng.uniform(-.034,.034)*(1-a)))
        points.append(f.loop(ring,('#23492c','#315335','#365b34','#3c613d')[min(int(a*4),3)]))
    f.loft(points)
    for j in range(64):
        a=j*2.398
        h=rng.uniform(.051,.94)
        radius=.005+.088*(sin(pi*h**.66)**.54)
        r=radius*rng.uniform(.851,1.023)
        x=r*cos(a)+.016*h**2
        y=r*sin(a)
        z=.147+h*.86
        col=rng.choice(('#385c2a','#25452c','#487036','#345a2b','#2c5333'))
        dx,dy=-sin(a)*.018,cos(a)*.018
        pts=[(x+dx,y+dy,z-.039),(x-dx,y-dy,z-.04),(x*.798,y*.798,z+.038),
             (x*1.091,y*1.092,z)]
        ids=f.loop(pts,col)
        f.i.extend([(ids[1],ids[0],ids[3]),(ids[3],ids[0],ids[2]),(ids[1],ids[3],ids[2])])


def cypress(t,h):
    place(t,'leaf_cypress',_cypress,0,0,0,h,h,h,'ffffff',a=(t.x*28+t.y*17)%360)


def foliage(t,x,y,z,w,d,h,a=0,flowers=False):
    place(t,'leaf_spray'+str(int(flowers)),lambda f:_leafy(f,17,flowers,41),
          x,y,z,w,d,h,'ffffff',a=a)


def _ivy(f):
    rng=Random(640)
    for j in range(8):
        h=rng.uniform(.261,.991)
        x0=j/8-.433
        p=(x0,0,0)
        for i in range(10):
            x=x0+.053*sin(i*1.744+j)
            y=-.01-.082*sin(i*pi/10)*rng.uniform(.33,1)
            z=-i*h*.1
            col=rng.choice(('#7e9638','#415e29','#54732d','#9ba849','#617c34'))
            q=(x,y,z)
            if i%2==0:
                f.branch(p,q,.0072,.0048,'#54692b',3)
                p=q
            side=(-1)**i
            side2=rng.uniform(.058,.118)
            tip=(x+side*side2*.638,y-.026,z-.177)
            verts=[(x,y,z),(x+.071,y-.017,z-.037),tip,(x-.063,y-.018,z-.04)]
            f.face(verts[::-1],col)
            f.face(verts,col)


def ivy(t,w,h):
    place(t,'leaf_ivy',_ivy,0,0,0,w,.718,h,'ffffff')
