"""Vespera's spring icehouse and the infirmary's paired rescue slip.

All distances in metres, +Y north. Matching grid and plate locations live in
FrostIce.h. Every collision box is fixed and walkable decorations are cosmetic.
"""
from math import cos, sin, radians, degrees, atan2, hypot
from random import Random

BRICK, STONE, CREMA = '#a68c74', '#c1a887', '#e8d5b1'
CEDAR, PLANK, OAK = '#553935', '#845342', '#bc885c'
BRONZE, BRASS, INK, IRON = '#aa622c', '#ffbb48', '#192934', '#344450'
AZURE, LAGOON, IVORY, WARM = '#1484ac', '#92f6ed', '#ffefcd', '#ffae4a'
CRIMSON, MOSS = '#bd3c31', '#49633d'


def arrow(s, x, y, z, angle, color, scale=1.0):
    a = radians(angle)
    s.box(x, y, z, .105*scale, .89*scale, .014, color, yaw=angle)
    for sign in (-1, 1):
        dx, dy = sign*.153*scale, .29*scale
        s.box(x+dx*cos(a)-dy*sin(a), y+dx*sin(a)+dy*cos(a), z+.003,
              .118*scale, .52*scale, .016, color, yaw=angle+sign*47)


def post(s, x, y, tall, color):
    s.box(x, y, tall/2, .42, .42, tall, BRICK, solid=True)
    s.box(x, y, .22, .52, .52, .44, CREMA)
    s.cyl(x, y, tall, .65, .65, .16, STONE)
    s.cyl(x, y, tall+.29, .40, .40, .46, color, glow=.5)
    s.cone(x, y, tall+.67, .70, .70, .33, BRONZE)
    s.ball(x, y, tall+.89, .15, .15, .21, BRASS)
    for sign in (-1, 1):
        s.box(x+.192*sign, y, tall+.29, .045, .06, .48, IRON)


def pond(s):
    x = -32
    rng = Random(2813)
    # Late-season slabs of alpine ice left in the masonry basin.
    s.box(x, 0, .034, 8, 8, .067, INK)
    ice = ('#67a3ae', '#5096a2', '#79b0b9', '#80a7ac')
    for i in range(25):
        cx, cy = x+(i%5-2)*1.5, (i//5-2)*1.5
        tone = BRASS if i==2 else AZURE if i==22 else ice[(i*7+i//5)%4]
        s.box(cx, cy, .064, 1.46, 1.46, .045, tone)
        s.box(cx-.68, cy, .088, .034, 1.43, .012, LAGOON)
        s.box(cx, cy+.68, .088, 1.43, .034, .012, LAGOON)
        s.cyl(cx, cy, .088, .32, .32, .023, IRON)
        s.cyl(cx, cy, .101, .18, .18, .016, BRASS)
        s.cyl(cx, cy, .129, .30, .30, .049, LAGOON, glow=.35, tag='B100:'+str(1<<i))
        if i%5<4:
            s.cyl(cx+.75,cy,.13,.085,.085,1.52,BRASS,pitch=90,glow=.18,
                  tag='B108:'+str(1<<(4*(i//5)+i%5)))
        if i<20:
            s.cyl(cx,cy+.75,.13,.085,.085,1.52,BRASS,roll=90,glow=.18,
                  tag='B109:'+str(1<<i))
        # Pale inclusions in the ice. The dark breaks follow a different
        # fractured edge on each slab and branch near their widest point.
        for j in range(5):
            fx,fy=rng.uniform(-.47,.47),rng.uniform(-.55,.55)
            s.box(cx+fx,cy+fy,.089,.14+rng.random()*.26,.031,.007,
                  '#b3dae0',yaw=27+rng.random()*10)
        segs=[(-.70,-.29),(-.29,-.08),(.05,-.21),(.23,.20),(.70,.26)]
        a=radians(90*(i%4))
        for j,(u,v) in enumerate([(0,1),(1,2),(2,3),(3,4),(2,5),(3,6)]):
            points=segs+[(.34,-.53),(.07,.49)]
            xa,ya=points[u]
            xb,yb=points[v]
            dx,dy=(xa+xb)/2,(ya+yb)/2
            s.box(cx+dx*cos(a)-dy*sin(a),cy+dx*sin(a)+dy*cos(a),
                  .097+j*.001,hypot(xb-xa,yb-ya)+.049,.078 if j<4 else .04,.012,INK,
                  yaw=degrees(atan2(yb-ya,xb-xa)+a),tag='N101:'+str(1<<i))
    for sign in (-1,1):
        for j in range(-2,3):
            s.box(x+3.89*sign, j*1.52, .07, .22, 1.50, .05, CREMA)
            s.box(x+j*1.52, 3.89*sign, .07, 1.50, .22, .05, CREMA)
        post(s,x+1.28*sign,4.38,2.95,AZURE)
        post(s,x+3.97*sign,-3.95,1.02,WARM)
    # The blue arch is north even when a runner turns around.
    s.box(x,4.38,2.52,2.5,.34,.35,AZURE)
    for sign in (-1,1):
        s.box(x+.65*sign,4.38,2.99,1.78,.51,.19,CREMA,pitch=29*sign)
        s.box(x+1.09*sign,4.15,1.62,.17,.09,1.78,AZURE)
    s.ball(x,4.16,2.60,.53,.12,.53,LAGOON,glow=2,tag='B0:64')
    s.light(x,4.35,2.05,LAGOON,3,.45)
    # The south reel and the winding handle.
    rx, ry = x-1.7,-5.65
    s.hot(71,rx,ry,1.1,'Millpond  /  Safety reel')
    s.box(rx,ry,.39,1.40,.76,.78,CEDAR,solid=True)
    s.box(rx,ry,.73,1.52,.89,.18,PLANK)
    for sign in (-1,1):
        s.box(rx+.58*sign,ry,.93,.19,.5,.60,BRONZE)
        s.cyl(rx+.43*sign,ry,1.19,.89,.89,.078,BRASS,pitch=90)
    for j in range(9):
        s.cyl(rx+(j-4)*.085,ry,1.19,.632,.632,.074,CREMA,pitch=90)
    s.cyl(rx,ry,1.19,.14,.14,1.93,IRON,pitch=90)
    s.box(rx+.93,ry,1.01,.10,.11,.43,BRASS)
    s.cyl(rx+1.07,ry,.84,.09,.09,.33,PLANK,pitch=90)
    arrow(s,x,-4.75,.10,0,BRONZE)
    s.ball(rx,ry,1.61,.19,.19,.16,LAGOON,glow=1,tag='B97:3')
    # A copper listening trumpet mounted on the western sounding drum.
    hx = x-5.65
    s.hot(72,hx,0,1.32,'Millpond  /  Sounding drum')
    s.box(hx,0,.66,1.10,1.10,1.32,BRICK,solid=True)
    for z,r,c in ((.18,1.7,CREMA),(.47,1.52,BRONZE),(.8,1.51,PLANK),
                  (1.14,1.54,BRONZE),(1.33,1.63,BRASS)):
        s.cyl(hx,0,z,r,r,.34,c)
    s.cyl(hx,0,1.53,1.37,1.37,.07,IVORY)
    for j in range(16):
        a=radians(j*22.5)
        s.box(hx+.55*cos(a),.55*sin(a),1.575,.16,.031,.012,INK,yaw=j*22.5)
    s.box(hx+.13,.12,1.6,.64,.06,.035,CRIMSON,yaw=41)
    s.cyl(hx,0,1.64,.2,.2,.08,BRONZE)
    s.cyl(hx+.99,0,.38,.20,.20,1.0,BRONZE,pitch=90)
    s.cone(hx+1.58,0,.38,.69,.69,.63,BRASS,pitch=-90)
    s.cyl(hx+1.89,0,.38,.56,.56,.045,INK,pitch=90)
    s.ball(hx,0,1.79,.21,.21,.21,LAGOON,glow=1,tag='B96:3')
    for j in range(4):
        s.cyl(hx+1.23+j*.04,0,.38,.24,.24,.033,CRIMSON,pitch=90,tag='B0:64')


def litter(s,x,y,i,blue):
    color=AZURE if blue else BRASS
    tag=('R113:' if blue else 'R112:')+str(i)
    def part(dx,dy,z,w,d,h,c):
        s.box(x+dx,y+dy,z,w,d,h,c,tag=tag)
    part(0,0,.43,1.08,1.09,.28,color)
    part(0,0,.59,.83,.92,.10,IVORY)
    part(0,.31,.71,.72,.26,.14,CREMA)
    part(0,-.13,.655,.42,.11,.028,CRIMSON)
    part(0,-.13,.66,.10,.41,.029,CRIMSON)
    for sign in (-1,1):
        part(.48*sign,0,.61,.10,1.38,.13,color)
        part(.35*sign,0,.27,.15,1.19,.14,IRON)


def slip(s):
    x=32
    s.box(x,0,.10,7.8,7.8,.2,CEDAR,solid=True)
    # Wheels remain inside a timber kerb, away from both sets of foot plates.
    for j in (-1,1):
        s.box(x+3.81*j,0,.30,.18,7.8,.44,PLANK,solid=True)
        s.box(x,3.81*j,.30,7.8,.18,.44,PLANK,solid=True)
        post(s,x+3.91*j,3.91,1.89,AZURE if j==1 else WARM)
        post(s,x+3.91*j,-3.91,.88,WARM)
        s.ball(x+3.91*j,3.91,2.94,.39,.39,.39,LAGOON,glow=1,tag='B0:128')
    for i in range(25):
        cx,cy=x+(i%5-2)*1.47,(i//5-2)*1.47
        color=BRASS if i==20 else AZURE if i==24 else PLANK if i%2 else OAK
        s.box(cx,cy,.19,1.42,1.42,.09,color)
        for k in (-1,1):
            s.box(cx+.32*k,cy,.239,.052,1.47,.018,IRON)
            s.box(cx,cy+.32*k,.242,1.47,.051,.018,IRON)
        if i in (5,9,12):
            s.cyl(cx,cy,.45,1.06,1.06,.46,IRON)
            s.cyl(cx,cy,.71,.71,.71,.13,BRONZE)
            s.cyl(cx,cy,.80,.96,.96,.14,IRON)
        else:
            litter(s,cx,cy,i,False)
            litter(s,cx,cy,i,True)
        if i in (20,24):
            s.box(cx,3.80,.77,1.35,.15,.89,color)
            for sign in (-1,1):
                s.box(cx,3.80+.10*sign,.82,.52,.05,.11,IVORY)
                s.box(cx,3.80+.11*sign,.82,.11,.05,.52,IVORY)
    s.light(x,3.90,2.11,WARM,5,.62)
    for j,title in enumerate(('North','East','South','West','Same','Opposite')):
        px,py=(28.1+j*2.6,-5.4) if j<4 else (30+(j-4)*4,5.4)
        s.hot(81+j,px,py,.16,'Twin Slip  /  '+title)
        s.cyl(px,py,.055,2.04,2.04,.067,BRONZE)
        s.cyl(px,py,.09,1.88,1.88,.02,INK)
        s.cyl(px,py,.108,1.89,1.89,.01,LAGOON,glow=.55,tag='B116:'+str(1<<j))
        s.cyl(px,py,.117,1.62,1.62,.02,CEDAR)
        if j<4:
            arrow(s,px,py,.14,-j*90,BRASS,1.30)
        else:
            arrow(s,px-.33,py,.14,0,BRASS,.85)
            arrow(s,px+.33,py,.14,0 if j==4 else 180,AZURE,.85)


def build(s):
    pond(s)
    slip(s)
