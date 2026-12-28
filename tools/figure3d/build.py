"""Builds fig3d/figure.kb3: the mannequin, its muscle map and the baked moves, for fig3d/fig3d.js.
Usage: python build.py            (needs CLIP_WORK with fig.blend in it; see README.md)
Move definitions live in kbmoves.py. The figure faces -Y, z is up, units are metres."""
import bpy,bmesh,math,sys,os,json,gzip,struct,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
W=os.environ.get('CLIP_WORK',os.path.join(HERE,'work'))+'/'
OUT=os.path.join(HERE,'..','..','fig3d','figure.kb3')
bpy.ops.wm.open_mainfile(filepath=W+'fig.blend')
S=bpy.context.scene
body=bpy.data.objects['Human'];rig=bpy.data.objects['Human.rig']
# --- bake targets, keep only body + eyeballs
dg=bpy.context.evaluated_depsgraph_get()
for m in list(body.modifiers): 
    if m.type!='ARMATURE': body.modifiers.remove(m)
if body.data.shape_keys: bpy.context.view_layer.objects.active=body; body.shape_key_remove; 
co=None
if body.data.shape_keys:
    kb=body.data.shape_keys.key_blocks; n=len(body.data.vertices)
    base=np.empty(n*3);kb[0].data.foreach_get('co',base);co=base.copy()
    for k in kb[1:]:
        if k.mute: continue
        t=np.empty(n*3);k.data.foreach_get('co',t);co+=k.value*(t-base)
    body.shape_key_clear();body.data.vertices.foreach_set('co',co)
vg={g.name:g.index for g in body.vertex_groups}
keep={vg['body'],vg['helper-l-eye'],vg['helper-r-eye']}
bm=bmesh.new();bm.from_mesh(body.data);dl=bm.verts.layers.deform.active
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not any(g in keep for g in v[dl].keys())],context='VERTS')
# --- mannequin smoothing: face, ears, chest detail
def ss(e0,e1,x):
    t=min(1,max(0,(x-e0)/(e1-e0)));return t*t*(3-2*t)
def smooth(fn,it):
    w={v:fn(v.co,v) for v in bm.verts};w={v:x for v,x in w.items() if x>0}
    for i in range(it):
        for lam in (.5,):
            new={v:v.co.lerp(sum((e.other_vert(v).co for e in v.link_edges),Vector())/len(v.link_edges),lam*x) for v,x in w.items() if v.link_edges}
            for v,c in new.items(): v.co=c
eye=[v for v in bm.verts if vg['helper-l-eye'] in v[dl] or vg['helper-r-eye'] in v[dl]]
eyes=set(eye)
top=max(v.co.z for v in bm.verts);fy=min(v.co.y for v in bm.verts if v.co.z>top-.25)
mj=sum((v.co for v in eye),Vector())/len(eye);mouth=Vector((0,fy+.02,mj.z-.068))
smooth(lambda c,v:0 if v in eyes else ss(top-.26,top-.2,c.z)*ss(.0,-.05,c.y)*ss(.030,.055,(c-mouth).length)*ss(.018,.035,min((c-Vector((sg*abs(mj.x+.031),mj.y,mj.z))).length for sg in(1,-1))),4)
for sg in(1,-1):
    nip=min((v for v in bm.verts if v.co.x*sg>.05 and 1.2<v.co.z<1.4 and abs(v.co.x)<.2),key=lambda v:v.co.y).co.copy()
    smooth(lambda c,v:ss(.045,.02,(c-nip).length),14)
smooth(lambda c,v:ss(.98,.94,c.z)*ss(.80,.84,c.z)*ss(.10,.05,abs(c.x)),10)
bm.to_mesh(body.data);bm.free()
# one real subdivision at rest, so muscle edges have enough vertices
bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=body;body.select_set(True)
m=body.modifiers.new('s0','SUBSURF');m.levels=1;bpy.ops.object.modifier_move_to_index(modifier='s0',index=0);bpy.ops.object.modifier_apply(modifier='s0')
bm=bmesh.new();bm.from_mesh(body.data);bm.normal_update()
MUS=['quads','glutes','adductors','abs','hipflex','glutemed','calves','delts','traps','hams','chest','triceps','lowback']
LY={n:bm.verts.layers.float.new('m_'+n) for n in MUS+['shorts','gr']}
HIP=Vector((.115,.0,.93));KN=Vector((.15,-.028,.521))
bell=lambda x,w:math.exp(-(x/w)**2)
disp={}
RB0={k:rig.data.bones[k].head_local.copy() for k in('upperarm01.L','lowerarm01.L')}
for v in bm.verts:
    c,n=v.co,v.normal; x=abs(c.x);nx=n.x*(1 if c.x>0 else -1)
    v[LY['shorts']]=min(1,max(0,.5+min(c.z-.729,1.001-c.z)/.08)) if x<.3 else 0   # a ramp; the page cuts it at one half for a clean hem
    sd='L' if c.x>0 else 'R'
    mk={};q=a_=g=core=gr=0
    t=(c.z-KN.z)/(HIP.z-KN.z);ctr=KN.lerp(HIP,t);dx=x-ctr.x;dy=c.y-ctr.y-.01
    ph=math.degrees(math.atan2(dx,-dy))          # 0 front, + outer, - inner
    if x<.30 and .5<c.z<1.3 and t<1.12:
        def fld(t0,t1,cen,W,pk=.6):
            u=(t-t0)/(t1-t0)
            if not 0<u<1: return 0
            w=W*(math.sin(math.pi*u**pk)**.75+1e-4)
            return ss(0,.55,1-((ph-cen)/w)**2)*ss(0,.06,u)*ss(1,.94,u)
        rf=fld(.10,1.10,5,30);vl=fld(.08,1.0,58+6*t,40);vm=fld(.02,.60,-44+34*t,38,.75)
        q=max(rf,vl,vm)
        a_=fld(.38,1.0,-98,52,1.2)*(1-q)
        two=sorted((rf,vl,vm))[1]
        rw=30*(math.sin(math.pi*min(1,max(0,(t-.1))) **.6)**.75)
        on=ss(.12,.22,t)*ss(1.0,.85,t)
        gr=max(bell(ph-5-rw,5)*on,bell(ph-5+rw,5)*ss(.10,.16,t)*ss(.62,.45,t))
    g=0 if not(x<.30 and .5<c.z<1.3) else ss(.0,.45,n.y)*ss(.815,.85,c.z-.02*ss(.05,.15,x))*ss(1.03,.965,c.z+.25*max(0,.06-x))*ss(.004,.022,x)
    if x<.30: gr=max(gr,bell(c.z-.822,.008)*ss(.1,.5,n.y)*ss(.17,.12,x)*ss(.02,.04,x))
    if n.y<0 and 1.0<c.z<1.3 and x<.3:
        ed=.078-.022*ss(1.10,1.0,c.z)
        core=ss(ed+.006,ed-.004,x)*ss(1.0,1.03,c.z-.5*max(0,x-.035))*ss(1.27,1.235,c.z+.35*max(0,x-.045))
        lines=max([bell(x,.0055)]+[bell(c.z-z0-.08*x,.0055) for z0 in(1.085,1.145,1.203)])*ss(ed+.004,ed-.012,x)
        gr=max(gr,max(lines,bell(x-ed,.007))*ss(1.01,1.05,c.z)*ss(1.27,1.25,c.z)*ss(-.1,-.5,n.y))
    el2=lambda u,w:ss(0,.5,1-u*u-w*w)
    mk.update(quads=q,glutes=g,adductors=a_,abs=core)
    mk['hipflex']=el2((x-.100-.10*(.86-c.z))/.062,(c.z-.80)/.185)*ss(.1,-.4,n.y) if x<.3 else 0
    mk['glutemed']=el2((c.z-.955)/.085,(c.y-.035)/.105)*ss(.35,.7,nx) if x<.3 else 0
    mk['calves']=el2((c.z-.355)/.125,(nx+.05)/1.05)*ss(.0,.5,n.y) if c.z<.5 and x<.3 else 0
    p0,p1=RB0['upperarm01.L'],RB0['lowerarm01.L'];ax=(p1-p0);Lu=ax.length;ax/=Lu
    cc=Vector((x,c.y,c.z));uu=(cc-p0).dot(ax)/Lu;out=Vector((ax.z*-1,0,ax.x));nn=Vector((nx,n.y,n.z))
    mk['delts']=el2((uu-.23)/.34,0)*ss(-.4,-.02,nn.dot(out))*ss(.165,.20,x) if x>.15 and uu>-.4 else 0
    mk['traps']=el2((x-.085)/.085,(c.y-.02)/.085)*ss(1.42,1.47,c.z)*ss(1.60,1.55,c.z)*ss(.0,.35,n.z)
    if x<.30 and .5<c.z<1.3 and t<1.12:
        u=(t-.06)/(.86-.06);back=180-abs(ph)
        mk['hams']=ss(0,.55,1-(back/62)**2)*ss(0,.12,u)*ss(1,.88,u)*(1-max(q,a_*.6)) if 0<u<1 else 0
    mk['chest']=el2((x-.092)/.088,(c.z-1.335)/.078)*ss(-.05,-.45,n.y) if x<.2 else 0
    mk['lowback']=el2((x-.042)/.05,(c.z-1.10)/.15)*ss(.1,.5,n.y) if x<.2 else 0
    mk['triceps']=el2((uu-.52)/.46,0)*ss(.05,.5,n.y) if x>.15 and 0<uu<1 else 0
    for n_ in MUS: v[LY[n_]]=mk.get(n_,0)
    v[LY['gr']]=gr
    disp[v]=-n*(.0032*gr)+n*(.0022*max(q,g,core*.7)*(1-gr))
for v,d in disp.items(): v.co+=d
bm.to_mesh(body.data);bm.free()
kb=bpy.data.objects.new('kb',None);S.collection.objects.link(kb)
# --- posing
PB=rig.pose.bones;RB=rig.data.bones
for p in PB:
    p.rotation_mode='QUATERNION'
    for c_ in list(p.constraints): p.constraints.remove(c_)
upd=lambda:bpy.context.view_layer.update()
def setrot(n,Rw,head=None):
    p=PB[n];h=head or p.head.copy()
    p.matrix=Matrix.Translation(h)@(Rw@RB[n].matrix_local.to_quaternion()).to_matrix().to_4x4();upd()
def frame(d,ax):
    d=d.normalized();ax=(ax-d*ax.dot(d)).normalized();return Matrix((d,ax,d.cross(ax))).transposed()
def rot(d0,a0,d1,a1): return (frame(d1,a1)@frame(d0,a0).transposed()).to_quaternion()
def limb(up,lo,end,target,pole,rax=None):
    r0,r1,r2=RB[up].head_local,RB[lo].head_local,RB[end].head_local
    L1,L2=(r1-r0).length,(r2-r1).length;h=PB[up].head.copy();d=target-h;D=min(d.length,(L1+L2)*.9985);d.normalize()
    ca=(L1*L1+D*D-L2*L2)/(2*L1*D);pp=(pole-d*pole.dot(d)).normalized()
    k=h+d*(L1*ca)+pp*(L1*math.sqrt(max(0,1-ca*ca)));t=h+d*D
    ax=(k-h).cross(t-k).normalized() if (k-h).cross(t-k).length>1e-6 else d.cross(pp)*-1
    ax=pp.cross(d).normalized()*(1 if True else -1)
    ax0=rax if rax else (r1-r0).cross(r2-r1).normalized()
    if rax is None: ax=(k-h).cross(t-k).normalized()
    q1=rot(r1-r0,ax0,k-h,ax);q2=rot(r2-r1,ax0,t-k,ax)
    setrot(up,q1);setrot(lo,q2);return q1,q2,k
hip0=(RB['upperleg01.L'].head_local+RB['upperleg01.R'].head_local)/2
X=Vector((1,0,0));Zv=Vector((0,0,1))
def Q(ax,deg):return Quaternion(ax,math.radians(deg))
def reset():
    for p in PB: p.matrix_basis=Matrix()
    upd()
def torso(hip,pel,chest,head,yaw=0,roll=0,drop=0):
    """hip = midpoint of the hip joints; leans in degrees (+ is forwards); drop tilts the pelvis sideways"""
    z=Quaternion(Zv,math.radians(yaw));rq=z@Q(Vector((0,1,0)),drop)@Q(X,pel)
    PB['root'].matrix=Matrix.Translation(Vector(hip))@rq.to_matrix().to_4x4()@Matrix.Translation(-hip0)@RB['root'].matrix_local;upd()
    r=z@Q(Vector((0,1,0)),roll)
    setrot('spine04',r@Q(X,pel+(chest-pel)*.3));setrot('spine02',r@Q(X,pel+(chest-pel)*.7));ch=r@Q(X,chest);setrot('spine01',ch)
    setrot('neck01',z@Q(X,chest*.5+head*.4));setrot('head',z@Q(X,head));return ch
def leg(sd,ank,yaw=8,pitch=0,pole=None):
    sg=1 if sd=='.L' else -1;y=math.radians(yaw)*sg;toe=Vector((math.sin(y),-math.cos(y),0))
    f0=RB['foot'+sd].tail_local-RB['foot'+sd].head_local;y0=math.atan2(f0.x,-f0.y)
    limb('upperleg01'+sd,'lowerleg01'+sd,'foot'+sd,Vector((ank[0]*sg,ank[1],ank[2])),Vector((pole[0]*sg,pole[1],pole[2])) if pole else toe,Vector((math.cos(y0),math.sin(y0),0)))
    setrot('foot'+sd,Quaternion(Zv,y)@Q(X,pitch)@Quaternion(Zv,-y0))   # + pitch points the toes down
def lift_shoulder(sd,target,most=30):
    """The collarbone and shoulder blade rise with the arm: nothing below 40 degrees, `most` degrees with the arm overhead."""
    sg=1 if sd=='.L' else -1;base=PB['spine01'].matrix.to_quaternion()@RB['spine01'].matrix_local.to_quaternion().inverted()
    setrot('clavicle'+sd,base);d=(target-PB['upperarm01'+sd].head).normalized();e=math.degrees(math.acos(max(-1,min(1,d.dot(base@Vector((0,0,-1)))))))
    u=min(1,max(0,(e-40)/130));u=u*u*(3-2*u);setrot('clavicle'+sd,base@Q(Vector((0,1,0)),-most*u*sg));return base
def spread_shoulder(sd,base,k):
    """the shoulder joint takes part of the upper arm's swing, so the skin bends over a curve and not at one point"""
    r0,r1=RB['upperarm01'+sd].head_local,RB['lowerarm01'+sd].head_local;h=PB['upperarm01'+sd].head;sw=(base@(r1-r0)).rotation_difference(k-h)
    setrot('shoulder01'+sd,Quaternion().slerp(sw,.28)@base)
def arm(sd,wrist,pole,fd,pn,curl=.25,thumb=.5,clav=None,rel=False):
    """wrist/pole/fd (fingers)/pn (palm faces) are for the left side; x is mirrored for the right"""
    sg=1 if sd=='.L' else -1;mr=lambda v:Vector((v[0]*sg,v[1],v[2]))
    """rel: the wrist is given from the shoulder, after the collarbone has moved"""
    s0=PB['upperarm01'+sd].head.copy();base=lift_shoulder(sd,s0+mr(wrist) if rel else mr(wrist))
    tgt=lambda:(PB['upperarm01'+sd].head+mr(wrist)) if rel else mr(wrist)
    w0,mid,idx,pk=[RB[n+sd].head_local for n in('wrist','finger3-1','finger2-1','finger5-1')]
    fr,ac=mid-w0,idx-pk;fd,pn=mr(fd),mr(pn);qh=rot(fr,fr.cross(ac)*sg,fd,pn)
    q1,q2,k=limb('upperarm01'+sd,'lowerarm01'+sd,'wrist'+sd,tgt(),mr(pole))
    spread_shoulder(sd,base,k);q1,q2,k=limb('upperarm01'+sd,'lowerarm01'+sd,'wrist'+sd,tgt(),mr(pole))
    dl=(PB['wrist'+sd].head-k).normalized();rel=qh@q2.inverted();d_=Vector((rel.x,rel.y,rel.z)).dot(dl);tw=Quaternion((rel.w,*(dl*d_)));tw.normalize()
    if tw.w<0: tw.negate()
    setrot('lowerarm02'+sd,Quaternion().slerp(tw,.6)@q2);setrot('wrist'+sd,qh)
    axc=-(qh@ac).normalized()*sg
    for f in(2,3,4,5):
        acc=0
        for j,g_ in((1,62),(2,82),(3,48)):
            acc+=g_;setrot('finger%d-%d%s'%(f,j,sd),Quaternion(axc,math.radians(curl*acc))@qh)
    for j,g_ in((1,8),(2,22),(3,30)): setrot('finger1-%d%s'%(j,sd),Quaternion(fd.normalized(),math.radians(sg*g_*thumb))@qh)
def shoulder(sd='.L'): return PB['upperarm01'+sd].head.copy()
TOE=22;AX=.225
AN=RB['foot.L'].head_local.copy()
def goblet_pose(s,br=0):
    """s: 0 standing .. 1 bottom"""
    for p in PB: p.matrix_basis=Matrix()
    upd()
    lean=2+31*s
    hy=-.012+.205*s+.02*math.sin(math.pi*s); hz=.938-(.938-.462)*s
    d=Vector((0,hy,hz))
    rq=Q(X,lean-1)
    M_=Matrix.Translation(d)@rq.to_matrix().to_4x4()@Matrix.Translation(-hip0)
    PB['root'].matrix=M_@RB['root'].matrix_local;upd()
    setrot('spine03',Q(X,lean-3*s));setrot('spine02',Q(X,lean-5*s-br*.6));setrot('spine01',Q(X,lean-7*s-br))
    ch=Q(X,lean-7*s-br)
    setrot('neck01',Q(X,lean*.55));setrot('neck03',Q(X,lean*.32));setrot('head',Q(X,lean*.18+1))
    for sd,sg in(('.L',1),('.R',-1)):
        a=math.radians(TOE)*sg;toe=Vector((math.sin(a),-math.cos(a),0))
        ank=Vector((AX*sg,AN.y+.015,AN.z))
        rest=RB['foot'+sd];f0=(rest.tail_local-rest.head_local);f0.z=0
        yaw0=math.atan2(f0.x,-f0.y)
        # knee hinge at rest: sideways, square to the resting foot direction
        ax0=Vector((math.cos(yaw0),math.sin(yaw0),0))
        pole=toe+Vector((.10*sg*s,0,0))
        limb('upperleg01'+sd,'lowerleg01'+sd,'foot'+sd,ank,pole,ax0)
        setrot('foot'+sd,Quaternion((0,0,1),a-yaw0))
    # chest-fixed kettlebell
    sp1=PB['spine01'].head.copy()
    kbp=sp1+ch@Vector((0,-.240,-.012));kq=ch@Q(X,-lean*.35)
    kb.matrix_world=rig.matrix_world@(Matrix.Translation(kbp)@kq.to_matrix().to_4x4());upd()
    for sd,sg in(('.L',1),('.R',-1)):
        setrot('clavicle'+sd,ch@Quaternion((0,0,1),math.radians(-10*sg)))
        # hand frame: fingers direction & palm normal in kettlebell space
        horn=kbp+kq@Vector((.063*sg,0,.112))
        fd=kq@Vector((-.10*sg,-.80,.60));pn=kq@Vector((-1*sg,-.05,0))   # fingers fwd/up, palm inwards
        w0=RB['wrist'+sd];mid=RB['finger3-1'+sd];idx=RB['finger2-1'+sd];pk=RB['finger5-1'+sd]
        fr=(mid.head_local-w0.head_local);ac=(idx.head_local-pk.head_local)
        pr=fr.cross(ac)*sg            # sign checked on stills
        qh=rot(fr,pr,fd,pn)
        ctr=(mid.head_local-w0.head_local)
        wrist=horn-(qh@ctr)*1.02-pn.normalized()*.034
        el=(ch@Vector((.22*sg,.0,-1))).normalized()
        q1,q2,k=limb('upperarm01'+sd,'lowerarm01'+sd,'wrist'+sd,wrist,el)
        fa=PB['wrist'+sd].head
        # half of the forearm twist goes in lowerarm02
        dl=(wrist-k).normalized();rel=qh@q2.inverted();tw=Quaternion((rel.w,*(dl*Vector((rel.x,rel.y,rel.z)).dot(dl))));tw.normalize()
        setrot('lowerarm02'+sd,Quaternion().slerp(tw,.6)@q2)
        setrot('wrist'+sd,qh)
        axc=(qh@ac).normalized()*-sg   # curl axis
        for f in(2,3,4,5):
            acc=0
            for j,dg_ in((1,62),(2,82),(3,48)):
                acc+=dg_;setrot('finger%d-%d%s'%(f,j,sd),Quaternion(axc,math.radians(acc))@qh)
        for j,dg_ in((1,8),(2,22),(3,30)):
            setrot('finger1-%d%s'%(j,sd),Quaternion(fd.normalized(),math.radians(sg*dg_))@qh)

LEN={n:(RB[b].head_local-RB[a_].head_local).length for n,a_,b in(('thigh','upperleg01.L','lowerleg01.L'),('shin','lowerleg01.L','foot.L'),('uarm','upperarm01.L','lowerarm01.L'),('farm','lowerarm01.L','wrist.L'))}
KNUCK=(RB['finger3-1.L'].head_local-RB['wrist.L'].head_local).length
def toes(sd,yaw,pitch):
    """world pitch of the toes, so they can stay flat on the floor while the heel lifts"""
    sg=1 if sd=='.L' else -1;f0=RB['foot'+sd].tail_local-RB['foot'+sd].head_local;y0=math.atan2(f0.x,-f0.y)
    setrot('toe3-1'+sd,Quaternion(Zv,math.radians(yaw)*sg)@Q(X,pitch)@Quaternion(Zv,-y0))
def ankle_for(ball,yaw,pitch,sd='.L'):
    """where the ankle must be for the ball of the foot to land on `ball` with the heel lifted by `pitch`"""
    r0=RB['foot.L'];f0=r0.tail_local-r0.head_local;y0=math.atan2(f0.x,-f0.y)
    return Vector(ball)-(Quaternion(Zv,math.radians(yaw))@Q(X,pitch)@Quaternion(Zv,-y0))@(RB['toe3-1.L'].head_local-r0.head_local)
def look(up,left):
    """rotation of a body part from the way its top and its left side point"""
    u=Vector(up).normalized();l=Vector(left);l=(l-u*l.dot(u)).normalized();return Matrix((l,u.cross(l),u)).transposed().to_quaternion()
def stack(hip,pel,chest,gaze,follow):
    """Trunk from two frames. hip: midpoint of the hips; pel, chest: (up, left) directions; gaze: point the eyes turn to;
    follow: 0 looks straight ahead, 1 turns fully to the gaze (never more than 55 degrees off the chest)"""
    qp,qc=look(*pel),look(*chest);S_=lambda t:qp.slerp(qc,t)
    PB['root'].matrix=Matrix.Translation(Vector(hip))@qp.to_matrix().to_4x4()@Matrix.Translation(-hip0)@RB['root'].matrix_local;upd()
    setrot('spine04',S_(.3));setrot('spine03',S_(.5));setrot('spine02',S_(.75));setrot('spine01',qc)
    ahead=(qc@Vector((0,-1,0))).normalized();h=PB['head'].head;to=(Vector(gaze)-h).normalized();turn=ahead.rotation_difference(to);an=math.degrees(turn.angle)
    part=follow*min(1,55/max(an,1e-3));qt=Quaternion().slerp(turn,part);setrot('neck01',Quaternion().slerp(qt,.45)@qc);setrot('head',qt@qc)
SHOULDERS=(RB['upperarm01.L'].head_local+RB['upperarm01.R'].head_local)/2
def bell_at(pos,q): kb.matrix_world=Matrix.Translation(pos)@q.to_matrix().to_4x4();upd()
SPS=30                         # stored steps a second; the page runs a smooth curve through them
BAR=.160                       # ball centre to the middle of the handle
def hand_frame(sd):
    """fingers direction and palm normal of the posed hand, in world space"""
    p=PB['wrist'+sd];R_=p.matrix.to_quaternion()@RB['wrist'+sd].matrix_local.to_quaternion().inverted()
    w0,mid,idx,pk=[RB[n+sd].head_local for n in('wrist','finger3-1','finger2-1','finger5-1')]
    sg=1 if sd=='.L' else -1;fr=mid-w0;fd=(R_@fr).normalized();pn=(R_@(fr.cross(idx-pk)*sg)).normalized();return p.head.copy(),fd,(pn-fd*pn.dot(fd)).normalized()
def grip(w,fd,pn): return w+fd*(KNUCK+.010)+pn*.030      # where the bar sits in a closed hand
def bell_in_hand(sd,d):
    """d: which way the ball lies from the handle. The hand turns round the handle, so this changes far less than the hand does"""
    w,fd,pn=hand_frame(sd);g=grip(w,fd,pn);d=Vector(d).normalized();x_=fd.cross(pn);x_=(x_-d*x_.dot(d)).normalized()
    z_=-d;bell_at(g+d*BAR,Matrix((x_,z_.cross(x_),z_)).transposed().to_quaternion())
class API: pass
api=API()
for k_ in('Vector','Quaternion','Q','torso','leg','arm','shoulder','reset','PB','RB','goblet_pose','bell_at','bell_in_hand','grip','toes','ankle_for','stack','math','upd','LEN','KNUCK','BAR','AN'): setattr(api,k_,globals()[k_])
import kbmoves
# --- figure data: decimated mesh, four weights a vertex, only the bones the poses drive
DRIVEN=['root','spine04','spine03','spine02','spine01','neck01','neck03','head']+[n+sd for sd in('.L','.R') for n in
    ['clavicle','shoulder01','upperarm01','lowerarm01','lowerarm02','wrist']+['finger%d-%d'%(f,j) for f in range(1,6) for j in(1,2,3)]+['upperleg01','lowerleg01','foot','toe3-1']]
def driver(n):
    if n[:3]=='toe': return 'toe3-1'+n[-2:]
    b=RB[n]
    while b.name not in DRIVEN: b=b.parent
    return b.name
def parent(n):
    b=RB[n].parent
    while b and b.name not in DRIVEN: b=b.parent
    return b.name if b else None
DRIVEN.sort(key=lambda n:len(RB[n].parent_recursive))
CONV=Matrix.Rotation(-math.pi/2,4,'X')          # z-up to the browser's y-up
def locals_():
    M={n:CONV@PB[n].matrix for n in DRIVEN}
    return {n:(M[parent(n)].inverted()@M[n] if parent(n) else M[n]) for n in DRIVEN}
def export():
    ev=body.copy();ev.data=body.data.copy();S.collection.objects.link(ev)
    for m in list(ev.modifiers): ev.modifiers.remove(m)
    bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=ev;ev.select_set(True)
    m=ev.modifiers.new('d','DECIMATE');m.ratio=float(os.environ.get('RATIO','.4'));bpy.ops.object.modifier_apply(modifier='d')
    me=ev.data;me.calc_loop_triangles();nv=len(me.vertices)
    P=np.empty(nv*3,'f');me.vertices.foreach_get('co',P);P=P.reshape(-1,3)
    N_=np.empty(nv*3,'f');me.vertex_normals.foreach_get('vector',N_);N_=N_.reshape(-1,3)
    T_=np.empty(len(me.loop_triangles)*3,'i');me.loop_triangles.foreach_get('vertices',T_)
    ix={n:i for i,n in enumerate(DRIVEN)};gi={g.index:ix[driver(g.name)] for g in ev.vertex_groups if g.name in RB and RB[g.name].use_deform}
    J=np.zeros((nv,4),'u1');WT=np.zeros((nv,4),'u1')
    for v in me.vertices:
        w={}
        for g in v.groups:
            if g.group in gi: w[gi[g.group]]=w.get(gi[g.group],0)+g.weight
        top=sorted(w.items(),key=lambda x:-x[1])[:4];s_=sum(x[1] for x in top)
        q_=[round(x[1]/s_*255) for x in top];q_[0]+=255-sum(q_)
        for i,(x,y) in enumerate(zip(top,q_)): J[v.index,i]=x[0];WT[v.index,i]=y
    yup=lambda A_:np.stack([A_[:,0],A_[:,2],-A_[:,1]],1)
    P,N_=yup(P),yup(N_);lo=P.min(0);sc=float((P.max(0)-lo).max()/65535)
    ch=MUS+['shorts','gr'];MK=np.empty((len(ch),nv),'u1')
    for i,n in enumerate(ch):
        a_=np.empty(nv,'f');me.attributes['m_'+n].data.foreach_get('value',a_);MK[i]=np.clip(a_*255,0,255).round()
    reset();rest=locals_();blobs=[];off=[0]
    def put(a_):
        b_=np.ascontiguousarray(a_).tobytes();o=off[0];b_+=b'\0'*(-len(b_)%4);blobs.append(b_);off[0]+=len(b_);return o
    H=dict(v=1,verts=nv,tris=len(T_)//3,posLo=lo.tolist(),posScale=sc,channels=ch,
        pos=put(((P-lo)/sc).round().astype('u2')),nor=put((N_*127).round().astype('i1')),joints=put(J),weights=put(WT),masks=put(MK),index=put(T_.astype('u2' if nv<65536 else 'u4')),
        bones=[dict(n=n,p=ix[parent(n)] if parent(n) else -1,t=[round(x,5) for x in rest[n].to_translation()],q=[round(x,5) for x in(lambda q:(q.x,q.y,q.z,q.w))(rest[n].to_quaternion())]) for n in DRIVEN],moves={})
    i16=lambda a_:np.clip(np.array(a_)*32767,-32767,32767).round().astype('i2')
    for id_,mv in kbmoves.MOVES.items():
        tot=sum(d for d,_ in mv['seg']);n=max(2,round(tot*SPS));R_=[];RP=[];BP=[];BQ=[]
        for f in range(n):
            reset();mv['pose'](api,kbmoves.phase(mv,f/n*tot));L=locals_()
            R_.append([(lambda q:(q.x,q.y,q.z,q.w))(L[b].to_quaternion()) for b in DRIVEN]);RP.append(L['root'].to_translation()[:])
            k_=CONV@kb.matrix_world;BP.append(k_.to_translation()[:]);q=k_.to_quaternion();BQ.append((q.x,q.y,q.z,q.w))
        R_=np.array(R_);BQ=np.array(BQ)
        for A_ in(R_[:,i] for i in range(R_.shape[1])):
            for f in range(1,n):
                if (A_[f]*A_[f-1]).sum()<0: A_[f]*=-1
        for f in range(1,n):
            if (BQ[f]*BQ[f-1]).sum()<0: BQ[f]*=-1
        mvg=[i for i in range(R_.shape[1]) if np.abs(R_[:,i]-R_[0,i]).max()>1e-3];still=[i for i in range(R_.shape[1]) if i not in mvg]
        H['moves'][id_]=dict(n=n,dur=round(tot,4),moving=mvg,still=still,rot=put(i16(R_[:,mvg])),fix=put(i16(R_[0,still])),root=put(i16(np.array(RP)/4)),
            bell=mv.get('bell',True) and [put(i16(np.array(BP)/4)),put(i16(BQ))] or None,cam=mv['cam'],primary=mv['primary'],secondary=mv['secondary'])
    h=json.dumps(H,separators=(',',':')).encode();h+=b' '*(-len(h)%4);raw=struct.pack('<I',len(h))+h+b''.join(blobs)
    open(OUT,'wb').write(gzip.compress(raw,9,mtime=0));print('OUT verts',nv,'tris',len(T_)//3,'bones',len(DRIVEN),'raw KB',len(raw)//1024,'file KB',os.path.getsize(OUT)//1024)
def check():
    """planted joints must stay put, nothing may sink through the floor, and no joint may jump"""
    names=['foot.L','foot.R','toe3-1.L','toe3-1.R','wrist.L','wrist.R','lowerleg01.L','lowerleg01.R','lowerarm01.L','lowerarm01.R','head','root']
    for id_,mv in kbmoves.MOVES.items():
        if len(sys.argv)>2 and id_ not in sys.argv: continue
        tot=sum(d for d,_ in mv['seg']);n=round(tot*SPS);tr={k:[] for k in names};low=9;at=0;bl=9
        for f in range(n+1):
            reset();mv['pose'](api,kbmoves.phase(mv,f/n*tot if f<n else 0))
            for k in names: tr[k].append(PB[k].head.copy())
            if f%3==0:
                e=body.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();a_=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',a_);j=int(a_[2::3].argmin());z=a_[j*3+2]
                if z<low: low=z;at=f;part=driver(body.vertex_groups[max(body.data.vertices[j].groups,key=lambda g:g.weight if body.vertex_groups[g.group].name in RB else -1).group].name)
                e.to_mesh_clear();bl=min(bl,kb.matrix_world.translation.z-.082) if mv.get('bell',True) else bl
        drift={k:max((p-tr[k][0]).length for p in tr[k])*1000 for k in mv.get('fixed',[])}
        s_,w=max((max((a_-b_).length for a_,b_ in zip(v,v[1:])),k) for k,v in tr.items())
        print('CHK',id_,'frames',n,'| planted drift mm',{k:round(v,1) for k,v in drift.items()},'| lowest point mm',round(low*1000),part,'@',round(at/SPS,2),'s | bell clearance mm',round(bl*1000) if bl<9 else '-','| fastest',round(s_*SPS,1),'m/s',w)
if __name__=='__main__':
    if 'joints' in sys.argv:      # joints MOVE KEY...: where the shoulders, elbows and hands are
        for k in sys.argv[3:]:
            reset();kbmoves.MOVES[sys.argv[2]]['pose'](api,float(k));print('J',k,{n:[round(x,2) for x in PB[n].head] for n in('upperarm01.L','upperarm01.R','lowerarm01.R','wrist.R','lowerleg01.R','head','wrist.L')})
    elif 'info' in sys.argv:
        reset();[print('REST',n,[round(x,3) for x in PB[n].head]) for n in('root','upperleg01.L','lowerleg01.L','foot.L','toe3-1.L','spine01','upperarm01.L','lowerarm01.L','wrist.L','finger3-1.L','head')];print('REST',LEN,KNUCK,[round(x,3) for x in PB['toe3-1.L'].tail])
    elif 'check' in sys.argv: check()
    else: export()
