"""Portraits and dress for Vespera's human cast.

Vertices are authored at human scale in metres, +X forward and +Y left. A
loft follows the tailor's pattern from hem to collar. Sweeps along the body
supply tapered limbs, fingers, embroidery and locks of hair. Surface colours
are painted at the vertices so no shared texture atlas is required.
"""
from math import cos, exp, hypot, pi, radians, sin, sqrt, tau
from functools import lru_cache

IVORY = '#f9e6c6'
LINEN = '#e7d4b6'
GILT = '#e3ae55'
INK = '#201a25'
LEATHER = '#5f3225'
SOLE = '#362129'
JADE = '#199679'
WHITE = '#fff6e5'


def add(a,b):
    return (a[0]+b[0],a[1]+b[1],a[2]+b[2])


def sub(a,b):
    return (a[0]-b[0],a[1]-b[1],a[2]-b[2])


def mul(a,t):
    return (a[0]*t,a[1]*t,a[2]*t)


def mix(a,b,t):
    return add(mul(a,1-t),mul(b,t))


def cross(a,b):
    x,y,z=a
    i,j,k=b
    return (y*k-z*j,z*i-x*k,x*j-y*i)


def unit(a):
    return mul(a,1/(hypot(*a) or 1))


@lru_cache(None)
def rgb(color):
    return tuple(int(color[i:i+2],16) for i in (1,3,5)) if isinstance(color,str) else color


def tone(c,l):
    return mul(rgb(c),l)


def tint(c,d,l):
    return mix(rgb(c),rgb(d),l)


def bell(x):
    return exp(-x*x)


def bez(a,b,c,n):
    return [mix(mix(a,b,i/n),mix(b,c,i/n),i/n) for i in range(n+1)]


class Sculpture:
    def __init__(self,quality):
        self.q=quality
        self.points=[]
        self.colors=[]
        self.triangles=[]

    def point(self,p,c):
        index=len(self.points)
        self.points.append(p)
        self.colors.append(tuple(min(255,max(0,round(v))) for v in rgb(c)))
        return index

    def rows(self,rings,loop=True,caps=False):
        # Each cross section winds anticlockwise when seen from its tip.
        n=len(rings[0])
        for bottom,top in zip(rings,rings[1:]):
            for j in range(n if loop else n-1):
                k=(j+1)%n
                self.triangles.extend((bottom[j],bottom[k],top[k],bottom[j],top[k],top[j]))
        if caps:
            for j in range(1,n-1):
                self.triangles.extend((rings[0][0],rings[0][j+1],rings[0][j],
                                       rings[-1][0],rings[-1][j],rings[-1][j+1]))

    def loft(self,table,color,n=16,warp=None,caps=True):
        """Rings specified by height, depth and width radii, centre x/y. Optional
        warp alters silhouette and surface colour at each angular sample."""
        rings=[]
        for j,row in enumerate(table):
            z,rx,ry,x,y=(*row,0,0)[:5]
            ring=[]
            for i in range(n):
                a=i*tau/n
                p=(x+rx*cos(a),y+ry*sin(a),z)
                c=color
                if warp:
                    p,c=warp(p,a,j)
                ring.append(self.point(p,c))
            rings.append(ring)
        self.rows(rings,caps=caps)

    def sweep(self,path,widths,color,n=7,ratio=1,ref=(0,0,1),warp=None):
        rings=[]
        for j,p in enumerate(path):
            tangent=unit(sub(path[min(j+1,len(path)-1)],path[max(j-1,0)]))
            side=cross(ref,tangent)
            if hypot(*side)<.0001:
                side=cross((0,1,0),tangent)
            u=unit(side)
            v=cross(tangent,u)
            r=widths[j] if isinstance(widths,(list,tuple)) else widths
            ring=[]
            for k in range(n):
                a=tau*k/n
                vec=add(mul(u,r*cos(a)),mul(v,r*ratio*sin(a)))
                pos,c=add(p,vec),color
                if warp:
                    pos,c=warp(pos,a,j)
                ring.append(self.point(pos,c))
            rings.append(ring)
        self.rows(rings,caps=True)

    def gem(self,center,radii,color,n=8,m=5):
        x,y,z=center
        w,d,h=radii
        rings=[]
        for i in range(m):
            t=(i/(m-1)-.5)*pi*.945
            rings.append((z+h*sin(t),w*cos(t),d*cos(t),x,y))
        self.loft(rings,color,n)

    def pivot(self,first,centre,angle,tilt=0,scale=(1,1,1)):
        # Rotate a local part without baking the eventual actor transform.
        a=radians(angle)
        b=radians(tilt)
        for j in range(first,len(self.points)):
            x,y,z=sub(self.points[j],centre)
            x,y,z=x*scale[0],y*scale[1],z*scale[2]
            x,z=x*cos(b)+z*sin(b),z*cos(b)-x*sin(b)
            self.points[j]=add(centre,(x*cos(a)-y*sin(a),x*sin(a)+y*cos(a),z))


def portrait(m,who,skin,hair,accent):
    """A single surface crosses cheek, eyelid socket, bridge, nose and chin.
    Rows get denser around the nose and lips. The eye and mouth contours
    themselves reference the same underlying surface as the face."""
    q=m.q
    woman=who in (1,2,5,7,8,11)
    bearded=who in (3,4,9,12)
    age=who in (1,3,4,9,12)
    blush=tint(skin,'#d65246',.38)
    shade=tint(skin,'#633128',.42)
    jaw=(.934 if woman else 1.045)+(who%4-1.5)*.027
    # z, half width, cheek projection, back of skull
    profile=[
        (1.488,.021*jaw,.094,.047),(1.495,.036*jaw,.108,.009),
        (1.507,.05*jaw,.114,-.02),(1.521,.063*jaw,.109,-.04),
        (1.534,.068*jaw,.112,-.058),(1.542,.071*jaw,.114,-.066),
        (1.551,.074*jaw,.112,-.077),(1.561,.077*jaw,.11,-.086),
        (1.567,.079*jaw,.111,-.094),(1.574,.081,.114,-.101),
        (1.581,.083,.115,-.106),(1.593,.087,.111,-.111),
        (1.604,.088,.107,-.113),(1.614,.088,.104,-.115),
        (1.622,.087,.105,-.115),(1.631,.087,.108,-.114),
        (1.64,.087,.111,-.111),(1.65,.088,.112,-.107),
        (1.667,.089,.109,-.099),(1.692,.085,.102,-.09),
        (1.711,.077,.089,-.08),(1.732,.055,.064,-.061),
        (1.747,.03,.03,-.035),(1.751,.009,.011,-.011)]
    def face_x(y,z,section=None):
        if not section:
            k=next((i for i,t in enumerate(profile) if t[0]>=z),len(profile)-1)
            a,b=profile[k-1],profile[k]
            frac=(z-a[0])/(b[0]-a[0])
            section=(z,*mix(a[1:],b[1:],frac))
        _,w,front,back=section
        x=(front+back)*.5+(front-back)*.5*sqrt(max(0,1-(y/w)**2))
        cheek=bell((abs(y)-.047)/.026)*bell((z-1.588)/.027)
        orbit=bell((abs(y)-.036)/.019)*bell((z-1.619)/.016)
        bridge=bell(y/.011)*(.008*bell((z-1.628)/.02)+.022*bell((z-1.598)/.025))
        tip=bell(y/.012)*bell((z-1.577)/.011)*(.022 if woman else .028)
        wing=bell((abs(y)-.014)/.007)*bell((z-1.574)/.008)*.011
        chin=bell(y/.024)*bell((z-1.504)/.012)*.004
        return x+.009*cheek-.005*orbit+(bridge+tip+wing)*(.92+.065*(who%4))+chin

    # Concentrate angular samples in the front quarter of the skull.
    samples=(14,20,26)[q]
    backsteps=(6,8,10)[q]
    angles=[-pi/2+pi*(i/samples) for i in range(samples)]
    angles=[a*(.54+.46*abs(a)*2/pi) for a in angles]
    angles.extend(pi/2+pi*j/backsteps for j in range(backsteps))
    rows=[]
    for j,section in enumerate(profile):
        if q==0 and j in (1,3,5,7,10,12,14,16,19,21): continue
        if q==1 and j in (1,5,7,14,21): continue
        z,w,front,back=section
        points=[]
        for a in angles:
            y=sin(a)*w
            x=face_x(y,z,section) if cos(a)>.001 else (front+back+(front-back)*cos(a))*.5
            cheek=bell((abs(y)-.054)/.025)*bell((z-1.586)/.026)
            orbit=bell((abs(y)-.036)/.03)*bell((z-1.624)/.022)
            paint=tint(skin,blush,cheek+.6*bell(y/.018)*bell((z-1.573)/.015))
            nose=bell((abs(y)-.014)/.009)*bell((z-1.583)/.02)
            shadow=.93*orbit+.97*bell((z-1.489)/.02)+.64*nose
            shadow+=.59*bell((z-1.566)/.0065)*bell(y/.021)
            if age:
                shadow+=.24*bell((z-1.605)/.005)*bell((abs(y)-.039)/.018)
            paint=tint(paint,shade,min(1,shadow))
            paint=tone(paint,1+.119*bell(y/.008)*bell((z-1.602)/.029))
            if bearded:
                bottom=1.549-.023*bell(y/.032)+.045*bell((abs(y)-.078)/.015)
                paint=tint(paint,hair,max(0,min(1,(bottom-z)/.024)))
            points.append(m.point((x,y,z),paint))
        rows.append(points)
    m.rows(rows,caps=True)
    eye_color=('#506e6b','#4d392c','#748675','#563c2a','#374c43')[who%5]
    for sign in (-1,1):
        m.gem((.001,.087*sign,1.602),(.016,.012,.033),skin,7,4)
        if q:
            m.gem((.006,.095*sign,1.607),(.009,.005,.019),shade,6,4)
        if woman:
            m.gem((.01,.096*sign,1.57),(.007,.007,.011),GILT,7,4)
            if who in (1,5,7):
                m.gem((.01,.096*sign,1.554),(.006,.006,.013),IVORY,7,4)
        if q:
            m.gem((face_x(.009,1.569)+.001,.01*sign,1.569),(.004,.004,.0019),tone(shade,.55),6,3)
        # Almond eye, a dark rim around an iris and two small catchlights.
        y0=sign*.036
        z0=1.617+(sign*.0009 if who%2 else 0)
        half=.017 if woman else .016
        def eye(t,r):
            y=y0+half*t
            z=z0+.002*t*sign+(.0077 if r>0 else .0058)*r*(1-t*t)
            bulge=.0044*(1-t*t)*(1-r*r)
            return (face_x(y,z)+.0026+bulge,y,z)
        edge=(5,7,9)[q]
        eye_rows=[]
        for r in (-1,0,1):
            eye_rows.append([m.point(eye((k*1.98/edge)-.99,r),IVORY if r<=0 else '#ccb496')
                             for k in range(edge+1)])
        m.rows(eye_rows,loop=False)
        ex,ey,ez=eye(0,.08)
        m.gem((ex+.0005,ey,ez),(.0024,.0069,.0071),eye_color,8,4)
        m.gem((ex+.0025,ey,ez),(.0016,.004,.0044),INK,7,4)
        if q:
            m.gem((ex+.0043,ey-.0024,ez+.0023),(.0008,.0014,.0013),WHITE,5,3)
        # Brows lift slightly in the middle for worry or narrow with resolve.
        points=[]
        widths=[]
        for k in range(7):
            t=k/6
            y=(.0145+.045*t)*sign
            lift=(-.008 if who in (1,3,5) else .005)*(t-.5)
            z=1.635+.005*sin(t*pi)+lift-.0024*t+sign*.0012
            points.append((face_x(y,z)+.0027,y,z))
            widths.append(.0007+.0034*bell((t-.31)/.53))
        m.sweep(points,widths,tone(hair,.69),5,1.11)
        if q:
            lash=[eye(k/4-1,1) for k in range(9)]
            m.sweep(lash,[.0007+.0009*bell((i-4-2*sign)/4) for i in range(9)],INK,4)
            crease=[(face_x(y,z+.0034)+.001,y,z+.0034) for x,y,z in lash[1:-1]]
            m.sweep(crease,.00094,shade,4)
    # Vermilion lip pigment. Bow and corners define a slightly asymmetric smile.
    rows=[]
    lip=tint(skin,'#982537',.59 if woman else .337)
    for j,color in enumerate((skin,lip,'#743b36',tone(lip,.84),skin)):
        row=[]
        for k in range(13):
            t=(k-6)/6.25
            y=.024*t
            bow=(.006-.0022*bell(t/.21))*(1-t*t)
            smile=.0039 if who in (5,6,7,8,10) else .001
            z=1.542+(smile*t*t)+.0008*t+(-.0063,-.003,0,bow*.66,bow)[j]*(1-.92*t*t)
            x=face_x(y,z)+.0017+(.0001,.0033,.0019,.0035,.0002)[j]*(1-t*t)
            row.append(m.point((x,y,z),color))
        rows.append(row)
    m.rows(rows,loop=False)
    if bearded:
        for sign in (-1,1):
            m.sweep([(.122,sign*.003,1.556),(.12,sign*.018,1.553),(.107,sign*.033,1.54),
                     (.09,sign*.042,1.526)],[.005,.008,.006,.0017],hair,7,.81)
        # Overlapping carved waves soften the jawline.
        m.loft([(1.462,.023,.023,.071),(1.477,.047,.045,.069),
                (1.501,.045,.064,.071),(1.521,.051,.066,.063),
                (1.531,.023,.051,.079)],hair,16)
        for k in range(-4,5):
            y=k*.012
            m.sweep([(.113-abs(y)*.58,y,1.522+abs(y)*.53),(.107-abs(y)*.45,y,1.502),
                     (.105-abs(y)*.39,y*.76,1.474+.003*abs(k))],
                    [.005,.013,.002],tone(hair,.95+.12*cos(k*2)),6,.85,ref=(0,1,0))


def headdress(m,who,coat,accent,hair):
    """Roped braids with pearls, brushed hair and softly slashed velvet caps."""
    q=m.q
    braid=who in (1,5,8,11)
    bob=who in (2,6,7,10)
    rows=[]
    count=20 if q else 12
    for j in range(8 if q else 5):
        row=[]
        for k in range(count):
            a=tau*k/count
            front=max(0,cos(a))
            bottom=1.557+.133*front**.74-.013*bell(sin(a)/.15)
            v=j/(7 if q else 4)
            theta=v*(pi*.48)+(1-v)*((bottom-1.64)/.14)
            x=-.004+.126*cos(theta)*cos(a)
            y=.096*cos(theta)*sin(a)
            z=1.636+.134*sin(theta)
            row.append(m.point((x,y,z),tone(hair,.97+.122*sin(a*8))))
        rows.append(row)
    m.rows(rows,caps=True)
    if not q:
        if braid:
            m.gem((-.089,.019,1.699),(.066,.094,.091),hair,8,5)
            m.loft([(1.69,.119,.103),(1.715,.111,.101)],accent,12)
        else:
            m.loft([(1.706,.128,.109),(1.736,.159,.128,-.015),
                    (1.786,.146,.123,-.021),(1.814,.053,.054,-.031)],coat,12)
            m.loft([(1.705,.129,.113),(1.723,.15,.129)],accent,12)
        return
    # Hair flows out of the part, down and behind the ears.
    for sign in (-1,1):
        for k in range(3 if q else 2):
            points=[(.111-.009*k,sign*.004,1.684+k*.015),(.09-.017*k,sign*.052,1.697+.012*k),
                    (.057-.01*k,sign*(.077+.002*k),1.678+.012*k),
                    (.014,sign*.086,1.647+.013*k),(-.029,sign*.082,1.608+.023*k),
                    (-.086,sign*.043,1.581+.032*k)]
            m.sweep(points,[.006,.016,.018,.014,.022,.016],tone(hair,1.08-.12*k),7,1.12)
        if bob:
            for k in range(3):
                path=[(-.039-.01*k,sign*.071,1.653),(-.057-.014*k,sign*.082,1.591),
                      (-.073-.018*k,sign*(.08-k*.011),1.541),
                      (-.052-.017*k,sign*.061,1.501+.011*k)]
                m.sweep(path,[.014,.02,.019,.008],tone(hair,1.1-.086*k),6,1.2)
        if braid:
            points=bez((.104,sign*.014,1.713),(.016,sign*.164,1.755),(-.119,sign*.062,1.623),8)
            m.sweep(points,.009,accent,6,1.32)
            for p in points[::2]:
                m.gem(p,(.011,.011,.011),IVORY,6,3)
    if braid:
        m.gem((-.132,0,1.667),(.065,.081,.071),hair,12,7)
        for k in range(3):
            x=-.15+.024*k
            m.sweep([(x,.082*cos(tau*j/14),1.667+.072*sin(tau*j/14)) for j in range(15)],
                    .006,accent if k%2 else GILT,6,ref=(1,0,0))
    else:
        start=len(m.points)
        def velvet(p,a,j):
            x,y,z=p
            w=.006*sin(12*a+j*.16) if j>=3 else 0
            return (x+w*cos(a),y+w*sin(a),z+w),tone(coat,.95+.084*sin(a*12))
        m.loft([(1.698,.108,.103),(1.713,.125,.111),(1.728,.126,.112),
                (1.727,.149,.124), (1.743,.176,.146,-.015),
                (1.769,.169,.148,-.026),(1.791,.137,.12,-.033),(1.803,.061,.049,-.037)],
               coat,24,velvet)
        m.loft([(1.708,.125,.111),(1.714,.128,.115),(1.722,.129,.115)],accent,20)
        m.pivot(start,(0,0,1.728),0,6 if who%2 else -4)
        m.gem((.092,-.086,1.723),(.016,.017,.02),GILT,8,4)
        if q and who not in (2,4,6):
            path=bez((.091,-.091,1.721),(.063,-.178,1.889),(-.129,-.156,1.869),10)
            m.sweep(path,[.002,.007,.016,.022,.025,.026,.022,.017,.013,.009,.001],IVORY,6,.3,
                    ref=(0,1,0))
            m.sweep(path,.0018,GILT,4,ref=(0,1,0))


def costume(m,who,coat,accent,skin):
    q=m.q
    woman=who in (1,2,5,7,8,11)
    gown=who in (1,3,5,8,11)
    if not q:
        # On riders, stop at the opaque sills and use a single shoulder yoke.
        m.loft([(.849,.149,.224),(1.114,.128,.205),(1.289,.166,.239),
                (1.388,.133,.221),(1.448,.093,.142)],coat,14)
        m.loft([(1.392,.146,.194),(1.429,.129,.159),(1.481,.08,.075)],IVORY,14)
        m.loft([(1.428,.07,.066),(1.55,.058,.058)],skin,10)
        for side in (-1,1):
            m.sweep([(.057,.211*side,1.015),(.001,.237*side,1.166),
                     (0,.198*side,1.363),(-.004,.148*side,1.42)],
                    [.067,.081,.098,.054],coat,9,ref=(0,1,0))
        return
    m.loft([(1.359,.079,.087,-.022),(1.421,.07,.067,-.018),(1.471,.054,.055,-.014),
            (1.518,.058,.054,-.009),(1.561,.066,.063,-.009)],skin,14)
    # Form-fitted doublet. Seam stripes taper towards the waist.
    def doublet(p,a,j):
        x,y,z=p
        fold=sin(9*a+z*3.16)+.71*cos(15*a-z*8)
        l=.97+fold*.043
        if j in (1,7):
            c=accent
        elif cos(a)>.886:
            c=accent if who not in (2,3) else LEATHER
        else:
            c=coat
        if gown and z<1.01:
            x,y=x*.79,y*.79
        return (x+.003*fold*cos(a),y+.003*fold*sin(a),z),tone(c,l)
    waist=.13 if woman else .15
    m.loft([(.765,.166,.212,-.01),(.774,.167,.212,-.01),(.811,.167,.212,-.008),
            (.92,.141,.178,-.014),(.972,.122,.164,-.013),(1.027,.113,waist,-.009),
            (1.084,.111,waist,-.006),(1.134,.116,.141,-.004),
            (1.192,.125,.154),(1.259,.14,.176,.007),(1.321,.136,.191,.004),
            (1.375,.113,.214,-.013),(1.415,.089,.188,-.022),(1.447,.06,.089,-.018)],
           coat,24 if q else 16,doublet)
    # Stitched leather belt.
    m.loft([(1.019,.116,waist+.006,-.007),(1.028,.122,waist+.009,-.007),
            (1.071,.12,waist+.008,-.006),(1.077,.113,waist+.004,-.006)],LEATHER,18)
    m.gem((.118,0,1.049),(.012,.033,.026),GILT,8,4)
    if q:
        m.gem((.13,0,1.049),(.007,.021,.015),LEATHER,7,4)
    # Mantle or gown with pinched box pleats hanging under gravity.
    def drape(p,a,j):
        x,y,z=p
        phi=a+.038*sin(a*3+.4)*z
        flutes=cos(11*phi+.5*z)+.33*sin(6*phi-2*z)
        amplitude=.014*(1.1-z*.73)
        x+=amplitude*cos(a)*flutes
        y+=amplitude*sin(a)*flutes
        z+=.021*sin(a-.25)*(1-z)+.005*flutes
        if j==1 or j==2:
            c=accent
        elif cos(a)>.925 and who in (1,5,8,11):
            c=tint(accent,IVORY,.22)
        else:
            c=coat
        return (x,y,z),tone(c,.936+.092*flutes)
    if gown:
        m.loft([(.068,.312,.321,.008),(.089,.319,.322,.008),(.111,.317,.32,.007),
                (.129,.311,.314,.007),(.267,.282,.309),(.503,.214,.261,-.01),
                (.666,.182,.228,-.011),(.871,.155,.201,-.015),
                (.961,.15,.187,-.016),(1.022,.119,waist+.008,-.01)],coat,42 if q else 28,drape)
        # Gold piping follows the cut of the two front panels.
        if q:
            for sign in (-1,1):
                points=[(.312,.111*sign,.117),(.282,.104*sign,.267),(.204,.09*sign,.503),
                        (.171,.079*sign,.666),(.154,.07*sign,.871),(.109,.044*sign,1.014)]
                m.sweep(points,.0045,GILT,5,ref=(0,1,0))
    if who in (0,3,4,6,7,9,10,12):
        # A short cloak with separate inner lining at the outside edge.
        rings=[]
        for j,(z,rx,ry) in enumerate(((.754,.252,.259),(.772,.25,.257),(.796,.246,.259),
                (1.116,.194,.238),(1.317,.178,.251),(1.397,.154,.261),(1.458,.101,.116))):
            ring=[]
            n=22 if q else 15
            for k in range(n):
                a=.5*pi+pi*k/(n-1)
                fold=cos(9*a+z*.5)*.012
                x=cos(a)*(rx+fold)-.008
                y=sin(a)*(ry+fold)
                drop=(1.43-z)*(.05*sin(a*3)+.155*cos(a+.3))
                col=accent if j==1 or k in (0,n-1) else tone(coat,.82+9*fold)
                ring.append(m.point((x,y,z+drop),col))
            rings.append(ring)
        m.rows(rings,loop=False)
        # The reverse lining is visible between the legs as they walk.
        rev=[[m.point((m.points[p][0]+.003,*m.points[p][1:]),tone(coat,.58))
              for p in reversed(r)] for r in rings]
        m.rows(rev,loop=False)
    # Starched V-neck chemise.
    def chemise(p,a,j):
        x,y,z=p
        u=max(0,cos(a))
        fluting=.0035*sin(a*15)
        return (x+fluting,y+.0035*cos(a*15),z-.105*u**5*(1-j/4)),tone(IVORY,.962+fluting*9)
    m.loft([(1.411,.143,.174),(1.423,.138,.163),(1.449,.107,.121),
            (1.47,.081,.079),(1.482,.074,.071)],LINEN,24,chemise)
    if q:
        m.sweep([(.147*cos(a),.177*sin(a),1.41-.105*max(0,cos(a))**5)
                 for a in (tau*j/36 for j in range(37))],.005,accent,5)
        for sign in (-1,1):
            chain=[(.075,.145*sign,1.425),(.121,.102*sign,1.37),(.146,.064*sign,1.338),
                   (.149,.029*sign,1.311),(.155,.008*sign,1.304)]
            m.sweep(chain,.0043,GILT,6)
            if who in (1,3,5):
                for point in chain[:-1]:
                    m.gem(point,(.0075,.0075,.0075),IVORY,6,4)
        m.gem((.157,0,1.284),(.013,.026,.03),GILT,10,5)
        m.gem((.169,0,1.285),(.008,.017,.022),JADE,9,4)
    if q:
        for j in range(4):
            m.gem((.116+.008*j,0,1.116+j*.039),(.006,.008,.009),GILT,6,3)
    if who==2:
        # The smith's apron falls over both knees. Leather thickens at the hem.
        rows=[]
        for z,w,x in [(.548,.167,.173),(.568,.168,.179),(.744,.169,.207),
                      (.896,.162,.173),(1.06,.14,.138),(1.206,.12,.151),
                      (1.244,.118,.162),(1.254,.117,.162)]:
            rows.append([m.point((x-.047*(j/4)**2,j*w/4,z+.006*sin(j*.69)),
                                 tone(LEATHER,1+.06*cos(j*2))) for j in range(-4,5)])
        m.rows(rows,loop=False)


def leg(m,who,sign,coat,accent):
    gown=who in (1,3,5,8,11)
    x=(.03 if who==0 else .042)*sign
    y=.107*sign
    z=.035
    if not gown:
        # Anatomical taper of the hose down to the knee and calf.
        m.loft([(.134,.064,.058,x,y),(.209,.051,.048,x,y),(.34,.063,.064,x-.018,y),
                (.443,.058,.061,x-.001,y),(.505,.068,.066,x+.011,y),
                (.561,.081,.079,x+.006,y),(.684,.094,.095,x-.013,y),
                (.791,.102,.1,x*.63,y),(.867,.099,.099,0,y*.943)],'#3c3141',12)
        def slashes(p,a,j):
            x,y,z=p
            f=sin(6*a+.3*j)
            col=accent if j==1 or (f>.83 and j!=0) else coat
            return (x+.006*f*cos(a),y+.006*f*sin(a),z),col
        m.loft([(.571,.079,.083,x,y),(.592,.089,.089,x,y),(.622,.095,.098,x,y),
                (.69,.117,.116,x*.87,y),(.763,.125,.119,x*.64,y),
                (.866,.104,.099,0,y*.94)],coat,18,slashes)
        m.loft([(.103,.071,.061,x,y),(.177,.053,.056,x,y),(.265,.064,.065,x-.019,y),
                (.368,.079,.078,x-.01,y),(.392,.077,.073,x,y)],LEATHER,12)
        m.loft([(.356,.077,.08,x-.013,y),(.37,.085,.083,x-.011,y),(.423,.087,.077,x,y),
                (.427,.078,.075,x,y)],tone(LEATHER,1.27),12)
        m.loft([(.171,.061,.061,x,y),(.191,.06,.06,x,y)],SOLE,12)
    # A gently turned, stitched boot with a rounded toe and heel.
    start=len(m.points)
    m.loft([(.001,.13,.063,x+.046,y),(.038,.147,.07,x+.059,y),
            (.047,.144,.067,x+.059,y)],SOLE,12)
    m.loft([(.043,.145,.068,x+.058,y),(.071,.143,.069,x+.057,y),
            (.099,.126,.067,x+.039,y),(.119,.096,.063,x+.014,y),
            (.158,.054,.061,x,y)],LEATHER,12)
    m.pivot(start,(x,y,z),sign*11)
    if m.q and not gown:
        m.loft([(.193,.065,.064,x,y),(.218,.065,.065,x,y)],tone(LEATHER,.71),12)
        m.gem((x+.063,y,.206),(.008,.022,.013),GILT,6,4)


def arm(m,who,sign,coat,accent,skin):
    shoulder=(-.007,sign*.193,1.365)
    elbow=(-.016,sign*.264,1.058)
    wrist=(.128,sign*.237,.846)
    if who in (1,5,8,11) and sign<0:
        elbow=(.048,-.236,1.092)
        wrist=(.201,-.067,1.126)
    if who in (1,3,8,11) and sign>0:
        elbow=(.025,.237,1.118)
        wrist=(.211,.081,1.037)
    if who==1:
        # One hand around the fore-edge, the other supporting the lower cover.
        wrist=(.231,-.151,1.112) if sign<0 else (.208,.112,1.009)
    if who in (2,6,9,10) and sign>0:
        elbow=(.089,.239,1.099)
        wrist=(.284,.21,1.224 if who==6 else 1.104)
    if who in (3,4,7,12) and sign<0:
        elbow=(-.024,-.284,1.109)
        wrist=(.109,-.179,1.055)
    if who==7 and sign>0:
        wrist=(.191,.318,.96)
    if who==12 and sign>0:
        elbow=(.065,.269,1.122)
        wrist=(.19,.249,1.306)
    if who==13:
        elbow=(.052,sign*.277,1.081)
        wrist=(.276,.308,1.124) if sign>0 else (.152,-.156,.987)
    # Velvet sleeves gathered at the cuff over a padded shoulder.
    outer=mix(shoulder,elbow,.56)
    def sleeves(p,a,j):
        stripe=cos(7*a+j*.1)
        c=accent if j in (3,4) else coat
        return p,tone(c,.955+.12*stripe)
    path=[elbow,mix(shoulder,elbow,.89),mix(shoulder,elbow,.61),
          outer,mix(shoulder,elbow,.49),mix(shoulder,elbow,.347),shoulder,
          add(shoulder,(0,-.014*sign,.056)),add(shoulder,(0,-.03*sign,.082))]
    m.sweep(path,[.064,.069,.062,.073,.077,.097,.098,.077,.036],coat,
            16 if m.q else 11,.94,ref=(0,1,0),warp=sleeves)
    p=[elbow,mix(elbow,wrist,.2),mix(elbow,wrist,.56),mix(elbow,wrist,.83),
       mix(elbow,wrist,.907),wrist]
    m.sweep(p,[.066,.069,.054,.047,.051,.043],coat,12 if m.q else 9,
            ref=(0,1,0),warp=lambda v,a,j:(v,IVORY if j>=4 else coat))
    m.sweep([p[3],p[4]],[.048,.055],accent,12,ref=(0,1,0))
    if m.q:
        # The sleeve puffs have gold slashes opening over pale linen.
        for k in range(6):
            a=(k-2.5)*.54*sign
            along=[]
            for h,w in ((.51,.08),(.4,.096),(.216,.105),(.02,.105),(-.142,.079)):
                c=mix(shoulder,elbow,h)
                along.append(add(c,(w*cos(a),w*sin(a),.004)))
            m.sweep(along,[.002,.006,.011,.007,.002],tint(accent,IVORY,.25),
                    5,.8,ref=(1,0,0))
        m.gem(elbow,(.067,.065,.062),coat,9,5)
    hand=unit(sub(wrist,elbow))
    out=unit(cross((0,sign,0),hand))
    bent=unit(mix(hand,(.64,0,-.76),.39))
    tip=add(wrist,mul(bent,.077))
    m.sweep([wrist,mix(wrist,tip,.43),tip],[.037,.044,.042],skin,9,.66,ref=(0,sign,0))
    for i in range(4):
        finger=add(tip,mul(out,.018*(i-1.54)))
        base=add(finger,mul(bent,-.016))
        knuckle=add(finger,mul(bent,.027-.008*abs(i-1)))
        end=add(knuckle,(.005,-sign*.021,-.022))
        last=add(end,(-.011,-sign*.013,.005))
        m.sweep([base,knuckle,end,last],[.011,.0095,.009,.005],skin,6 if m.q else 5,ref=(1,0,0))
    m.sweep([mix(wrist,tip,.52),add(tip,(.017,-sign*.028,.017)),
             add(tip,(.037,-sign*.041,-.012))],[.018,.014,.009],skin,7,ref=(0,0,1))
    if who in (8,9,10) and sign>0:
        center=add(tip,(.008,-.024,.052))
        m.gem(center,(.051,.048,.05),'#d9482d' if who==9 else '#f49421',10,6)
        m.sweep([add(center,(0,0,.044)),add(center,(-.014,0,.074))],.004,LEATHER,5)
    if who==6 and sign>0:
        # A sealed rolled dispatch rests in the courier's left hand.
        centre=add(tip,(.012,-.017,.013))
        m.sweep([add(centre,(-.036,0,-.127)),add(centre,(.046,0,.129))],.025,IVORY,11,ref=(0,1,0))
        m.sweep([add(centre,(.016,0,.04)),add(centre,(.023,0,.063))],.028,'#9f3425',11,ref=(0,1,0))
        m.gem(add(centre,(.041,0,.041)),(.009,.019,.02),'#962d20',8,4)
    if who==5 and sign<0:
        # Brass spyglass with a blue objective.
        c=add(tip,(.014,-.008,.024))
        m.sweep([add(c,(0,.119,-.073)),c,add(c,(0,-.169,.085))],
                [.023,.031,.038],LEATHER,10,ref=(1,0,0))
        for u in (-.16,-.018,.112):
            m.sweep([add(c,(0,u,-u*.51)),add(c,(0,u-.019,(-u+.019)*.51))],
                    .044,GILT,10,ref=(1,0,0))
        m.gem(add(c,(0,-.18,.095)),(.034,.014,.032),'#3b7895',9,5)
    if who==2 and sign<0:
        x,y,z=tip
        m.sweep([(x,y,z-.316),(x,y,z+.099)],.018,LEATHER,9)
        m.sweep([(x-.117,y,z-.278),(x,y,z-.278),(x+.137,y,z-.278)],
                [.022,.051,.042],'#454145',7,ref=(0,1,0))


def ledger(m):
    """Leatherbound register tucked in Mara's arm. Round spine and page block."""
    start=len(m.points)
    def cover(p,a,j):
        x,y,z=p
        x=.201+.032*(1 if x>=0 else -1)*abs(x)**.31
        y=.117*(1 if y>=0 else -1)*abs(y)**.33
        return (x,y,z),LEATHER if j in (0,1,4,5) or x>.21 else LINEN
    m.loft([(.998,1,1),(1.018,1,1),(1.021,.86,.91),(1.289,.86,.91),
            (1.293,1,1),(1.302,1,1)],LEATHER,16,cover)
    m.sweep([(.201,-.107,1.002),(.201,-.107,1.301)],.032,LEATHER,10,ref=(0,1,0))
    # Tooled gilt frames and a central lozenge in the calfskin.
    for sign in (-1,1):
        m.sweep([(.235,.097*sign,1.028),(.235,.097*sign,1.277)],.004,GILT,6,ref=(0,1,0))
    for h in (1.028,1.277):
        m.sweep([(.235,-.096,h),(.235,.096,h)],.004,GILT,6)
    m.gem((.236,.013,1.173),(.008,.035,.043),GILT,9,4)
    m.gem((.243,.013,1.173),(.004,.024,.029),JADE,9,4)
    for h in (1.036,1.224,1.261):
        m.sweep([(.201,-.107,h),(.201,-.107,h+.009)],.034,GILT,10,ref=(0,1,0))
    m.pivot(start,(.201,0,1.15),-5,-11)


def define(scene, name, m):
    indices=iter(m.triangles)
    faces=list(zip(indices,indices,indices))
    scene.define(name,m.points,faces,['#%02x%02x%02x'%color for color in m.colors])


def figure(scene,name,who,colors,quality,player=None,rider=False):
    coat,accent,skin,hair=colors
    body=Sculpture(quality)
    costume(body,who,coat,accent,skin)
    if who==1 and not rider:
        ledger(body)
    head=len(body.points)
    portrait(body,who,skin,hair,accent)
    headdress(body,who,coat,accent,hair)
    # Turn into conversation and vary the brow line from one portrait to the next.
    angle=(0,4,-7,-2,9,-7,6,1,13,-8,6,-13,10)[who]
    tilt=(0,-3,2,-5,1,-3,3,-1,3,-4,0,4,-3)[who]
    body.pivot(head,(0,0,1.5),angle,tilt,(1,.964+.015*(who%4),1))
    for sign,a,b in ((1,'L','A'),(-1,'R','B')):
        for limb in (a,b):
            if rider:
                continue
            part=body if player is None else Sculpture(quality)
            if limb==a: leg(part,who,sign,coat,accent)
            else: arm(part,who,sign,coat,accent,skin)
            if player is not None:
                define(scene,name+limb,part)
                scene.mesh(name+limb,0,0,0,tag=f'p{player}:{limb}')
    define(scene,name,body)
    if player is not None:
        scene.mesh(name,0,0,0,tag=f'p{player}')


def place(s,name,x,y,yaw,width,height,tint_color='#ffffff'):
    s.mesh(name,x,y,.006,width,width,height,tint_color,yaw=yaw)
    # Small collision volume completely covered by the tailored doublet.
    s.box(x,y,1.178*height,.135*width,.179*width,.306*height,LEATHER,yaw=yaw,solid=True)


def characters(s,people):
    for who,(_,x,y,coat,accent,skin,hair,yaw) in enumerate(people,1):
        name=f'human{who}'
        figure(s,name,who,(coat,accent,skin,hair),2)
        width,height=((.981,.988),(1.051,.98),(1.031,1.031),(1.112,1.018),
                      (.946,.997),(.91,.963),(1.04,1.01))[who-1]
        place(s,name,x,y,yaw,width,height)
    for i,colors in enumerate((('#bb432d','#ecb53c','#9c6048','#31211d'),
                               ('#185f68','#69bfc3','#e5a476','#613729'))):
        figure(s,f'humanPlayer{i}',0,colors,2,player=i)
    street=(
        ('#607643','#e9a644','#de9b6a','#39241d'),
        ('#b23932','#edbf70','#9c6048','#60341f'),
        ('#386284','#df9b33','#c18251','#87512c'),
        ('#a23968','#e2b45d','#edb081','#37231c'),
        ('#144b4a','#d79745','#d69763','#302221'))
    for k,colors in enumerate(street,8):
        figure(s,'human'+str(k),k,colors,1)
    # Sellers, customers, neighbours, wine merchants and an artist's patrons.
    for x,y,yaw,model,w,h in (
        (-14,-33,84,8,.95,.93),(-14,-31,-97,9,1.03,1.01),
        (14,-33,91,10,.91,.978),(14,-31,-84,12,1.14,1.012),
        (18,-7,6,11,.97,.95),(20,-7,176,10,1.04,1.022),
        (-36,35,88,12,1.009,.943),(-36,37,-86,9,.987,1.034),
        (40,32,8,11,1.044,1.023),(42,32,173,8,.99,.966)):
        place(s,'human'+str(model),x,y,yaw,w,h,'#fff4e8' if h>1 else '#ffffff')
    # The cabins are closed below the window sill. Only upper-body geometry
    # is needed for the 27 people travelling inside.
    for j,who in enumerate((0,3,7,5)):
        figure(s,'humanRider'+str(j),who,street[j],0,rider=True)


def passenger(frame,n):
    scale=.916+.025*(n%5)
    frame.s.mesh('humanRider'+str(n%4),frame.x,frame.y,frame.z,scale,scale,scale,
                 yaw=frame.yaw-90,tag=frame.tag)
