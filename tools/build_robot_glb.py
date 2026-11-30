import numpy as np, math, json
from pygltflib import *

# ---------- geometry ----------
def ellipsoid(rx,ry,rz,ns=36,nr=22):
    P=[];N=[];I=[]
    for i in range(nr+1):
        th=math.pi*i/nr
        for j in range(ns+1):
            ph=2*math.pi*j/ns
            x,y,z=math.sin(th)*math.cos(ph),math.cos(th),math.sin(th)*math.sin(ph)
            P.append((rx*x,ry*y,rz*z)); n=np.array((x/rx,y/ry,z/rz)); N.append(n/np.linalg.norm(n))
    for i in range(nr):
        for j in range(ns):
            a=i*(ns+1)+j; b=a+ns+1
            I+= [a,b,a+1, a+1,b,b+1]
    return P,N,I
def cylinder(rt,rb,h,seg=40):
    P=[];N=[];I=[]; slope=(rb-rt)/h
    for k,(y,r) in enumerate(((h/2,rt),(-h/2,rb))):
        for j in range(seg+1):
            a=2*math.pi*j/seg; c,s=math.cos(a),math.sin(a)
            P.append((r*c,y,r*s)); n=np.array((c,slope,s)); N.append(n/np.linalg.norm(n))
    for j in range(seg):
        a=j; b=j+seg+1; I+=[a,b,a+1,a+1,b,b+1]
    for y,r,ny in ((h/2,rt,1),(-h/2,rb,-1)):
        if r<=0: continue
        base=len(P); P.append((0,y,0)); N.append((0,ny,0))
        for j in range(seg+1):
            a=2*math.pi*j/seg; P.append((r*math.cos(a),y,r*math.sin(a))); N.append((0,ny,0))
        for j in range(seg):
            I+= [base,base+j+1,base+j+2] if ny>0 else [base,base+j+2,base+j+1]
    return P,N,I
def arc(R,r,a0,a1,seg=40,ts=12):
    P=[];N=[];I=[]
    for i in range(seg+1):
        a=math.radians(a0+(a1-a0)*i/seg); rad=np.array((math.cos(a),math.sin(a),0.))
        for j in range(ts+1):
            b=2*math.pi*j/ts; n=math.cos(b)*rad+math.sin(b)*np.array((0,0,1.))
            P.append(tuple(R*rad+r*n)); N.append(tuple(n))
    for i in range(seg):
        for j in range(ts):
            a=i*(ts+1)+j; b=a+ts+1; I+=[a,a+1,b,a+1,b+1,b]
    return P,N,I

# ---------- quaternion ----------
def qmul(a,b):
    x1,y1,z1,w1=a;x2,y2,z2,w2=b
    return (w1*x2+x1*w2+y1*z2-z1*y2, w1*y2-x1*z2+y1*w2+z1*x2, w1*z2+x1*y2-y1*x2+z1*w2, w1*w2-x1*x2-y1*y2-z1*z2)
def qaxis(ax,deg):
    h=math.radians(deg)/2; s=math.sin(h); return (ax[0]*s,ax[1]*s,ax[2]*s,math.cos(h))
def euler(x=0,y=0,z=0): return qmul(qaxis((0,0,1),z),qmul(qaxis((0,1,0),y),qaxis((1,0,0),x)))
def rotvec(q,v):
    x,y,z,w=q; vx,vy,vz=v
    t=(2*(y*vz-z*vy),2*(z*vx-x*vz),2*(x*vy-y*vx))
    return (vx+w*t[0]+(y*t[2]-z*t[1]), vy+w*t[1]+(z*t[0]-x*t[2]), vz+w*t[2]+(x*t[1]-y*t[0]))
def align_y(v):
    v=np.array(v,float); v/=np.linalg.norm(v); y=np.array((0,1.,0)); c=np.cross(y,v)
    if np.linalg.norm(c)<1e-6: return (0,0,0,1) if v[1]>0 else (1,0,0,0)
    ang=math.degrees(math.acos(np.clip(np.dot(y,v),-1,1))); ax=c/np.linalg.norm(c); return qaxis(ax,ang)
def inv(q): return (-q[0],-q[1],-q[2],q[3])

# ---------- materials ----------
MAT={}
def mat(name,col,met,rough,emis=None):
    m=Material(name=name,pbrMetallicRoughness=PbrMetallicRoughness(baseColorFactor=list(col)+[1],metallicFactor=met,roughnessFactor=rough),emissiveFactor=emis or [0,0,0])
    MAT[name]=m
mat("White",(.93,.93,.94),.05,.3); mat("Red",(.78,.07,.17),.1,.35); mat("DeepRed",(.56,.06,.15),.1,.4)
mat("Black",(.035,.035,.04),0.0,.4); mat("Visor",(.004,.004,.008),0.0,.32); mat("Gold",(.83,.62,.12),.85,.28,[.22,.14,.02])
mat("Glow",(1,.88,.9),0,.4,[1,.85,.88]); mat("Silver",(.78,.8,.83),.9,.25)
MATIDX={n:i for i,n in enumerate(MAT)}

# ---------- scene graph ----------
nodes=[];meshes=[];names={}
buf=bytearray(); bviews=[]; accs=[]
def push(arr,target=None):
    global buf
    while len(buf)%4: buf+=b'\0'
    off=len(buf); data=arr.tobytes(); buf+=data
    bviews.append(BufferView(buffer=0,byteOffset=off,byteLength=len(data),target=target)); return len(bviews)-1
def add_acc(arr,ctype,atype,target=None,minmax=False):
    bv=push(arr,target)
    kw={}
    if minmax: kw=dict(max=[float(x) for x in arr.reshape(len(arr),-1).max(0)],min=[float(x) for x in arr.reshape(len(arr),-1).min(0)])
    accs.append(Accessor(bufferView=bv,componentType=ctype,count=len(arr),type=atype,**kw)); return len(accs)-1
def add_mesh(geom,matname):
    P,N,I=geom; P=np.array(P,np.float32); N=np.array(N,np.float32); I=np.array(I,np.uint32)
    ap=add_acc(P,FLOAT,VEC3,ARRAY_BUFFER,True); an=add_acc(N,FLOAT,VEC3,ARRAY_BUFFER); ai=add_acc(I,UNSIGNED_INT,SCALAR,ELEMENT_ARRAY_BUFFER)
    meshes.append(Mesh(primitives=[Primitive(attributes=Attributes(POSITION=ap,NORMAL=an),indices=ai,material=MATIDX[matname])])); return len(meshes)-1
REST={}
def node(name,parent=None,t=(0,0,0),r=(0,0,0,1),s=(1,1,1),mesh=None):
    n=Node(name=name,translation=list(map(float,t)),rotation=list(map(float,r)),scale=list(map(float,s)),mesh=mesh,children=[])
    nodes.append(n); i=len(nodes)-1; names[name]=i
    if parent is not None: nodes[names[parent]].children.append(i)
    REST[name]=dict(t=tuple(t),r=tuple(r),s=tuple(s)); return i
def part(name,parent,geom,m,t=(0,0,0),r=(0,0,0,1),s=(1,1,1)): return node(name,parent,t,r,s,add_mesh(geom,m))

node("Armature")
node("Root","Armature")
node("Hips","Root",(0,.42,0)); part("HipsMesh","Hips",ellipsoid(.23,.1,.19),"Black")
node("Torso","Hips",(0,.1,0))
part("TorsoMesh","Torso",ellipsoid(.31,.29,.26),"White",(0,.27,0))
part("ChestEmblem","Torso",cylinder(.11,.11,.025,6),"Red",(0,.30,.252),euler(x=90))
part("ChestRing","Torso",cylinder(.15,.15,.012,6),"White",(0,.30,.245),euler(x=90))
part("Belt","Torso",ellipsoid(.30,.04,.25),"Red",(0,.05,0))
node("Head","Torso",(0,.56,0))
part("Neck","Head",cylinder(.09,.1,.12),"Black",(0,-.02,0))
part("HeadMesh","Head",ellipsoid(.5,.45,.45),"White",(0,.34,0))
part("Visor","Head",ellipsoid(.40,.29,.17),"Visor",(0,.36,.295))
part("HeadCap","Head",ellipsoid(.22,.06,.2),"Black",(0,.775,.05))
part("HeadStripe","Head",ellipsoid(.04,.05,.2),"Red",(0,.79,.02))
for sx,nm in ((1,"L"),(-1,"R")):
    part("EarRing"+nm,"Head",cylinder(.17,.17,.07,40),"Red",(sx*.50,.34,0),euler(z=90))
    part("EarCup"+nm,"Head",cylinder(.125,.125,.1,40),"Black",(sx*.515,.34,0),euler(z=90))
    node("Eye"+nm,"Head",(sx*.17,.40,.462)); add=add_mesh(arc(.075,.014,20,160),"Glow"); nodes[names["Eye"+nm]].mesh=add
node("Smile","Head",(0,.285,.468)); nodes[names["Smile"]].mesh=add_mesh(arc(.07,.013,205,335),"Glow")
# arms
for sx,nm in ((1,"L"),(-1,"R")):
    node("Shoulder"+nm,"Torso",(sx*.37,.40,0))
    part("ShoulderBall"+nm,"Shoulder"+nm,ellipsoid(.1,.1,.1),"Red")
    part("UpperArm"+nm,"Shoulder"+nm,ellipsoid(.085,.15,.085),"White",(0,-.14,0))
    node("Elbow"+nm,"Shoulder"+nm,(0,-.28,0)); part("ElbowBall"+nm,"Elbow"+nm,ellipsoid(.07,.07,.07),"Black")
    part("Forearm"+nm,"Elbow"+nm,ellipsoid(.075,.14,.075),"White",(0,-.13,0))
    part("Cuff"+nm,"Elbow"+nm,cylinder(.085,.085,.055,32),"Red",(0,-.235,0))
    node("Hand"+nm,"Elbow"+nm,(0,-.31,0)); part("Glove"+nm,"Hand"+nm,ellipsoid(.105,.105,.095),"White")
# legs
for sx,nm in ((1,"L"),(-1,"R")):
    node("Leg"+nm,"Hips",(sx*.14,-.04,0)); part("Thigh"+nm,"Leg"+nm,cylinder(.095,.09,.13,32),"White",(0,-.075,0))
    node("Knee"+nm,"Leg"+nm,(0,-.16,0)); part("KneeBall"+nm,"Knee"+nm,ellipsoid(.095,.09,.095),"Black")
    part("Shin"+nm,"Knee"+nm,cylinder(.09,.1,.13,32),"White",(0,-.075,0))
    node("Ankle"+nm,"Knee"+nm,(0,-.15,0)); part("Foot"+nm,"Ankle"+nm,ellipsoid(.14,.085,.22),"White",(0,-.02,.05)); part("Sole"+nm,"Ankle"+nm,ellipsoid(.15,.04,.235),"Black",(0,-.07,.05))
    part("Stripe"+nm,"Ankle"+nm,ellipsoid(.06,.03,.1),"Red",(0,.03,.12))

# rest pose
POSE={"ShoulderL":dict(z=15),"ElbowL":dict(x=-70),"ShoulderR":dict(z=-20),"ElbowR":dict(x=-100)}
for k,v in POSE.items():
    q=euler(**v); nodes[names[k]].rotation=list(q); REST[k]["r"]=q
# thumb on right hand pointing up in rest pose, trophy on left hand standing up in rest pose
def world_up_local(sh,el):
    q=qmul(REST[sh]["r"],REST[el]["r"]); return rotvec(inv(q),(0,1,0))
vR=world_up_local("ShoulderR","ElbowR"); vL=world_up_local("ShoulderL","ElbowL")
part("ThumbR","HandR",ellipsoid(.04,.085,.04),"White",tuple(np.array(vR)*.12),align_y(vR))
tq=align_y(vL); node("Trophy","HandL",tuple(np.array(vL)*.07),tq)
part("TrBase","Trophy",cylinder(.1,.115,.05,40),"Black",(0,.03,0)); part("TrBase2","Trophy",cylinder(.07,.09,.04,40),"Gold",(0,.075,0))
part("TrStem","Trophy",cylinder(.025,.035,.14,24),"Gold",(0,.16,0)); part("TrCup","Trophy",cylinder(.15,.06,.26,48),"Gold",(0,.34,0))
part("TrRim","Trophy",ellipsoid(.15,.015,.15),"Gold",(0,.47,0))
for sx in (1,-1):
    part("TrHandle"+("L" if sx>0 else "R"),"Trophy",arc(.08,.013,-70,70),"Gold",(sx*.17,.37,0),euler(z=0 if sx>0 else 180))

# ---------- animations ----------
anims=[]
def clip(name,chans,dur):
    samplers=[];channels=[]
    for (nd,path,keys) in chans:
        ts=np.array([k[0] for k in keys],np.float32); vs=[k[1] for k in keys]
        if path=="rotation": arr=np.array([euler(**v) if isinstance(v,dict) else v for v in vs],np.float32); at=VEC4
        else: arr=np.array(vs,np.float32); at=VEC3
        ai=add_acc(ts,FLOAT,SCALAR,None,True); ao=add_acc(arr,FLOAT,at)
        samplers.append(AnimationSampler(input=ai,output=ao,interpolation="LINEAR"))
        channels.append(AnimationChannel(sampler=len(samplers)-1,target=AnimationChannelTarget(node=names[nd],path=path)))
    anims.append(Animation(name=name,samplers=samplers,channels=channels))
def rot(nd,keys): return (nd,"rotation",keys)
def tr(nd,keys): return (nd,"translation",keys)
def sc(nd,keys): return (nd,"scale",keys)
H=REST["Hips"]["t"]; R0=REST["Root"]["t"]
SL=POSE["ShoulderL"]; EL=POSE["ElbowL"]; SR=POSE["ShoulderR"]; ER=POSE["ElbowR"]
def E(**k): return k
clip("Idle",[tr("Root",[(0,(0,0,0)),(1.5,(0,.04,0)),(3,(0,0,0))]),tr("Hips",[(0,H),(1.5,(H[0],H[1]+.01,H[2])),(3,H)])],3)
clip("Blink",[sc("EyeL",[(0,(1,1,1)),(4.6,(1,1,1)),(4.72,(1,.08,1)),(4.85,(1,1,1)),(5.2,(1,1,1))]),sc("EyeR",[(0,(1,1,1)),(4.6,(1,1,1)),(4.72,(1,.08,1)),(4.85,(1,1,1)),(5.2,(1,1,1))])],5.2)
clip("Head_Rotation",[rot("Head",[(0,E()),(1.5,E(y=14,z=-3)),(3,E()),(4.5,E(y=-14,z=3)),(6,E())])],6)
clip("Body_Movement",[rot("Torso",[(0,E()),(1,E(y=4,z=-1.5)),(2,E()),(3,E(y=-4,z=1.5)),(4,E())])],4)
clip("Arm_Movement",[rot("ShoulderL",[(0,E(**SL)),(1.5,E(x=-8,z=22)),(3,E(**SL))]),rot("ElbowL",[(0,E(**EL)),(1.5,E(x=-78)),(3,E(**EL))])],3)
clip("Hand_Gesture",[rot("HandR",[(0,E()),(.4,E(z=18)),(.8,E(z=-18)),(1.2,E())])],1.2)
clip("Thumbs_Up",[rot("ShoulderR",[(0,E(**SR)),(.6,E(x=-35,z=-30)),(1.6,E(x=-35,z=-30)),(2.2,E(**SR))]),rot("ElbowR",[(0,E(**ER)),(.6,E(x=-125)),(1.6,E(x=-125)),(2.2,E(**ER))])],2.2)
clip("Trophy_Lifting",[rot("ShoulderL",[(0,E(**SL)),(.9,E(x=-10,z=150)),(1.7,E(x=-10,z=150)),(2.6,E(**SL))]),rot("ElbowL",[(0,E(**EL)),(.9,E(x=-25)),(1.7,E(x=-25)),(2.6,E(**EL))])],2.6)
clip("Welcome_Wave",[rot("ShoulderR",[(0,E(**SR)),(.5,E(z=-135)),(2.0,E(z=-135)),(2.6,E(**SR))]),rot("ElbowR",[(0,E(**ER)),(.5,E(x=-25)),(2.0,E(x=-25)),(2.6,E(**ER))]),
    rot("HandR",[(0,E()),(.5,E()),(.8,E(z=28)),(1.1,E(z=-28)),(1.4,E(z=28)),(1.7,E(z=-28)),(2.0,E()),(2.6,E())]),rot("Head",[(0,E()),(.6,E(z=6,y=-8)),(2.0,E(z=6,y=-8)),(2.6,E())])],2.6)
clip("Wait",[rot("Torso",[(0,E(x=4)),(.6,E(x=7,z=-2)),(1.2,E(x=4))]),rot("Head",[(0,E(x=6,z=-5)),(.6,E(x=10,z=5)),(1.2,E(x=6,z=-5))]),tr("Root",[(0,(0,0,0)),(.6,(0,.03,0)),(1.2,(0,0,0))])],1.2)
clip("Victory_Celebration",[tr("Root",[(0,(0,0,0)),(.3,(0,.5,0)),(.6,(0,0,0)),(.9,(0,.5,0)),(1.2,(0,0,0)),(2.2,(0,0,0))]),
    rot("ShoulderL",[(0,E(**SL)),(.3,E(z=165)),(1.8,E(z=165)),(2.2,E(**SL))]),rot("ElbowL",[(0,E(**EL)),(.3,E(x=-10)),(1.8,E(x=-10)),(2.2,E(**EL))]),
    rot("ShoulderR",[(0,E(**SR)),(.3,E(z=-165)),(1.8,E(z=-165)),(2.2,E(**SR))]),rot("ElbowR",[(0,E(**ER)),(.3,E(x=-10)),(1.8,E(x=-10)),(2.2,E(**ER))]),
    rot("Head",[(0,E()),(.3,E(x=-8,z=8)),(.9,E(x=-8,z=-8)),(1.2,E(x=-8)),(2.2,E())])],2.2)
clip("Disappointed",[rot("Head",[(0,E()),(.5,E(x=24)),(1.6,E(x=24)),(2.2,E())]),rot("Torso",[(0,E()),(.5,E(x=9)),(1.6,E(x=9)),(2.2,E())]),
    rot("ShoulderL",[(0,E(**SL)),(.5,E(x=0,z=6)),(1.6,E(x=0,z=6)),(2.2,E(**SL))]),rot("ElbowL",[(0,E(**EL)),(.5,E(x=-25)),(1.6,E(x=-25)),(2.2,E(**EL))]),
    rot("ShoulderR",[(0,E(**SR)),(.5,E(z=-6)),(1.6,E(z=-6)),(2.2,E(**SR))]),rot("ElbowR",[(0,E(**ER)),(.5,E(x=-20)),(1.6,E(x=-20)),(2.2,E(**ER))]),
    tr("Root",[(0,(0,0,0)),(.5,(0,-.03,0)),(1.6,(0,-.03,0)),(2.2,(0,0,0))])],2.2)

g=GLTF2(scene=0,scenes=[Scene(nodes=[0])],nodes=nodes,meshes=meshes,materials=list(MAT.values()),accessors=accs,bufferViews=bviews,animations=anims,
        buffers=[Buffer(byteLength=len(buf))],asset=Asset(version="2.0",generator="ALLIED-TEK procedural robot builder (Python/pygltflib)"))
g.set_binary_blob(bytes(buf)); g.save_binary('/tmp/rb/robot.glb')
import os; print(os.path.getsize('/tmp/rb/robot.glb'),len(nodes),len(meshes),[a.name for a in anims])
