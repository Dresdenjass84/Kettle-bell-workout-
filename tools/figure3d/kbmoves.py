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
# The parts overlap, so one runs into the next. Seconds: (start, end) of each part. The app calls Clean at 0, Squat at .6
# and Press at 2.2, so each part starts at or just before its call.
ramp=lambda t,a,b:cos(min(1,max(0,(t-a)/(b-a))))
CSP=3.9
def parts(t):
    clean=csnap(min(1,t/.66)) if t<2 else 1-cdrop(max(0,(t-3.16)/(CSP-3.16)))
    return clean,ramp(t,.50,1.40)-ramp(t,1.40,2.24),ramp(t,2.00,2.76)-ramp(t,2.80,3.42)
csnap=lambda u:cos(1-(1-u)**1.15)          # gentler than the swing: the hand also has to turn round the handle
cdrop=lambda u:cos(u**1.15)
# w: wrist from the shoulder; pole: elbow; fd: fingers; pn: palm; d: ball from the handle; fw, ff: the free arm
HANG=dict(w=(-.150,.300,-.330),pole=(.6,.6,-.3),fd=(0,.62,-.78),pn=(-.25,.78,.62),d=(0,.62,-.78),fw=(.17,.26,-.42),ff=(.15,.45,-.9))
RACK=dict(w=(-.062,-.165,-.075),pole=(.35,-.15,-1),fd=(-.22,-.12,1),pn=(-.80,.60,-.05),d=(.80,-.44,-.49),fw=(.20,-.09,-.455),ff=(.10,-.22,-1))
CL=[(0,HANG),(.45,dict(w=(-.075,-.250,-.400),pole=(.8,.6,-.35),fd=(-.05,-.45,-.90),pn=(-.50,.72,-.35),d=(.12,-.48,-.87),fw=(.20,.06,-.47),ff=(.12,.1,-1))),
    (.76,dict(w=(-.050,-.255,-.215),pole=(.7,.2,-.75),fd=(-.16,-.88,.25),pn=(-.80,.30,-.40),d=(.50,-.55,-.67),fw=(.20,-.05,-.46),ff=(.11,-.14,-1))),(1,RACK)]
PR=[(0,RACK),(.45,K(RACK,w=(.060,-.130,.170),pole=(.8,-.35,-.8),fd=(-.10,-.08,1),pn=(-.75,-.25,0),d=(.75,.15,-.60))),
    (1,K(RACK,w=(-.010,.015,.522),pole=(1,-.35,0),fd=(-.02,.02,1),pn=(-.45,-1,0),d=(.33,.77,-.54)))]
def one_arm(A,t):
    c,s,p=parts(t);h=hips(c);b=1-h;m=lambda x,y,z:(x+y+z)
    A.torso((0,-.004+.225*b+.197*s+.02*math.sin(math.pi*s),STAND-.150*b-.462*s),-2+64*b+33*s,1+60*b+25*s,34*b+6*s)
    for sd in('.L','.R'): A.leg(sd,(.205,0,FZ),yaw=14+6*s,pole=(.16+.18*s,-1,0))
    # the hand's path is averaged over a tenth of a second either side, so the turn round the handle has no sharp moment
    k={n:[0,0,0] for n in RACK};W=[1+math.cos(math.pi*i/6) for i in range(-5,6)]
    for i,w in zip(range(-5,6),W):
        c_,_,p_=parts((t+i*.02)%CSP);a,q=tween(CL,c_),tween(PR,p_)
        for n in k:
            for j in range(3): k[n][j]+=w/sum(W)*(a[n][j]+q[n][j]-RACK[n][j])
    A.arm('.L',k['w'],k['pole'],k['fd'],k['pn'],curl=1,thumb=1,rel=True);A.bell_in_hand('.L',k['d'])
    A.arm('.R',(k['fw'][0]-.02*s,k['fw'][1]-.27*s,k['fw'][2]+.185*s),(.5,1,-.1),(k['ff'][0]-.05*s,k['ff'][1]-.68*s,k['ff'][2]+.65*s),(-1,.1,.05),curl=.4,thumb=.4,rel=True)
KF=lambda ds:[(d,(lambda a,d:lambda u:a+d*u)(sum(ds[:i]),d)) for i,d in enumerate(ds)]     # the pose key is simply the time
MOVES['x_csp']=dict(seg=KF([.6,.8,.8,.6,.6,.5]),
    pose=one_arm,cam=(48,5.7,1.45,1.10,-.05),fixed=['foot.L','foot.R'],primary=['glutes','quads','delts.L'],secondary=['hams','triceps.L','abs'])

# ---- Turkish get-up: 0 lying, 1 elbow, 2 hand, 3 half-kneeling, 4 standing. The left foot stays put until the end
FY=-.30                                   # the planted left foot
HAND=(.560,.400,.050)                     # the supporting hand, planted from the start until the hips are up
# hip: midpoint of the hips. sh: midpoint of the shoulders. sl: from the right shoulder to the left one, so sl z above 0 puts the
# bell shoulder over the supporting arm. pu, pl: which way the pelvis' top and left side point. eye: how far the head turns to the bell
lie=dict(rb=(.26,-.695,.202),rf=(6,-78),rp=(0,-.25,1),rw=HAND,rfd=(.65,-.75,0),rpn=(0,0,-1))
G=[(0,K(lie,hip=(0,.26,.115),sh=(0,.735,.130),sl=(1,0,.02),pu=(0,1,.02),pl=(1,0,0),ll=(.04,-.25,1),re=(.3,.8,.2),eye=(.9,))),
   (.5,K(lie,hip=(0,.26,.115),sh=(-.10,.655,.290),sl=(.88,-.12,.36),pu=(-.05,.92,.35),pl=(1,-.06,.10),ll=(.06,-.4,1),re=(.1,.8,-.5),eye=(.95,))),
   (1,K(lie,hip=(0,.26,.115),sh=(-.155,.545,.425),sl=(.76,-.18,.60),pu=(-.10,.76,.62),pl=(1,-.10,.16),ll=(.08,-.5,1),re=(-.1,.8,-1),eye=(1,))),
   (1.5,K(lie,hip=(0,.26,.120),sh=(-.155,.430,.550),sl=(.84,-.16,.48),pu=(-.10,.45,.90),pl=(1,-.10,.12),ll=(.10,-.7,1),re=(.1,1,.1),eye=(1,))),
   (1.85,K(lie,hip=(-.02,.21,.320),sh=(-.315,.375,.625),sl=(.70,-.18,.69),pu=(-.42,.34,.84),pl=(.95,-.10,.30),ll=(.14,-.8,.9),rb=(.24,-.50,.190),rf=(4,-52),rp=(.15,-.35,1),re=(.1,1,.1),eye=(1,))),
   (2.15,K(lie,hip=(-.02,.155,.435),sh=(-.385,.325,.650),sl=(.62,-.16,.77),pu=(-.52,.22,.82),pl=(.95,-.08,.32),ll=(.14,-.9,.8),rb=(.19,-.02,.135),rf=(2,2),rp=(.10,-.9,.1),re=(.1,1,.1),eye=(1,))),
   (2.45,K(lie,hip=(-.02,.150,.500),sh=(-.420,.315,.655),sl=(.55,-.16,.83),pu=(-.40,.16,.90),pl=(.98,-.06,.16),ll=(.13,-1,.75),rb=(.13,.42,.060),rf=(2,42),rp=(.03,-1,-.4),re=(.1,1,.1),eye=(1,))),     # knee down, hand still planted
   (2.74,K(lie,hip=(-.01,.135,.495),sh=(-.215,.235,.890),sl=(.88,-.08,.42),pu=(-.14,.08,.98),pl=(1,-.03,.12),ll=(.12,-1,.7),rb=(.13,.42,.060),rf=(2,42),rp=(.03,-1,-.4),rw=(.470,.300,.300),rfd=(.42,-.60,-.65),rpn=(-.6,-.1,-.7),re=(.4,1,0),eye=(.8,))),
   (3,dict(hip=(0,.130,.505),sh=(0,.140,.972),sl=(1,0,.02),pu=(0,0,1),pl=(1,0,0),ll=(.10,-1,.6),rb=(.12,.52,.050),rf=(2,58),rp=(0,-1,-.6),rw=(.29,.10,.480),re=(.5,1,-.1),rfd=(.05,-.25,-1),rpn=(-1,0,0),eye=(.15,))),
   (3.35,dict(hip=(.02,-.05,.690),sh=(.02,-.145,1.148),sl=(1,0,.02),pu=(0,-.24,1),pl=(1,0,0),ll=(.10,-1,.4),rb=(.12,.44,.050),rf=(2,56),rp=(0,-1,-.2),rw=(.30,-.12,.660),re=(.5,1,-.1),rfd=(.08,-.35,-1),rpn=(-1,0,0),eye=(0,))),
   (3.7,dict(hip=(.03,-.24,.880),sh=(.03,-.275,1.347),sl=(1,0,.02),pu=(0,-.09,1),pl=(1,0,0),ll=(.08,-1,.2),rb=(.14,.00,.110),rf=(6,34),rp=(0,-1,0),rw=(.32,-.32,.860),re=(.5,1,-.1),rfd=(.08,-.3,-1),rpn=(-1,0,0),eye=(0,))),
   (4,dict(hip=(0,-.305,STAND),sh=(0,-.300,1.40),sl=(1,0,.02),pu=(0,0,1),pl=(1,0,0),ll=(.10,-1,0),rb=(.175,-.444,.030),rf=(10,0),rp=(.1,-1,0),rw=(.32,-.37,.925),re=(.5,1,-.1),rfd=(.08,-.2,-1),rpn=(-1,0,0),eye=(0,)))]
def tgu(A,p):
    # averaged over a short stretch either side, so no stage starts or stops sharply
    W=[1+math.cos(math.pi*i/6) for i in range(-5,6)];ks=[tween(G,4-abs(4-abs(p+i*.025))) for i in range(-5,6)]
    k={n:tuple(sum(w*q[n][j] for w,q in zip(W,ks))/sum(W) for j in range(len(ks[0][n]))) for n in ks[0]};V=A.Vector;up=V(k['sh'])-V(k['hip']);bell=V(k['sh'])+V(k['sl']).normalized()*.2+V((0,0,.75))
    A.stack(k['hip'],(k['pu'],k['pl']),(up,k['sl']),bell,k['eye'][0])
    A.leg('.L',(.165,FY,FZ),yaw=10,pole=k['ll'])
    pit=k['rf'][1];foot(A,'.R',k['rb'],k['rf'][0],pit,k['rp'],flat=pit>0)
    A.arm('.L',(-.012,.004,.526),(1,.2,-.1),(0,0,1),(-.55,-1,0),curl=1,thumb=1,rel=True);A.bell_in_hand('.L',(.45,.69,-.53))
    fl=min(1,max(0,(p-2.5)/.4));fl=fl*fl*(3-2*fl);A.arm('.R',k['rw'],k['re'],k['rfd'],k['rpn'],curl=.05+.4*fl,thumb=-1.2+1.7*fl)
def flow(a,b,d,va,vb):
    """from a to b in d seconds, arriving and leaving at the given speeds, so the stages join up instead of each stopping dead"""
    return lambda u:a+(b-a)*(3*u*u-2*u**3)+d*(va*(u**3-2*u*u+u)+vb*(u**3-u*u))
MOVES['tgu']=dict(seg=[(1,flow(0,1,1,0,.7)),(1,flow(1,2,1,.7,.8)),(1.2,flow(2,3,1.2,.8,.6)),(1.2,flow(3,4,1.2,.6,0)),
    (1,flow(4,3,1,0,-.6)),(1.2,flow(3,2,1.2,-.6,-.8)),(1.2,flow(2,1,1.2,-.8,-.7)),(1,flow(1,0,1,-.7,0))],pose=tgu,cam=(40,6.1,1.6,1.06,.02),fixed=['foot.L'],
    primary=['delts.L','abs'],secondary=['glutes','quads.L','triceps.L'])
