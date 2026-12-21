"""Instanced spring plantings for Vespera. Shared by both game builds.

Mesh space is right-handed, with Z up. The gardener chooses a deterministic
azimuth, width and pigmentation from a tree's planting site. No two-sided
material or alpha test is needed. Collision belongs to the stonework and
trunk cores in castle.py.
"""
from math import cos, sin, sqrt, tau, pi, degrees
from random import Random

PHI = pi*(3-sqrt(5))
UP = (0, 0, 1)


def _random(x, y, z):
    return Random(911*round(141*x) + 233*round(571*y) + round(103*z))


def _add(p, q, a=1):
    return p[0]+a*q[0], p[1]+a*q[1], p[2]+a*q[2]


def _cross(p, q):
    return p[1]*q[2]-p[2]*q[1], p[2]*q[0]-p[0]*q[2], p[0]*q[1]-p[1]*q[0]


def _scale(p, a):
    return p[0]*a, p[1]*a, p[2]*a


def _unit(v):
    return _scale(v, 1/sqrt(sum(x*x for x in v)))


def _rad(a, r=1, z=0):
    return r*cos(a), r*sin(a), z


def _shade(rgb, k):
    return '#%02x%02x%02x' % tuple(min(255, max(0, round(v*k))) for v in rgb)


class _Plant:
    def __init__(self, seed):
        self.random = Random(seed)
        self.pos, self.rgb, self.normal, self.faces = [], [], [], []

    def v(self, p, n, rgb):
        self.pos.append(p)
        self.normal.append(n)
        self.rgb.append(rgb)
        return len(self.pos)-1

    def bridge(self, a, b):
        for i in range(len(a)):
            j = (i+1) % len(a)
            self.faces.extend([(a[i],a[j],b[i]), (a[j],b[j],b[i])])

    def limb(self, path, radii, n, bark=(119,87,62)):
        """Elliptic tube. Transport one axis as the limb bends, keeping the
        grain continuous through each fork. A shallow flute receives shade."""
        rng = self.random
        ridges = [rng.uniform(.81,1.12) for _ in range(n)]
        previous = None
        axis = (0,1,0)
        for j, (p, radius) in enumerate(zip(path, radii)):
            forward = _unit(_add(path[min(j+1,len(path)-1)],path[max(0,j-1)],-1))
            right = _unit(_cross(axis,forward))
            axis = _unit(_cross(forward,right))
            ring = []
            for k, groove in enumerate(ridges):
                a = k*tau/n + j*.078
                normal = _add(_scale(right,cos(a)),axis,sin(a))
                here = _add(p,normal,radius*groove*rng.uniform(.94,1.05))
                shade = groove**1.9 * rng.uniform(.9,1.1) * (.8+.2*j/(len(path)-1))
                ring.append(self.v(here,_add(normal,forward,.11),_shade(bark,shade)))
            if previous:
                self.bridge(previous,ring)
            previous = ring

    def blade(self, p, q, axis, normal, rgb, width, exposure=1):
        """A folded, narrow leaf. The upper and silvery lower epidermis have
        distinct normals and colours, including on the reverse winding."""
        mid = _add(_add(_scale(p,.54),q,.46),normal,width*.44)
        points = [p, _add(mid,axis,width), q, _add(mid,axis,-width)]
        cross = _cross(axis,_add(q,p,-1))
        if sum(x*y for x,y in zip(cross,normal)) < 0:
            points[1],points[3] = points[3],points[1]
        for side in (1,-1):
            c = exposure * (1 if side==1 else 1.07)
            n = _add(_scale(normal,side),UP,.38)
            ids = [self.v(v,_add(n,axis,b),_shade(rgb,c*f))
                   for v,b,f in zip(points,[0,.32,0,-.32],[.64,.97,1.13,.86])]
            a,b,c,d = ids[::side]
            self.faces.extend([(a,b,c),(a,c,d)])

    def clump(self, p, size, color, spokes=7):
        """Small lobed pad of shadow inside a spray, behind individual leaves."""
        rng = self.random
        rings = []
        for f, r in [(-.97,.13),(-.5,.87),(.17,1),(.78,.66),(.96,.14)]:
            ring = []
            for i in range(spokes):
                a = tau*i/spokes+rng.uniform(-.113,.113)
                n = _rad(a,r*rng.uniform(.69,1.18),f+rng.uniform(-.16,.16))
                v = _add(p,tuple(c*k for c,k in zip(n,size)))
                shade = (.79+.21*f)*rng.uniform(.73,1.18)
                ring.append(self.v(v,n,_shade(color,shade)))
            if rings:
                self.bridge(rings[-1],ring)
            rings.append(ring)
        for ring in [rings[0][::-1],rings[-1]]:
            self.faces.extend((ring[0],i,j) for i,j in zip(ring[1:],ring[2:]))

    def flower(self, p, normal, radius, color):
        """Five cupped petals around a pollen-coloured centre."""
        n = _unit(normal)
        right = _unit(_cross(n,(0,-1,0)))
        up = _cross(n,right)
        center = self.v(p,n,'#ffbd46')
        for i in range(5):
            a = tau*i/5
            row = []
            for da,r,h,k in [(-.645,.73,.26,.83),(-.17,1.1,.45,1.2),
                             (.17,1.09,.44,1.15),(.645,.74,.27,.9)]:
                ray = _add(_scale(right,cos(a+da)),up,sin(a+da))
                point = _add(_add(p,ray,r*radius),n,h*radius)
                row.append(self.v(point,_add(n,ray,-.41),_shade(color,k)))
            self.faces.extend((center,i,j) for i,j in zip(row,row[1:]))


def _form(s, name, builder, *args):
    if 'm:'+name not in s.meshes:
        mesh = _Plant(707)
        builder(mesh,*args)
        s.define(name,mesh.pos,mesh.faces,mesh.rgb,mesh.normal)
    return name


def _cypress_trunk(m):
    m.limb([(0,0,-.002),(.0005,0,.036),(-.0009,.001,.122),(.002,.001,.29)],
           [.041,.038,.034,.016],10,(116,85,64))
    for j in range(7):
        a = j*PHI
        m.limb([(0,0,.111+j*.006),_rad(a,.046,.143+j*.005),
                _rad(a,.057,.209+j*.006)], [.009,.006,.002],4)


def _cypress_crown(m, far):
    # Italian cypress. Low skirts, a tapering leader and slightly wind-combed
    # lateral sprays. Keep the trunks clear at eye height on the paths.
    rng = m.random
    m.random.seed(401 if far else 359)
    def surface(h, a, depth=1):
        shoulder = max(0,sin(pi*h**.648))**.51
        radius = (.0018+.075*shoulder) * (1+.09*sin(4*a+9*h)+.08*cos(3*a-7*h))
        x,y,_ = _rad(a,depth*radius)
        return x+.017*h*h-.006*sin(h*6), y+.006*sin(h*11), .132+.861*h
    steps, n = (10,10) if far else (17,15)
    previous = None
    for j in range(steps+1):
        ring = []
        for k in range(n):
            h = (j+(0 if j in (0,steps) else rng.uniform(-.32,.32)))/steps
            a = k*tau/n + .12*sin(4*h)+rng.uniform(-.1,.1)
            p = surface(h,a,rng.uniform(.75,1.12))
            norm = _rad(a,1,-.83 if h<.04 else .21+h*.52)
            green = (.72+.35*h)*rng.uniform(.77,1.22)
            ring.append(m.v(p,norm,_shade((59,95,55),green)))
        if previous:
            m.bridge(previous,ring)
        previous = ring
    # Each vertical spray is one contiguous fan of needles with forked tips.
    # A single outward face suffices as the inner surface meets the core.
    for j in range(95 if far else 357):
        h = rng.uniform(.009,.949)
        a = j*PHI+rng.uniform(-.23,.23)
        vigor = (.81+.32*sin(h*pi)-.32*h)*rng.uniform(.74,1.15)
        length = vigor*rng.uniform(.044,.126)
        width = vigor*rng.uniform(.009,.021)
        center = surface(h,a,rng.uniform(.91,1.19))
        direction = _rad(a,1,.36)
        left = _rad(a+pi*.5)
        base = _add(_add(center,UP,-length*.39),direction,-width*1.5)
        shade = (.82+.29*h)*rng.uniform(.78,1.17)
        col = rng.choice([(56,97,62),(65,107,63),(91,122,57),(66,98,48),(74,112,72)])
        start = m.v(base,direction,_shade(col,.45*shade))
        prior = None
        for u,v in [(1,.14),(.62,.47),(.36,.29),(-.11,.76),(-.45,.24),(-.86,.51),(-1,.07)]:
            p = _add(_add(center,left,u*width),UP,v*length)
            p = _add(p,direction,width*(.59-abs(u)*.38))
            tip = m.v(p,_add(direction,left,u*.68),_shade(col,shade*(.91+.37*v)))
            if prior is not None:
                m.faces.append((start,prior,tip))
            prior = tip


def cypress(s,x,y,h,z=0):
    rng = _random(x,y,z)
    a = rng.uniform(0,360)
    far = z>4 or abs(x)>56 or y>48 or y<-117
    trunk = _form(s,'timber_bark_cipresso',_cypress_trunk)
    crown = _form(s,'leaf_cipresso'+('_far' if far else ''),_cypress_crown,far)
    s.mesh(trunk,x,y,z,h,h,h,yaw=a)
    col = rng.choice(['#ffffff','#f0f3ff','#ecf7ed','#fff4fb','#f9ffe8'])
    s.mesh(crown,x,y,z,h*rng.uniform(.91,1.14),h*rng.uniform(.95,1.09),h,col,yaw=a)


def _tree(m, blooming):
    """Return attachment points from the same deterministic skeleton used
    to build the woody part. Heights in metres at a nominal 4.6 m crown."""
    rng = Random(724 if blooming else 651)
    bark = (122,79,67) if blooming else (141,118,92)
    trunk = [(0,0,-.018),(.003,.005,.25),(-.01,.015,.81),(.063,-.008,1.19),
             (.115,-.04,1.54),(.035,.035,1.886),(-.057,.086,2.14)]
    if m:
        m.limb(trunk,[.43,.34,.305,.266,.224,.21,.182],15,bark)
        for j in range(6):
            a = PHI*j
            m.limb([_rad(a,.59,.014),_rad(a,.316,.176),_rad(a-.22,.248,.37),
                    _rad(a-.25,.173,.77)], [.048,.117,.094,.046],5,bark)
    twigs = []
    for j in range(6):
        a=j*PHI+.27*rng.random()
        r=rng.uniform(1.11,1.54) if j<4 else rng.uniform(.57,.87)
        z=rng.uniform(2.87,3.35) if j<4 else rng.uniform(3.72,3.91)
        hinge = _rad(a+.26,.396,2.296)
        shoulder = _rad(a-.213,r*.57,z*.72+.314)
        fork = _rad(a,r*.81,z-.156)
        if m:
            m.limb([trunk[-2 if j%2 else -1],hinge,shoulder,fork],
                   [.142,.118,.091,.064],7,bark)
        for sign in (-1,1):
            b = a+sign*rng.uniform(.243,.491)
            stop = _rad(b,r*rng.uniform(.92,1.22),z+rng.uniform(-.094,.11))
            elbow = _add(fork,_rad(b+sign*.69,.307,.082))
            q = _add(stop,_rad(b,.187,.332))
            if m:
                m.limb([fork,elbow,stop,q],[.061,.041,.029,.009],5,bark)
                lateral=_add(elbow,_rad(b+sign*1.22,.435,.22))
                m.limb([elbow,lateral],[.028,.007],4,bark)
            twigs.append((stop,b))
    return twigs


def _crown(m, blooming):
    # The underside is made of several small pads connected by twigs.
    # Irregular sprays across those pads give soft, interrupted silhouettes.
    rng = m.random
    rng.seed(885 if blooming else 616)
    base = (81,114,51) if blooming else (82,109,65)
    for i in range(3):
        p = _rad(i*tau/3,.238,.028+i*.064)
        m.clump(p,(.491,.447,.39),base,6)
    palette = ([(122,158,58),(107,139,61),(146,160,72),(96,136,61)] if blooming else
               [(116,151,89),(94,133,83),(136,162,109),(91,119,71),(154,167,114)])
    count = 78 if blooming else 112
    for i in range(count):
        a = PHI*i
        h = rng.uniform(-.77,.99)
        radius = rng.uniform(.444,.718) * sqrt(1-h*h)
        start = _rad(a,radius*.89,.103+h*.458)
        tilt = rng.uniform(-.164,.232)+h*.139
        end = _add(start,_rad(a+rng.uniform(-.45,.45),rng.uniform(.146,.364),tilt))
        n = _rad(a,.746,h+.241)
        m.blade(start,end,_rad(a+pi*.5),n,rng.choice(palette),rng.uniform(.042,.089),.81+.24*h)
    if blooming:
        for i in range(16):
            a = i*PHI
            h = rng.uniform(-.29,.96)
            center = _rad(a,rng.uniform(.646,.791)*sqrt(1-h*h),.12+h*.552)
            n = _rad(a,1,h+.19)
            m.flower(center,n,rng.uniform(.064,.113),rng.choice([(250,177,154),(255,227,203),(255,241,220)]))


def _orchard(s,x,y,h,z,blooming):
    scale = h/4.6
    rng = _random(x,y,z)
    a = rng.uniform(0,tau)
    species = 'mandorlo' if blooming else 'olivo'
    stem = _form(s,'timber_bark_'+species,_tree,blooming)
    leaves = _form(s,'leaf_'+species,_crown,blooming)
    s.mesh(stem,x,y,z,scale,scale,scale,yaw=degrees(a))
    for (u,v,w),b in _tree(None,blooming):
        root = (x+scale*(u*cos(a)-v*sin(a)),y+scale*(u*sin(a)+v*cos(a)),z+scale*w)
        pigment = rng.choice(['#f8faff','#fff6e1','#ffffff','#f7ffed','#ecfaf7'])
        s.mesh(leaves,*root,scale*rng.uniform(.939,1.216),scale*rng.uniform(.96,1.23),
               scale*rng.uniform(.885,1.177),pigment,yaw=degrees(a+b),pitch=rng.uniform(-19,9))


def olive(s,x,y,h,z=0):
    _orchard(s,x,y,h,z,False)


def blossom(s,x,y,h,z=0):
    _orchard(s,x,y,h,z,True)


def _bush(m):
    rng=m.random
    for i in range(3):
        m.clump(_rad(tau*i/3,.146,.026),(.231,.201,.198),(73,116,42),5)
    for i in range(101):
        a = i*PHI
        h = rng.uniform(-.86,.98)
        z = .051+h*.18
        dr = sqrt(1-h*h)
        point = _rad(a,rng.uniform(.191,.31)*dr,z)
        tip = _add(point,_rad(a+rng.uniform(-.383,.383),rng.uniform(.132,.257)*dr,
                             h*.14+rng.uniform(-.07,.207)))
        rgb = rng.choice([(74,127,54),(105,146,49),(96,139,61),(80,119,55),(128,158,77)])
        m.blade(point,tip,_rad(a+.5*pi),_rad(a,dr,h+.11),rgb,rng.uniform(.036,.074),.87+h*.249)


def _geranium(m):
    rng=m.random
    for i in range(7):
        a = i*PHI
        pt = _rad(a,rng.uniform(.117,.346),rng.uniform(.256,.446))
        m.limb([_rad(a,.094,.091),pt],[.012,.007],3,(79,120,49))
        for j in range(2):
            b = a+(-.796 if j==0 else .796)
            tip = _add(pt,_rad(b,.054,.014))
            m.flower(tip,_rad(b,.78,.73),rng.uniform(.044,.061),
                     (255,97,86) if j else (239,52,79))


def foliage(s,x,y,z,w,d,h,a=0,flowers=False):
    rng = _random(x,y,z)
    bush = _form(s,'leaf_planter',_bush)
    col = rng.choice(['#f6ffeb','#e8f1fb','#ffeedb','#ffffff'])
    s.mesh(bush,x,y,z,w,d,h,col,yaw=a)
    if flowers:
        bloom = _form(s,'petal_geranium',_geranium)
        s.mesh(bloom,x,y,z,w,d,h,rng.choice(['#ffddcc','#fea0a1','#ffffff']),yaw=a)
