"""Street frontages and neighbourhoods beyond Vespera's old market.

The street side of a house is always the local plane y=0. The moulded wall
projects ahead of the core, which gives the doors and windows physical depth
without a separate collider for each architectural detail.
"""
from math import pi, cos, sin, radians, degrees, atan2, hypot, sqrt
from random import Random

import architecture as art
import castle as city
import botany


def _plane(f,x,y,z,w,h,col):
    a,b=x-w/2,x+w/2
    f.face([(a,y,z),(b,y,z),(b,y,z+h),(a,y,z+h)],col)


def _ledge(f,x,y,z,w,d,h,col):
    """Lintel, sill or balcony edge, with the hidden back face omitted."""
    l,r=x-w/2,x+w/2
    a,b,c,e=(l,y,z),(r,y,z),(r,y,z+h),(l,y,z+h)
    A,B,C,E=(l,y+d,z),(r,y+d,z),(r,y+d,z+h),(l,y+d,z+h)
    for q in ((a,b,c,e),(b,B,C,c),(A,a,e,E),(e,c,C,E),(b,a,A,B)):
        f.face(q,col)


def _window(f,shade,open_,small=False):
    """Recessed painted casement with an arched transom and swinging shutters."""
    if small:
        _plane(f,0,-.025,.11,1.16,1.68,'#2f2926')
        _ledge(f,0,-.187,0,1.5,.205,.134,'#e8d5b1')
        _ledge(f,0,-.158,1.775,1.414,.181,.145,'#e8d5b1')
        for side in (-1,1):
            _plane(f,side*.33,-.056,.17,.578,1.611,shade)
            for z in (.35,1.52):
                _plane(f,side*.33,-.063,z,.6,.064,'#413b30')
        return
    # The lower section is separated from the fanlight by a marble transom.
    _plane(f,0,-.037,.076,1.255,1.693,'#262524')
    for s in (-1,1):
        _plane(f,s*.299,-.04,.155,.534,1.481,'#454748')
        _ledge(f,s*.685,-.133,.082,.143,.143,1.656,'#e7d6bb')
    for z in (.64,1.106):
        _plane(f,0,-.061,z,1.181,.053,'#261f1b')
    _ledge(f,0,-.14,1.631,1.429,.171,.103,'#c1a887')
    _ledge(f,0,-.265,0,1.726,.292,.143,'#ebddbd')
    fan=[(.618*cos(i*pi/10),-.067,1.721+.523*sin(i*pi/10)) for i in range(11)]
    f.face(fan,'#332d28')
    arch=f.loop(fan)
    f.join(arch,f.loop([(.78*cos(i*pi/10),-.154,1.721+.687*sin(i*pi/10))
                       for i in range(11)],'#e8d5b1'),False,True)
    for i in range(1,6):
        a=i*pi/6
        f.face([(.598*cos(a-.042),-.081,1.71+.514*sin(a-.042)),
                (.598*cos(a+.042),-.081,1.71+.514*sin(a+.042)),(0,-.081,1.721)],'#a68c74')
    for s in (-1,1):
        # Shutters stand away from the wall to catch the light.
        x=s*.612
        end=x+s*.578 if open_ else x-s*.592
        y=-.297 if open_ else -.163
        a,b=(x,-.153,.169),(end,y,.169)
        c,e=(x,-.153,1.597),(end,y,1.597)
        f.face([a,b,e,c],shade)
        f.face([c,e,b,a],shade)
        for z in (.239,.351,1.368,1.481):
            points=[(x,-.163,z),(end,y-.011,z),(end,y-.011,z+.057),(x,-.163,z+.057)]
            f.face(points if x<end else points[::-1],'#423830')
        for j in range(7):
            za=.501+j*.113
            x0=x*.913+end*.087
            x1=x*.085+end*.915
            points=[(x0,-.179,za),(x1,y-.017,za),(x1,y-.017,za+.031),(x0,-.179,za+.031)]
            f.face(points if x0<x1 else points[::-1],'#403b30')


def _portal(f):
    # Round timber door with individual planks, iron bolts and a dressed surround.
    for j in range(14):
        x0=-.992+j/7
        x1=x0+.133
        f.face([(x0,-.09,.113),(x1,-.09,.113),
                (x1,-.09,2.35+sqrt(1-x1*x1)),(x0,-.09,2.35+sqrt(1-x0*x0))],
               ('#804d32','#724531','#6c3c29','#814d32')[j%4])
    for s in (-1,1):
        _ledge(f,1.138*s,-.242,.084,.314,.26,2.278,'#ead7b8')
        _ledge(f,1.139*s,-.269,2.241,.42,.31,.166,'#eddcc2')
        _ledge(f,1.139*s,-.269,.026,.43,.32,.296,'#c2a887')
        for z in (.37,1.548,2.206):
            _ledge(f,s*.534,-.139,z,.841,.07,.098,'#302726')
        _plane(f,s*.178,-.145,1.081,.172,.184,'#bb8a56')
    for j in range(13):
        a,b=pi*j/13,pi*(j+1)/13
        shade=('#e8d5b1','#d5c4a4','#dfcfae')[j%3]
        def v(angle,r,y):
            return (r*cos(angle),y,2.351+r*sin(angle))
        k=1.387 if j==6 else 1.293
        y=-.321 if j==6 else -.24
        f.face([v(a,.99,y),v(a,k,y),v(b,k,y),v(b,.99,y)],shade)
        f.face([v(a,.99,-.071),v(a,.99,y),v(b,.99,y),v(b,.99,-.071)],'#b4a087')
        f.face([v(a,k,y),v(a,k,.006),v(b,k,.006),v(b,k,y)],'#dbc39c')
    _ledge(f,0,-.412,.008,2.64,.467,.127,'#c8b596')


def _lintels(f):
    """Corbelled roofline of the smaller houses."""
    for i in range(9):
        _ledge(f,(i-4)*.543,-.138,0,.176,.256,.263,'#cbb899')
    _ledge(f,0,-.301,.236,5,.499,.219,'#e9d6b9')
    _ledge(f,0,-.244,.183,4.929,.362,.084,'#9c8263')


def _roof(f):
    a,b,c,d=(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)
    i,j=(-.224,0,1),(.224,0,1)
    f.face([a,b,j,i])
    f.face([b,c,j])
    f.face([c,d,i,j])
    f.face([d,a,i])
    lower=[(x,y,-.112) for x,y,z in (a,b,c,d)]
    f.join(f.loop(lower,art.SHADE),f.loop((a,b,c,d),art.RIM))
    f.face(lower[::-1],art.DARK)
    for p,q in ((a,i),(b,j),(c,j),(d,i),(i,j)):
        f.branch(p,q,.023,.023,'#f0c8a4',5)


def _awning(f):
    # A single shaded sail with a softened curl at the lower edge.
    rings=[]
    for j in range(7):
        row=[]
        v=j/6
        for i in range(17):
            u=i/16
            row.append((u-.5,-v,1-.59*v-.176*sin(pi*v)+.036*cos(8*pi*u)))
        rings.append(f.loop(row))
    f.loft(rings,False,True)
    edge=f.loop([(i/16-.5,-1.04,.124+.079*cos(i*pi/2)) for i in range(17)])
    f.join(rings[-1],edge,False,True)
    for a,b,c in list(f.i):
        f.face([f.p[c],f.p[b],f.p[a]],'#e0cfaa')


def _facade(t,w,h,seed,door,detail=1):
    rng=Random(seed)
    count=max(2,round(w/3.79))
    levels=max(1,int((h-.88)/3.54))
    shade=('#3b584b','#68442e','#783934','#345e64')[seed%4]
    for i in range(count):
        x=w*((i+.5)/count-.5)
        for floor in range(levels):
            z=.908+3.47*floor
            if floor==0 and i==count//2 and door:
                art.place(t,'timber_portale',_portal,x,0,.018,1,1,1,'ffffff')
                continue
            small=not detail or floor>=2
            fmt='timber_finestra'+shade[1:]+'_'+str(int(small))
            is_open=rng.random()<.746
            art.place(t,fmt+str(int(is_open)),lambda f:_window(f,shade,is_open,small),
                      x,0,z,1,1,1,'ffffff')
    if detail:
        art.place(t,'stone_dentelli',_lintels,0,0,h-.418,w*.2,1,1,'ffffff')
    if seed%5==0 and door:
        art.place(t,'cloth_shade',_awning,0,0,3.834,w*.861,1.569,1.201,
                  ('dda157','9c4641','457876','e7d0a9')[seed%4])
    elif detail and seed%3==1:
        # An iron balcony shelters the room below. Flower pots cast soft shadows.
        x=w*((count//2+.5)/count-.5)
        t.b(x,-.529,4.149,2.998,1.13,.241,city.IVORY)
        t.b(x,-.979,5.14,2.82,.079,.086,city.FOOT)
        for j in range(9):
            t.b(x+(j-4)*.342,-.977,4.691,.041,.046,.883,city.FOOT)
        for s in (-1,1):
            t.b(x+s*1.368,-.537,5.14,.086,.962,.086,city.FOOT)
        art.ivy(t.at(x+1,-1.044,4.268),1.08,1.139)
    if detail and seed%3==2:
        art.ivy(t.at(w*.362,-.284,h-.25),1.901,h*.467)


def house(t,w,d,h,seed,*,side_windows=False,rear=True):
    """One compact terrazzo house. Its solid footprint is exactly w by d."""
    wall=(city.PEACH,city.OCHRE,city.CREAM,city.MINT,city.ROSE,city.UMBER)[seed%6]
    t.b(0,d*.5,h*.5,w,d,h,wall,hard=True)
    t.b(0,d*.5,.44,w+.103,d+.103,.879,city.STONE)
    t.b(0,d*.5,h-.213,w+.422,d+.434,.412,city.IVORY)
    t.b(0,d*.5,3.971,w+.194,d+.194,.168,city.ASHLAR)
    for x in (-1,1):
        t.b(x*(w/2-.23),-.067,h*.49,.471,.194,h*.976,city.ASHLAR)
    art.place(t,'roof_casale',_roof,0,d*.5,h,max(w,d)+.88,min(w,d)+1.04,
              min(w,d)*.261,'ba5535',a=90 if d>w else 0)
    if seed%3:
        t.b(.232*w,.435*d,h+1.143,.957,1.172,3.021,city.UMBER)
        t.b(.232*w,.435*d,h+2.747,1.19,1.37,.348,city.IVORY)
    _facade(t,w,h,seed,True)
    if rear:
        _facade(t.at(0,d,0,180),w,h,seed+142,False,0)
    if side_windows:
        for i in (-1,1):
            _facade(t.at(i*w*.5,d*.5,0,90*i),d,h,seed+i+99,False,0)


def _round_gate_leaf(f):
    """Pair of iron-bound leaves shaped to meet the arch above the lock."""
    for j in range(26):
        l=-1+j/13+.001
        r=l+1/13-.002
        za=sqrt(max(.0001,1-l*l))
        zb=sqrt(max(.0001,1-r*r))
        col=('#654532','#6e4930','#583d2e','#725039')[j%4]
        f.face([(l,-.501,0),(r,-.501,0),(r,-.501,zb),(l,-.501,za)],col)
        f.face([(l,.501,za),(r,.501,zb),(r,.501,0),(l,.501,0)],col)
        f.face([(l,-.501,za),(r,-.501,zb),(r,.501,zb),(l,.501,za)],'#684b38')
    for s in (-1,1):
        _plane(f,s*.384,-.514,.104,.608,.047,'#332e28')


def _ducal_seal(f):
    for s in (-1,1):
        pts=[(x*s,-.071,z) for x,z in ((0,.01),(.76,.59),(.94,1.26),(.87,1.92),(.23,2.05),(0,1.91))]
        f.face(pts if s>0 else pts[::-1],'#cca258')
        pts=[(x*s,-.084,z) for x,z in ((0,.14),(.68,.63),(.85,1.28),(.79,1.84),(.26,1.96),(0,1.84))]
        f.face(pts if s>0 else pts[::-1],'#782f34')
        pts=[(x*s,-.095,z) for x,z in ((0,.74),(.405,.74),(.602,1.464),(.246,1.133),(0,1.603))]
        f.face(pts if s>0 else pts[::-1],'#eebd70')
    _plane(f,0,-.098,.571,.826,.096,'#e4aa4d')


def _balcony(t,w,z,d=1.6):
    """The duke's loge. The stone lip is below the actor's feet."""
    art.cornice(t,z-.538,w,d,.538)
    for side in (-1,1):
        t.b(side*(w*.5-.13),0,z+.399,.261,d,.8,city.IVORY)
        t.e(side*(w*.5-.13),-.41*d,z+.959,.408,.408,.408,city.GOLD)
        t.stroke(w*.31*side,z-.49,w*.392*side,z-1.452,.2,.311,.418,city.ASHLAR)
    t.b(0,-.41*d,z+.118,w,.176,.236,city.IVORY)
    for x in (-.316,.316):
        city.pennant(t.at(w*x,-.53*d,z+.183),.856,2.36,city.RED,False)


def gateway(t,bit,main=False,side_gate=False):
    """A 7.6 m passage through a masonry arcade.

    Only the actual closed gate collides dynamically. All decorative ironwork
    follows that exact bit, so the trap cannot become an invisible wall.
    """
    opening=7.6
    leafheight=4.436
    st=city.IVORY
    for side in (-1,1):
        x=side*4.81
        t.b(x,-.326,4.62,2.095,1.56,9.24,city.STONE,hard=True)
        for y in (-1.118,.477):
            city.column(t.at(x,y),leafheight+.085,.89,False)
        art.cornice(t.at(x,-.33),4.412,2.36,1.994,.326)
        for z in (1.42,3.93,7.72):
            t.b(x,-.371,z,2.29,1.767,.229,city.ASHLAR)
        city.lamp(t.at(x,-1.711),2.97,big=.889)
        t.b(x,-1.531,2.909,.762,.723,.167,city.ORE)
        city.pennant(t.at(x,-1.297,8.28),1.122,3.162,
                     city.RED if bit in (1,16) else city.TEAL,False)
    city.arch(t.at(0,-.369),8.631,leafheight,8.05,1.838,1.07,st,False,True)
    art.cornice(t.at(0,-.336),8.181,12.364,2.791,.977)
    if main:
        _balcony(t.at(0,-2.194),6.849,9.44,2.425)
        t.b(0,.063,11.783,11.662,2.339,5.398,city.OCHRE)
        for x in (-4.08,-2.06,0,2.06,4.08):
            city.lancet(t.at(x,-1.105,9.557),1.18,3.959,x!=0,True)
        art.pediment(t.at(0,-1.031,14.17),12.891,3.58,2.837)
        art.roof(t.at(0,.093),11.64,3.17,14.423)
        art.place(t,'metal_seal',_ducal_seal,0,-2.132,14.714,.873,1,.873,'ffffff')
    else:
        art.pediment(t.at(0,-.343,9.031),12.466,3.13,3.953)
        art.place(t,'metal_seal',_ducal_seal,0,-1.212,9.529,.74,1,.74,'ffffff')
    # A single static collision shape represents the main oak leaves.
    tag='N216:'+str(bit)
    s=t.s
    def piece(x,y,z,w,d,h,col,solid=False,p=0):
        s.box(*t.p(x,y,z),w,d,h,'#'+col,yaw=t.a,pitch=p,solid=solid,tag=tag)
    piece(0,0,leafheight*.5,opening+.157,.412,leafheight,city.BEAM,True)
    for j in range(18):
        piece((j-8.5)*.423,0,leafheight*.5,.403,.449,leafheight,
              city.WOOD if j%3 else city.ORE)
    for sign in (-1,1):
        for z in (.424,1.912,3.977):
            piece(1.948*sign,0,z,3.591,.541,.176,city.FOOT)
        piece(1.911*sign,0,2.205,4.31,.483,.18,city.BEAM,p=sign*42)
        piece(.111*sign,0,2.152,.173,.53,4.291,city.ORE)
        piece(0,sign*.34,2.088,1.047,.199,1.047,city.GOLD,p=45)
        piece(0,sign*.455,2.088,.771,.107,.771,city.FOOT,p=45)
        piece(0,sign*.536,2.21,.256,.096,.266,city.GOLD)
        piece(0,sign*.538,1.987,.109,.098,.291,city.GOLD)
    form=art.Form()
    if 'm:timber_gate' not in s.meshes:
        _round_gate_leaf(form)
        s.define('timber_gate',form.p,form.i,form.c)
    s.mesh('timber_gate',*t.p(0,0,leafheight),3.858,.446,3.264,
           '#ffffff',yaw=t.a,tag=tag)


def partition(t,start,end,height,thick=.67,stone=False):
    """Solid boundary with a returned cornice, capped piers and an upper frieze."""
    dx,dy=end[0]-start[0],end[1]-start[1]
    w=hypot(dx,dy)
    r=t.at((end[0]+start[0])*.5,(end[1]+start[1])*.5,0,degrees(atan2(dy,dx)))
    r.b(0,0,height*.5,w+.125,thick,height,city.STONE if stone else city.ASHLAR,hard=True)
    r.b(0,0,height+.011,w+.218,thick+.217,.193,city.IVORY)
    steps=max(1,round(w/5.7))
    for i in range(steps):
        x=w*((i+.5)/steps-.5)
        r.b(x,0,height*.511,.742,thick+.185,height*1.022,city.STONE)
        r.b(x,0,height+.183,.873,thick+.326,.257,city.IVORY)
    if height>2.44:
        for z in (.646,height-.549):
            r.b(0,0,z,w+.153,thick+.097,.201,city.IVORY)


def borders(t):
    """Close every road except the seven passages guarded by five lock bits."""
    # South city, then the two canal wards, then the north terrace.
    for side in (-1,1):
        city.railing(t.at(side*65.25,-77.09,0,side*90),90.57)
        city.railing(t.at(side*65.25,45.15,0,side*90),26.67)
        city.railing(t.at(side*115.25,0,0,side*90),64.97)
        for y in (-32.25,32.25):
            city.railing(t.at(side*90.22,y),50.51)
        # Curved porticos break up the ward boundaries. Every joint overlaps.
        partition(t,(side*5.4,-58),(side*65.11,-58),3.611,.851,True)
        partition(t,(side*65,-32.23),(side*65,-5.4),2.744,.791,True)
        partition(t,(side*65,5.4),(side*65,32.23),2.744,.791,True)
        gateway(t.at(side*65,0,0,-side*90),2 if side<0 else 4,side_gate=True)
        # High Ward bend leaves the Star signal on the approach side.
        partition(t,(side*65.24,12),(side*37.36,12),1.48)
        partition(t,(side*26.65,12),(side*16,12),1.48)
        partition(t,(side*16,12),(side*16,19),1.48)
        partition(t,(side*16,19),(side*5.41,19),1.48)
        gateway(t.at(side*32,12),8)
        partition(t,(side*11.35,31),(side*5.42,31),2.76)
        partition(t,(side*11.35,31),(side*11.35,58.22),1.37)
    gateway(t.at(0,-58),1,main=True)
    gateway(t.at(0,19),8)
    gateway(t.at(0,31),16)
    city.railing(t.at(0,-122.25,0,180),130.47)
    city.railing(t.at(0,58.25),130.47)
    # Speaker's platform bolted onto the northern cable gantry.
    _balcony(t.at(0,43.42),6.224,7.55,1.753)
    for side in (-1,1):
        t.b(side*2.49,44.11,6.744,.276,.437,1.451,city.BEAM)


def south(t):
    """Southgate pilgrimage road and alleys leading towards the repair yards."""
    u=t.at(0,-70)
    for side in (-1,1):
        for x,y in ((16.2,-21.8),(56.2,-4.11),(28.13,-39.22),(24.72,.93)):
            v=u.at(x*side,y)
            botany.blossom(v.s,v.x,v.y,5.8,v.z)
            v.b(0,0,.336,.36,.36,.672,city.BEAM,hard=True)
    u.b(0,-20,-1.5,130.57,64,3,city.FLAG,hard=True)
    rng=Random(982)
    city.road(u,(0,-52),(0,12),8.61,rng,h=.023)
    city.road(u,(-60,-20),(60,-20),7.18,rng,h=.009)
    city.road(u,(-54,-5),(54,-5),4.232,rng,h=.016)
    for side in (-1,1):
        city.road(u,(side*32,-44),(side*32,10),5.12,rng,h=.013)
        city.road(u,(side*6,-33),(side*31,-20),4.49,rng,h=.02)
        city.paving(u.at(side*32,-20),8,city.RED if side<0 else city.TEAL)
        city.fountain(u.at(side*20.3,-19))
        house(u.at(side*16.35,-40.89,0,-side*90),13.65,8.8,12.22,4+side,side_windows=True)
        house(u.at(side*10.75,-45.21,0,180),10.42,8.34,9.14,7+side)
        house(u.at(side*33.18,-41.17,0,180),14.14,9.37,11.88,51+side)
        house(u.at(side*49.26,-42.9,0,180),13.14,8.91,8.58,37+side)
        house(u.at(side*59.99,-34.68,0,-90*side),10.21,8.33,12.57,76+side)
        city.market(u.at(side*16.7,-28.17,0,side*19),city.TEAL if side<0 else city.RED,1)
        city.handcart(u.at(side*19.82,-35.33,0,side*29),city.ROSE)
        for i in range(4):
            house(u.at(side*(11.74+13.41*i),6.91),10.926,4.799,8.543+3.7*(i%2),
                  31+side+i,side_windows=True,rear=False)
        city.laundry(u.at(side*16.43,-25.41,7.12),15.58,True)
        for x in (8.64,24.22):
            u.b(side*x,-25.41,3.571,.188,.182,7.142,city.WOOD,hard=True)
        for y in (-39,-27,-11,2):
            city.cypress(u.at(side*57.86,y),7.46+.47*cos(y))
    city.via_del_sole(u)
    city.smithy(u)
    city.basilica(u)
    house(u.at(0,-49.31,0,180),10.46,7.691,12.18,2)


def canals(t):
    """The low eastern and western wards flank the glass and mirror workshops."""
    rng=Random(603)
    for side in (-1,1):
        t.b(side*90.18,0,-1.5,49.89,64.38,3,city.FLAG,hard=True)
        city.road(t,(side*65,0),(side*114,0),5.65,rng,h=.013)
        for x in (78,109):
            city.road(t,(side*x,-29),(side*x,29),4.888,rng,h=.019)
        city.paving(t.at(side*95,0),8.208,city.TEAL,raised=.023)
        for sign in (-1,1):
            for x in (73.42,87.26,100.1,111.63):
                house(t.at(x*side,20.37*sign,0,0 if sign>0 else 180),
                      11.743 if x<110 else 8.201,8.794,8.213+(int(x)%2)*3.763,
                      int(x)+sign+side*3,rear=False)
            # Water is a shallow runnel bound by two upstands. Two bridges
            # leave unbroken paths from the workshop to the residential quay.
            a=t.at(93.36*side,9.781*sign)
            a.b(0,0,.024,23.36,2.594,.087,city.WATER)
            for j in (-1,1):
                a.b(0,j*1.321,.328,23.714,.378,.656,city.STONE,hard=True)
                a.b(0,j*1.321,.713,23.811,.518,.127,city.IVORY)
                a.b(j*11.762,0,.343,.411,2.59,.686,city.STONE,hard=True)
            for x in (83.31,88.43,99.91,103.38):
                city.potted(t.at(x*side,sign*16.713),city.ROOF)
            city.laundry(t.at(92*side,18.4*sign,7.522),19.81,True)
            for x in (82.095,101.905):
                t.b(side*x,18.4*sign,3.812,.231,.23,7.624,city.BEAM,hard=True)
            for x in (72.9,112.31):
                city.cypress(t.at(side*x,sign*10.938),7.51)
        city.lamppost(t.at(81*side,-4.22),city.TEAL)
        city.lamppost(t.at(81*side,4.22),city.RED)


def commons(t):
    for side in (-1,1):
        for j,x in enumerate((30.93,44.36,56.73)):
            house(t.at(x*side,-13.82,0,180),11.641,10.176,8.26+3.74*(j%2),
                  18+j+side,side_windows=True)
        house(t.at(47.4*side,-32.96),12.91,7.117,8.414,8+side)
        city.fountain(t.at(50*side,-1))
        city.market(t.at(33.61*side,-29.55,0,180),city.TEAL,1)
        city.market(t.at(56.424*side,-4.586),city.RED,0)
        city.handcart(t.at(40.1*side,5.61,0,side*15),city.TEAL)
        city.laundry(t.at(42.36*side,-13.79,6.96),13.714,True)
        for x in (22,36.43,48.66,60.28):
            city.cypress(t.at(side*x,-30.316),5.42+2.017*cos(x))


def build(t):
    borders(t)
    south(t)
    canals(t)
    commons(t)
