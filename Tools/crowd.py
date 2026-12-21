"""Vespera street cast, processions and the masked usurper.

The actors use authored routes on the city's plan. All limbs share the body's
east-facing local frame. Carried objects move with the gripping hand.
"""
from math import cos, pi, sin, tau
from people import (Sculpture, arm, leg, costume, define, headdress, portrait,
                    GILT, INK, IVORY, JADE, LEATHER, LINEN, add, bez, tone)

VELVET = '#531337'
POPPY = '#9e1b38'
ONYX = '#211d2b'
OBSIDIAN = '#100e18'
GOLD = '#f3bd55'
BRONZE = '#9b5b29'
PEARL = '#fff1d7'
CORAL = '#ea3427'


def coronet():
    """A crown of seven pierced lancets and seven enamelled rubies."""
    m=Sculpture(1)
    m.loft([(.001,.131,.115),(.015,.138,.121),(.024,.131,.118),
            (.054,.137,.122),(.063,.141,.127)],GOLD,28)
    m.loft([(.028,.135,.122),(.047,.138,.125)],POPPY,28)
    for k in range(7):
        a=tau*k/7
        def p(u,w,h):
            return (u*cos(a)-w*sin(a),u*sin(a)+w*cos(a),h)
        root=p(.134,0,.052)
        m.gem(p(.139,0,.039),(.016,.016,.02),PEARL,7,4)
        h=.193 if k==0 else .14
        for side in (-1,1):
            m.sweep([root,p(.146,side*.03,.084),p(.157,side*.019,h*.77),p(.161,0,h)],
                    [.012,.009,.007,.004],GOLD,6,ref=(0,1,0))
        m.gem(p(.148,0,.091),(.012,.012,.033),CORAL,7,5)
        m.gem(p(.161,0,h),(.01,.01,.014),GOLD,6,4)
    return m


def mask(m):
    """A black enamel carnival mask with ivory wings and a folded gilded bill."""
    first=len(m.points)
    m.loft([(1.479,.054,.037,.056),(1.513,.087,.068,.028),(1.578,.117,.101,.01),
            (1.627,.129,.108,.004),(1.682,.127,.103,.007),
            (1.732,.111,.092),(1.758,.069,.057)],ONYX,24)
    # Folded brass plate drawn as angular ribs over the mouth and nose.
    rings=[]
    for j,(h,x,w) in enumerate(((1.477,.126,.014),(1.506,.157,.038),
                                (1.571,.176,.092),(1.594,.163,.096),
                                (1.616,.161,.033),(1.673,.142,.023))):
        row=[]
        for k in range(-4,5):
            t=k/4
            depth=x-(x-.065)*abs(t)*w/.091
            c=(GOLD,BRONZE,ONYX,ONYX,GOLD)[abs(k)] if j<=3 else GOLD
            row.append(m.point((depth,w*t,h+.013*abs(t)),c))
        rings.append(row)
    m.rows(rings,loop=False)
    for side in (-1,1):
        # Slanted obsidian eye pieces and an amber point deep inside the socket.
        m.sweep([(.137,.012*side,1.621),(.133,.045*side,1.629),(.108,.084*side,1.646)],
                [.004,.024,.003],OBSIDIAN,8,.576)
        m.gem((.149,.046*side,1.624),(.004,.011,.006),CORAL,8,4)
        m.sweep([(.155,.009*side,1.63),(.128,.065*side,1.659),(.058,.128*side,1.687)],
                [.009,.013,.004],GOLD,7)
        for j in range(4):
            base=(.119-j*.014,.069*side,1.64-.024*j)
            tip=(-.026-j*.021,(.177+.012*j)*side,1.773-.042*j)
            middle=(.059-j*.017,(.139+.011*j)*side,1.67-.024*j)
            m.sweep([base,middle,tip],[.016,.027,.001],IVORY if j%2==0 else GOLD,7,.6)
            m.sweep([add(base,(.007,0,0)),add(middle,(.011,0,0)),tip],
                    [.003,.005,.001],BRONZE,4)
        m.sweep([(.057,.104*side,1.599),(.063,.118*side,1.569),(.056,.111*side,1.492)],
                [.008,.013,.004],GOLD,7)
    # Lower the mask as the duke looks down into the square.
    m.pivot(first,(0,0,1.51),-4,13)


def ducal_cloak(m):
    """Scarlet lined velvet trained behind the boots, clasped at the breast."""
    rings=[]
    for j,(h,d,w) in enumerate(((.064,.519,.444),(.089,.525,.449),(.121,.521,.44),
            (.293,.476,.411),(.57,.391,.367),(.828,.31,.338),
            (1.095,.253,.309),(1.34,.233,.341),(1.43,.185,.362),
            (1.49,.159,.201),(1.57,.133,.135))):
        row=[]
        for i in range(29):
            a=.5*pi+pi*i/28
            fold=.024*cos(a*13+h)
            billow=.049*sin(a*4+h*3)*(.4+max(0,.9-h))
            x=cos(a)*(d+fold)+billow-.021
            y=sin(a)*(w+fold)+.05*max(0,1-h)
            z=h+.062*abs(sin(a))*(1-h)+.01*cos(a*7)
            color=GOLD if j in (1,9) or i in (0,28) else tone(VELVET,.92+fold*7)
            row.append(m.point((x,y,z),color))
        rings.append(row)
    m.rows(rings,loop=False)
    back=[[m.point(add(m.points[idx],(.004,0,0)),POPPY) for idx in reversed(row)] for row in rings]
    m.rows(back,loop=False)
    for side in (-1,1):
        # Layered bronze pauldrons and the double chain of office.
        for k in range(3):
            x=-.021+k*.007
            y=(.223+.023*k)*side
            z=1.439-k*.047
            m.loft([(z-.032,.156,.127,x,y),(z-.018,.154,.134,x,y),
                    (z+.011,.146,.128,x,y),(z+.062,.084,.057,x,y)],
                   ONYX,14,warp=lambda p,a,j:(p,GOLD if j==0 else ONYX))
        for j in range(2):
            path=bez((.094,side*.193,1.403),(.172,side*.105,1.258-j*.047),
                     (.169,0,1.23-j*.056),9)
            m.sweep(path,.006,GOLD,5)
            if j==0:
                for point in path[::2]:
                    m.gem(point,(.013,.013,.013),PEARL,6,4)
    m.gem((.173,0,1.187),(.022,.053,.068),GOLD,10,6)
    m.gem((.192,0,1.187),(.013,.039,.048),POPPY,9,5)


def duke(s):
    m=Sculpture(1)
    costume(m,13,ONYX,POPPY,ONYX)
    for side in (-1,1):
        leg(m,13,side,ONYX,GOLD)
        arm(m,13,side,VELVET,POPPY,ONYX)
    ducal_cloak(m)
    mask(m)
    # A sun disk of gilded iron on the tip of a long ebony staff.
    x,y=.341,.292
    m.sweep([(x,y,.006),(x,y,1.704)],.019,ONYX,10,ref=(0,1,0))
    for z in (.026,.974,1.218,1.631):
        m.sweep([(x,y,z),(x,y,z+.053)],[.027,.029],GOLD,10,ref=(0,1,0))
    m.gem((x,y,1.756),(.029,.065,.065),POPPY,9,6)
    m.sweep([(x,y+.082*cos(a),1.756+.082*sin(a)) for a in (tau*k/18 for k in range(19))],
            .011,GOLD,6,ref=(1,0,0))
    for k in range(12):
        a=tau*k/12
        r=.132 if k%2==0 else .109
        m.sweep([(x,y+.079*cos(a),1.756+.079*sin(a)),(x,y+r*cos(a),1.756+r*sin(a))],
                [.017,.0015],GOLD,5,ref=(1,0,0))
    define(s,'humanDuke',m)
    define(s,'humanCoronet',coronet())
    for y,z,tag in ((-60.22,9.44,'N216:1'),(43.42,7.55,'N0:32')):
        s.mesh('humanDuke',0,y,z,1.1,1.1,1.127,yaw=-90,tag=tag)
        # Match the tilt of the mask. The wearer is deliberately anonymous.
        s.mesh('humanCoronet',0,y-.049,z+1.91,1.1,1.1,1.127,yaw=-94,pitch=13,tag=tag)
    s.mesh('humanCoronet',0,43,.112,1.23,1.23,1.23,yaw=21,pitch=-24,tag='B0:32')
