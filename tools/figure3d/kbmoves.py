"""The kettlebell app's moves on the 3D figure. The working side is the LEFT here; the app flips the picture for the right.
seg: one (seconds, u -> pose key) per keyframe in the app's own list, so the figure stays in step with the voice calls.
cam: azimuth, distance, camera height, look-at height, look-at y."""
import math
cos=lambda u:.5-.5*math.cos(math.pi*u)
# quick out of the hike and back into it, but always slowing to a stop before turning round, or the figure jolts
snap=lambda u:cos(1-(1-u)**1.5)
drop=lambda u:cos(u**1.5)
sn=lambda d:math.sin(math.radians(d));cs=lambda d:math.cos(math.radians(d))
MOVES={}
def phase(mv,t):
    for d,f in mv['seg']:
        if t<d: return f(t/d)
        t-=d
    return mv['seg'][-1][1](1)
def go(a,b,e=cos): return lambda u:a+(b-a)*e(u)
def tween(keys,p):
    """keys: [(position, {name: tuple})]; a smooth curve through them (Catmull-Rom)"""
    i=max(0,min(len(keys)-2,next((j-1 for j,(q,_) in enumerate(keys) if q>p),len(keys)-2)))
    (p1,a),(p2,b)=keys[i],keys[i+1];h=p2-p1;u=min(1,max(0,(p-p1)/h));o={}
    for k in a:
        v=[]
        for c in range(len(a[k])):
            x1,x2=a[k][c],b[k][c]
            m1=(x2-keys[i-1][1][k][c])/(p2-keys[i-1][0]) if i>0 else (x2-x1)/h
            m2=(keys[i+2][1][k][c]-x1)/(keys[i+2][0]-p1) if i+2<len(keys) else (x2-x1)/h
            # no overshoot: flat at a turning point, and never steeper than three times the step
            s=(x2-x1)/h
            m1=0 if m1*s<=0 else math.copysign(min(abs(m1),3*abs(s)),s);m2=0 if m2*s<=0 else math.copysign(min(abs(m2),3*abs(s)),s)
            v.append(x1*(2*u**3-3*u*u+1)+h*m1*(u**3-2*u*u+u)+x2*(3*u*u-2*u**3)+h*m2*(u**3-u*u))
        o[k]=tuple(v)
    return o
K=lambda base,**kw:{**base,**kw}
STAND=.932;FZ=.074

def foot(A,sd,ball,yaw,pitch,pole,flat=True):
    """places a foot by the ball of the foot, heel lifted by `pitch` degrees, toes staying flat"""
    A.leg(sd,tuple(A.ankle_for(ball,yaw,pitch)),yaw=yaw,pitch=pitch,pole=pole)
    if flat: A.toes(sd,yaw,min(14,pitch*.25))     # tucked toes press down a little

def bell_from_hands(A,g,d):
    x=A.Vector((1,0,0));z=-d;A.bell_at(g+d*A.BAR,__import__('mathutils').Matrix((x,z.cross(x),z)).transposed().to_quaternion())

# ---- two-hand swing: the hips lead, the arms follow
def hinge(A,h,ax=.205):
    """h: 0 folded at the bottom of the hike, 1 standing tall"""
    b=1-h
    A.torso((0,-.004+.225*b,STAND-.150*b),-2+64*b,1+60*b,34*b)
    for sd in('.L','.R'): A.leg(sd,(ax,0,FZ),yaw=14,pole=(.16,-1,0))
hips=lambda e:1-(1-e)**1.7
def swing2(A,e):
    hinge(A,hips(e));V=A.Vector
    f=-50+134*e;s=(A.shoulder('.L')+A.shoulder('.R'))/2
    d=V((0,-sn(f),-cs(f)));pn=V((0,cs(f),-sn(f)))
    g=V((0,s.y,s.z))+d*(.612-.03*(1-e))
    for sd in('.L','.R'):
        w=g-d*(A.KNUCK+.010)-pn*.030;A.arm(sd,(.040,w.y,w.z),(.7,.5,-.5),d,pn,curl=1,thumb=1)
    bell_from_hands(A,g,d)
MOVES['swing2']=dict(seg=[(.55,go(0,1,snap)),(.6,go(1,0,drop))],pose=swing2,cam=(112,4.7,1.25,.88,-.22),fixed=['foot.L','foot.R'],
    primary=['glutes','hams'],secondary=['lowback','abs'])

# ---- goblet squat
MOVES['gobsquat']=dict(seg=[(1,go(0,1)),(1,go(1,0))],pose=lambda A,s:A.goblet_pose(s),cam=(46,4.4,1.2,.87,-.02),fixed=['foot.L','foot.R'],
    primary=['quads','glutes'],secondary=['adductors','abs'])

# ---- push-up: one straight line that turns about the toes
def pushup(A,s):
    """s: 0 arms straight, 1 chest just off the floor"""
    V=A.Vector;toe=(.085,.72,.052);sh_z=.590-.385*s
    pit=66+4*s;an=A.ankle_for(toe,2,pit);al=math.asin((sh_z-an.z)/1.335);an.x=0
    d=V((0,-math.cos(al),math.sin(al)));hip=an+d*(A.LEN['thigh']+A.LEN['shin'])*.9985
    ln=90-math.degrees(al)
    A.torso(tuple(hip),ln,ln,ln-14)
    for sd in('.L','.R'): foot(A,sd,toe,2,pit,(.05,-.25,-1))
    y=A.ankle_for(toe,2,66).y-1.335*math.cos(math.asin((.590-.160)/1.335))
    for sd in('.L','.R'): A.arm(sd,(.250,y+.05,.052),(.75*s+.25,1,.15),(.10,-1,-.02),(0,0,-1),curl=.06,thumb=-1.2)
    A.bell_at(V((0,0,-3)),A.Quaternion())
MOVES['pushup']=dict(seg=[(.8,go(0,1)),(.8,go(1,0))],pose=pushup,bell=False,cam=(46,4.1,.62,.34,-.02),fixed=['toe3-1.L','toe3-1.R','wrist.L','wrist.R'],
    primary=['chest','triceps'],secondary=['delts','abs'])

# ---- clean, squat, press (one arm)
SQ=lambda s:dict(hip=(-.004+.197*s+.02*math.sin(math.pi*s),STAND-.462*s),lean=(-2+33*s,1+25*s,6*s))   # starts exactly where hinge() ends
HANG=dict(w=(-.150,.300,-.330),pole=(.6,.6,-.3),fd=(0,.62,-.78),pn=(-.25,.78,.62),flip=(0,))
RACK=dict(w=(-.062,-.165,-.075),pole=(.35,-.15,-1),fd=(-.22,-.12,1),pn=(-.80,.60,-.05),flip=(122,))
OVER=dict(w=(.012,.012,.520),pole=(1,-.35,0),fd=(-.02,.02,1),pn=(-.45,-1,0),flip=(122,))
FREE_BACK=dict(fw=(.17,.26,-.42),ff=(.15,.45,-.9));FREE_SIDE=dict(fw=(.20,-.09,-.455),ff=(.10,-.22,-1));FREE_FWD=dict(fw=(.18,-.36,-.27),ff=(.05,-.9,-.35))
CL=[(0,K(HANG,**FREE_BACK)),(.48,dict(w=(-.075,-.290,-.375),pole=(.8,.6,-.35),fd=(-.05,-.55,-.85),pn=(-.55,.70,-.45),flip=(24,),fw=(.20,.03,-.47),ff=(.12,.1,-1))),
    (.77,dict(w=(-.045,-.255,-.200),pole=(.75,.25,-.7),fd=(-.12,-.80,.35),pn=(-.85,.25,-.35),flip=(74,),**FREE_SIDE)),(1,K(RACK,**FREE_SIDE))]
csnap=lambda u:cos(1-(1-u)**1.15)          # gentler than the swing: the bell also has to turn over the wrist
cdrop=lambda u:cos(u**1.15)
def one_arm(A,k):
    kind,e=k
    if kind=='clean': hinge(A,hips(e));p=tween(CL,e)
    else:
        s=e if kind=='squat' else 0;q=SQ(s);A.torso((0,)+q['hip'],*q['lean'])
        for sd in('.L','.R'): A.leg(sd,(.205,0,FZ),yaw=14+6*s,pole=(.16+.18*s,-1,0))
        p=tween([(0,K(RACK,**FREE_SIDE)),(1,K(RACK,**FREE_FWD))],e) if kind=='squat' else tween([(0,K(RACK,**FREE_SIDE)),(.45,dict(w=(.070,-.120,.180),pole=(.8,-.35,-.8),fd=(-.10,-.08,1),pn=(-.70,-.35,0),flip=(122,),**FREE_SIDE)),(1,K(OVER,**FREE_SIDE))],e)
    s=A.shoulder('.L');A.arm('.L',(s.x+p['w'][0],s.y+p['w'][1],s.z+p['w'][2]),p['pole'],p['fd'],p['pn'],curl=1,thumb=1,clav=14*e if kind=='press' else 0)
    A.bell_in_hand('.L',p['flip'][0])
    s=A.shoulder('.R');A.arm('.R',(-s.x+p['fw'][0],s.y+p['fw'][1],s.z+p['fw'][2]),(.5,1,-.1),p['ff'],(-1,.1,.05),curl=.4,thumb=.4)
seg_=lambda kind,a,b,e=cos:lambda u:(kind,a+(b-a)*e(u))
MOVES['x_csp']=dict(seg=[(.6,seg_('clean',0,1,csnap)),(.8,seg_('squat',0,1)),(.8,seg_('squat',1,0)),(.6,seg_('press',0,1)),(.6,seg_('press',1,0)),(.5,seg_('clean',1,0,cdrop))],
    pose=one_arm,cam=(48,5.7,1.45,1.10,-.05),fixed=['foot.L','foot.R'],primary=['glutes','quads','delts.L'],secondary=['hams','triceps.L','abs'])

# ---- Turkish get-up: 0 lying, 1 elbow, 2 hand, 3 half-kneeling, 4 standing. The left foot stays put until the end
FY=-.30                                   # the planted left foot
G=[(0,dict(hip=(0,.26,.115),spine=(-90,-90,-78),yaw=(0,),roll=(0,),ll=(.04,-.25,1),rb=(.26,-.72,.202),rf=(6,-78),rp=(.0,-.25,1),rw=(.52,.52,.050),re=(.4,.8,.25),rfd=(.65,-.75,0),rpn=(0,0,-1))),
   (.5,dict(hip=(0,.26,.115),spine=(-70,-68,-52),yaw=(9,),roll=(10,),ll=(.06,-.4,1),rb=(.26,-.72,.202),rf=(6,-78),rp=(.0,-.25,1),rw=(.50,.42,.050),re=(.3,1,-.25),rfd=(.50,-.85,0),rpn=(0,0,-1))),
   (1,dict(hip=(0,.26,.115),spine=(-52,-44,-26),yaw=(17,),roll=(16,),ll=(.08,-.5,1),rb=(.26,-.72,.202),rf=(6,-78),rp=(.0,-.25,1),rw=(.44,.34,.050),re=(.15,1,-.4),rfd=(.35,-.95,0),rpn=(0,0,-1))),
   (1.35,dict(hip=(0,.26,.118),spine=(-40,-33,-18),yaw=(16,),roll=(14,),ll=(.08,-.6,1),rb=(.26,-.72,.202),rf=(6,-78),rp=(.0,-.25,1),rw=(.44,.46,.080),re=(.3,1,.1),rfd=(.60,-.80,-.1),rpn=(0,0,-1))),
   (2,dict(hip=(0,.26,.120),spine=(-30,-22,-10),yaw=(14,),roll=(9,),ll=(.10,-.7,1),rb=(.26,-.72,.202),rf=(6,-78),rp=(.0,-.25,1),rw=(.42,.58,.055),re=(.4,1,.1),rfd=(.85,.35,-.1),rpn=(0,0,-1))),
   (2.33,dict(hip=(-.02,.22,.345),spine=(-22,-16,-6),yaw=(16,),roll=(16,),ll=(.14,-.8,.9),rb=(.24,-.50,.190),rf=(4,-52),rp=(.15,-.35,1),rw=(.42,.58,.055),re=(.4,1,.1),rfd=(.85,.35,-.1),rpn=(0,0,-1))),
   (2.6,dict(hip=(-.02,.17,.430),spine=(-4,2,4),yaw=(14,),roll=(20,),ll=(.14,-.9,.8),rb=(.19,-.02,.135),rf=(2,2),rp=(.10,-.9,.1),rw=(.42,.56,.075),re=(.4,1,.1),rfd=(.80,.35,-.3),rpn=(0,.1,-1))),
   (3,dict(hip=(0,.13,.505),spine=(1,2,0),yaw=(0,),roll=(0,),ll=(.10,-1,.6),rb=(.12,.52,.050),rf=(2,58),rp=(0,-1,-.6),rw=(.27,.12,.520),re=(.5,1,-.1),rfd=(.05,-.25,-1),rpn=(-1,0,0))),
   (3.35,dict(hip=(.02,-.05,.690),spine=(15,11,2),yaw=(0,),roll=(0,),ll=(.10,-1,.4),rb=(.12,.44,.050),rf=(2,56),rp=(0,-1,-.2),rw=(.29,.02,.770),re=(.5,1,-.1),rfd=(.08,-.35,-1),rpn=(-1,0,0))),
   (3.7,dict(hip=(.03,-.24,.880),spine=(6,5,1),yaw=(0,),roll=(0,),ll=(.08,-1,.2),rb=(.14,.00,.110),rf=(6,34),rp=(0,-1,0),rw=(.31,-.18,.960),re=(.5,1,-.1),rfd=(.08,-.3,-1),rpn=(-1,0,0))),
   (4,dict(hip=(0,-.305,STAND),spine=(0,2,0),yaw=(0,),roll=(0,),ll=(.10,-1,0),rb=(.175,-.444,.030),rf=(10,0),rp=(.1,-1,0),rw=(.32,-.40,1.005),re=(.5,1,-.1),rfd=(.08,-.2,-1),rpn=(-1,0,0)))]
def tgu(A,p):
    k=tween(G,p);A.torso(k['hip'],*k['spine'],yaw=k['yaw'][0],roll=k['roll'][0])
    A.leg('.L',(.165,FY,FZ),yaw=10,pole=k['ll'])
    pit=k['rf'][1];foot(A,'.R',k['rb'],k['rf'][0],pit,k['rp'],flat=pit>0)
    s=A.shoulder('.L');A.arm('.L',(s.x+.004,s.y,s.z+.528),(1,.2,-.1),(0,0,1),(-.55,-1,0),curl=1,thumb=1);A.bell_in_hand('.L',122)
    fl=min(1,max(0,(p-2.6)/.4));A.arm('.R',k['rw'],k['re'],k['rfd'],k['rpn'],curl=.05+.4*fl,thumb=-1.2+1.7*fl)
MOVES['tgu']=dict(seg=[(1,go(0,1)),(1,go(1,2)),(1.2,go(2,3)),(1.2,go(3,4)),(1,go(4,3)),(1.2,go(3,2)),(1.2,go(2,1)),(1,go(1,0))],pose=tgu,cam=(46,6.1,1.6,1.06,.02),fixed=['foot.L'],
    primary=['delts.L','abs'],secondary=['glutes','quads.L','triceps.L'])
