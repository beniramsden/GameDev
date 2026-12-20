"""Mirror Cloister and Glassworks, the two lampmakers' workshops of Vespera.

All mirror positions and beam edge indices match FrostFlame.h. The source
lights stand at opposite corners. The four outside edges remain accessible.
"""
from math import cos, radians, sin
from props import (Frame, BEAM, OAK, PINE, CARVED, INK, BRASS, COPPER, GILT,
                   RED, BLUE, TEAL, IRON, LIGHT, LIT, BASE, status, lantern)

GOLD_RAY, SKY_RAY = '#ffad36', '#43b7ff'
MARBLE, PORPHYRY, TILE = '#eddabe', '#853c36', '#bb4d35'
GLASS, BOTTLE, RUBY = '#bee8e2', '#3b937e', '#c5363f'


def shaft(p, h, paint, width=.74):
    p.box(0, 0, .42, width, width, .84, paint, solid=True)
    p.box(0, 0, .096, width+.239, width+.239, .186, BASE)
    p.box(0, 0, .224, width+.116, width+.116, .098, CARVED)
    p.cyl(0, 0, h-.077, width*1.357, width*1.357, .161, COPPER)
    for side in (-1, 1):
        for end in (-1, 1):
            p.cyl(width*.431*side, width*.431*end, .572, width*.21, width*.21, .609, BRASS)


def mirrors(s):
    f=Frame(s,-50,0)
    # A marble compass and dark pavement make pale reflected lines legible.
    f.cyl(0,0,.049,12.29,12.29,.04,BASE)
    f.cyl(0,0,.071,11.97,11.97,.016,BRASS)
    f.cyl(0,0,.081,11.87,11.87,.011,BLUE)
    for k in range(24):
        p=f.at(yaw=k*15)
        p.box(0,5.813,.095,.109,.278,.015,MARBLE if k%2 else BRASS)
    for i in range(9):
        x=(i%3-1)*3
        y=(i//3-1)*3
        p=f.at(x,y)
        shaft(p,.856,TEAL)
        p.cyl(0,0,.88,1.137,1.137,.107,BRASS)
        p.cyl(0,0,.931,1.014,1.014,.048,INK)
        p.cyl(0,0,.969,.894,.894,.044,BLUE)
        p.cyl(0,0,.978,.941,.941,.031,GILT,glow=.61,tag=f'B187:{1<<i}')
        for j in range(8):
            a=p.at(yaw=j*45)
            a.box(0,.49,.959,.052,.098,.025,MARBLE)
        for j in range(2):
            a=p.at(yaw=45-j*90,tag=f'R{176+i}:{j}')
            a.box(0,0,1.207,1.109,.078,.444,GLASS,glow=.233)
            for sign in (-1,1):
                a.cyl(.556*sign,0,1.212,.067,.067,.488,COPPER)
                a.ball(.556*sign,0,1.442,.081,.081,.081,BRASS)
                a.box(0,0,1.205+.224*sign,1.134,.082,.035,BRASS)
                a.box(.229*sign,sign*.043,1.228,.036,.016,.36,MARBLE,pitch=17,glow=.34)
        p.cyl(0,0,.995,.684,.684,.031,GLASS,glow=.37,tag=f'R{176+i}:2')
        title=('SW','S','SE','W','Central','E','NW','N','NE')[i]+' mirror'
        s.hot(130+i,-50+x,y,1.18,title)

    # Edge k runs horizontally until k=12, then vertically. All edges have
    # separate colour masks. Two different beam heights keep crossings clear.
    for k in range(24):
        line=(k%12)//4
        n=k%4
        x,y,angle=(n*3-4.5,line*3-3,0) if k<12 else (line*3-3,n*3-4.5,90)
        for j,color in enumerate((GOLD_RAY,SKY_RAY)):
            p=f.at(x,y,1.115+.171*j,yaw=angle,tag=f'B{185+j}:{1<<k}')
            p.cyl(0,0,0,.063,.063,3.036,color,pitch=90,glow=1.36)
            p.cyl(0,0,.019,.032,.032,3.038,MARBLE,pitch=90,glow=.96)
        if n in (0,3):
            x,y=(x*4/3,y) if k<12 else (x,y*4/3)
            # Port faces the floor.
            p=f.at(x,y,0,yaw=angle+(90 if n==0 else -90))
            source=k in (0,11)
            shaft(p,.921,PORPHYRY if source else CARVED)
            p.cyl(0,0,1.175,.861,.861,.514,INK)
            p.cyl(0,0,1.414,.949,.949,.087,BRASS)
            p.cyl(0,-.396,1.189,.45,.45,.165,COPPER,roll=90)
            p.cyl(0,-.485,1.189,.354,.354,.067,BLUE,roll=90)
            if source:
                j=0 if k==0 else 1
                color=(GOLD_RAY,SKY_RAY)[j]
                p.cyl(0,-.52,1.189,.301,.301,.045,color,roll=90,glow=1.411)
                p.ball(0,0,1.628,.589,.589,.553,color,glow=.73)
                p.cone(0,0,2.014,.627,.627,.488,BRASS)
                p.cyl(0,0,2.303,.086,.086,.299,COPPER)
                p.ball(0,0,2.476,.193,.193,.193,LIT,glow=1.12,tag=f'R191:{j+1}')
                for sign in (-1,1):
                    p.cyl(sign*.303,0,1.617,.055,.055,.424,COPPER)
                p.light(0,0,1.87,3,.71)
                s.hot(139+j,-50+x,y,1.39,('Gold','Blue')[j]+' source iris')
            else:
                p.ball(0,0,1.467,.594,.594,.254,TEAL)
                for j,gates in enumerate(((19,15,7,3),(16,3,4,23))):
                    if k not in gates:
                        continue
                    gate=p.at(tag=f'R{188+j}:{k}')
                    color=(GOLD_RAY,SKY_RAY)[j]
                    gate.cyl(0,-.52,1.189,.301,.301,.045,color,roll=90,glow=.922)
                    for side in (-1,1):
                        gate.cyl(side*.393,0,1.967,.099,.099,1.183,BRASS)
                        gate.cone(side*.393,0,2.646,.187,.187,.321,BRASS)
                    gate.box(0,0,2.444,.881,.192,.153,COPPER)
                    gate.cyl(0,0,2.003,.629,.629,.188,color,roll=90,glow=1.52)
                    gate.box(0,-.119,2.003,.293,.049,.293,MARBLE,pitch=j*45,glow=.7)
    for j in range(4):
        p=f.at(yaw=j*90).at(5.668,5.668)
        p.box(0,0,.474,.793,.793,.946,CARVED,solid=True)
        p.box(0,0,.894,1.022,1.022,.218,MARBLE)
        p.cyl(0,0,1.097,.988,.988,.182,BASE)
        p.cyl(0,0,1.361,.771,.771,.401,TEAL)
        p.cyl(0,0,1.593,.912,.912,.159,BRASS)
        p.cyl(0,0,1.761,.716,.716,.237,GLASS,glow=.47)
        p.ball(0,0,2.003,.964,.964,.636,LIT,glow=1.23,tag='B0:1024')
        p.ball(0,0,2.003,.964,.964,.636,BLUE,tag='N0:1024')
        p.cone(0,0,2.613,.557,.557,.897,COPPER)


def vase(p,paint,scale):
    a=scale
    p.cyl(0,0,.074*a,.435*a,.435*a,.144*a,paint)
    p.ball(0,0,.342*a,.591*a,.591*a,.592*a,paint)
    p.cyl(0,0,.631*a,.256*a,.256*a,.279*a,paint)
    p.cyl(0,0,.773*a,.374*a,.374*a,.084*a,BRASS)
    p.cyl(0,0,.816*a,.255*a,.255*a,.014*a,INK)
    p.ball(.171*a,-.214*a,.417*a,.058*a,.049*a,.108*a,GLASS,glow=.389)


def glassworks(s):
    f=Frame(s,50,0)
    # Twin brass capstans flank a circular furnace. Three votive discs change
    # from rough glass to lit lenses as each successful pair leaves the kiln.
    for j in range(2):
        sign=2*j-1
        p=f.at(4*sign,-1)
        paint=(RED,TEAL)[j]
        shaft(p,.911,paint,.876)
        p.cyl(0,0,1.019,1.123,1.123,.227,paint)
        p.cyl(0,0,1.176,1.263,1.263,.117,BRASS)
        p.cyl(0,0,1.245,1.181,1.181,.075,BLUE)
        p.cyl(0,0,1.311,.543,.543,.128,COPPER)
        p.cyl(0,0,1.397,.375,.375,.082,paint)
        for k in range(4):
            a=p.at(yaw=45+90*k,tag=f'R{194+j}:{k}')
            a.cyl(0,.312,1.44,.087,.087,.748,BRASS,roll=90)
            a.cyl(0,.632,1.557,.126,.126,.314,BEAM)
            a.ball(0,.632,1.733,.179,.179,.179,BRASS)
            p.cyl((k-1.5)*.207,-.401,1.286,.127,.127,.043,IRON)
            p.cyl((k-1.5)*.207,-.401,1.322,.113,.113,.046,GILT,glow=1.2,tag=f'R{194+j}:{k}')
        p.rod((0,0,.334),(0,3.381,.334),.358,COPPER)
        p.rod((0,3.381,.334),(-2.644*sign,3.381,.334),.358,COPPER)
        # Large pipes stop at a stone abutment. The only colliding part behind
        # the controls is the wall joining them to the furnace.
        p.box(-1.133*sign,3.381,.438,2.936,.788,.876,BASE,solid=True)
        p.box(-1.133*sign,3.381,.916,3.083,.912,.151,CARVED)
        p.cyl(0,3.381,.65,.443,.443,.793,BRASS)
        p.ball(0,3.381,1.021,.45,.45,.46,COPPER)
        for k in range(3):
            vase(p.at(-(k*.509+.666)*sign,3.381,1.003), (BOTTLE,RUBY,GLASS)[k], .64+k*.19)
        p.light(0,0,1.55,3.111,.39)
        s.hot(141+j,50+4*sign,-1,1.35,('Kiln | Fuel','Bellows | Air')[j])
    oven=f.at(0,2.173)
    oven.box(0,0,.977,3.679,3.413,1.954,TILE,solid=True)
    oven.box(0,0,.141,4.024,3.721,.301,CARVED)
    oven.box(0,0,.307,3.817,3.61,.132,MARBLE)
    oven.box(0,0,1.954,3.822,3.627,.221,CARVED)
    oven.box(0,0,2.099,3.896,3.674,.135,MARBLE)
    oven.ball(0,0,2.118,3.49,3.471,2.665,PORPHYRY)
    oven.cyl(0,0,3.623,1.127,1.127,1.011,TILE)
    oven.cyl(0,0,4.108,1.411,1.411,.191,CARVED)
    oven.cyl(0,0,5.301,.856,.856,2.239,TILE)
    for k in range(4):
        oven.cyl(0,0,4.478+.621*k,.988,.988,.105,PORPHYRY)
    oven.cyl(0,0,6.497,1.144,1.144,.237,MARBLE)
    oven.cyl(0,0,6.626,.927,.927,.068,INK)
    for side in (-1,1):
        oven.box(1.633*side,-1.691,1.134,.37,.215,1.628,PORPHYRY)
        oven.box(1.633*side,-1.691,1.732,.431,.317,.171,MARBLE)
        lantern(oven.at(1.633*side,-1.936,1.251),.163)
    oven.box(0,-1.726,.922,2.499,.193,1.054,INK)
    oven.cyl(0,-1.731,1.033,2.494,1.513,.185,INK,roll=90)
    for k in range(11):
        a=radians(k*18)
        oven.box(1.293*cos(a),-1.836,1.015+.711*sin(a),.222,.269,.258,CARVED,pitch=90-k*18)
    for k in range(15):
        x=1.091*(k-7)/7
        h=.527+.414*cos(x)+.227*sin(7*x)
        oven.cone(x,-1.878,.431+h*.452,.246,.184,h,'#f46d28',glow=1.31)
        oven.cone(x,-1.933,.426+h*.356,.159,.146,h*.633,GILT,glow=1.54)
        oven.cyl(x,-2.013,.611,.047,.047,.411,INK)
    oven.box(0,-2.003,.731,2.341,.118,.082,IRON)
    oven.light(0,-2.276,1.042,5.42,1.51)
    for k in range(3):
        p=oven.at((k-1)*.926,-1.723,2.674)
        p.cyl(0,0,0,.88,.88,.156,COPPER,roll=90)
        p.cyl(0,-.103,0,.794,.794,.157,BRASS,roll=90)
        p.cyl(0,-.21,0,.694,.694,.11,BLUE,roll=90)
        p.ball(0,-.245,0,.689,.224,.689,LIT,glow=1.29,tag=f'B203:{1<<k}')
        p.cyl(0,0,-.481,.119,.119,.317,COPPER)
        p.cone(0,0,.614,.205,.205,.488,BRASS)


def build(s):
    mirrors(s)
    glassworks(s)
