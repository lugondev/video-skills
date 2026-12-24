"""blender -b -P film.py -- OUTDIR [--range a:b] [--only t,t] [--pct 50] [--samples 24]
Zero-G Dive: floating product + exploded view + FPV fly-through, no hands. One world, one camera path; frames named by film time. 1 unit = 10 mm."""
import sys,os,math,argparse;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from scene import *
ap=argparse.ArgumentParser();ap.add_argument("out");ap.add_argument("--range",default="0:1624");ap.add_argument("--only",default="");ap.add_argument("--pct",type=int,default=100);ap.add_argument("--samples",type=int,default=12);A=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
FPS=30;CUT=47.05
cl=lambda x:max(0.,min(1.,x));seg=lambda t,a,b:cl((t-a)/(b-a));lerp=lambda a,b,k:a+(b-a)*k
io=lambda k:cl(k)**2*(3-2*cl(k));outq=lambda k:1-(1-cl(k))**3
def back(k):k=cl(k)-1;return 1+2.2*k**3+1.2*k*k
def ks(t,*k):
    if t<=k[0][0]:return k[0][1]
    for (a,x),(b,y) in zip(k,k[1:]):
        if t<=b:return lerp(x,y,io((t-a)/(b-a)))
    return k[-1][1]
D=math.radians
def E(p=(0,0,0),r=(0,0,0)):return Matrix.Translation(p)@Euler([D(a) for a in r]).to_matrix().to_4x4()
sc=setup(A.samples);sc.render.resolution_percentage=A.pct;M=materials()
def tint(n,c,r=None):
    b=M[n].node_tree.nodes["Principled BSDF"];b.inputs["Base Color"].default_value=hexc(c)
    if r:b.inputs["Roughness"].default_value=r
tint("wallp","#2b2f38");tint("bench","#33363e",.45);tint("dark","#23252b");tint("card","#c9c3b6")
world(M);sc.world.node_tree.nodes["Background"].inputs[1].default_value=.16
for n,e in(("key",60000),("fill",9000),("rim",62000),("in",60000)):bpy.data.lights[n].energy=e
KEYED=[];VALS=[]
def node(n,par=None):
    e=empty(n,par);e.rotation_mode="QUATERNION";KEYED.append(e);return e
def emis(m,c):
    b=m.node_tree.nodes["Principled BSDF"];b.inputs["Emission Color"].default_value=hexc(c);return b.inputs["Emission Strength"]
steel=mat("steel","#d9dde4",.34,.45);steel2=mat("steel2","#59606d",.45,.3);lcdm=mat("lcdm","#c9d6bd",.4);emis(lcdm,"#c9d6bd").default_value=.75;inkm=mat("inkm","#14161a",.6)
hot=[emis(M["wall"],"#ff2400"),emis(M["fill"],"#ff2400")]
def ghost(n,alpha=1,e=3.2):
    m=mat(n,"#c7f36b",.5);emis(m,"#c7f36b").default_value=e;t=m.node_tree;b=t.nodes["Principled BSDF"];out=next(x for x in t.nodes if x.type=="OUTPUT_MATERIAL")
    v=t.nodes.new("ShaderNodeValue");tr=t.nodes.new("ShaderNodeBsdfTransparent");mx=t.nodes.new("ShaderNodeMixShader");t.links.new(v.outputs[0],mx.inputs[0]);t.links.new(tr.outputs[0],mx.inputs[1]);t.links.new(b.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],out.inputs["Surface"]);return m,v
gm,gv=ghost("ghost");pm,pv=ghost("plane",1,.9);cm_,cv=ghost("circ")
O=Vector((0,14,26))
ROOT=node("root");SH=node("shrink",ROOT);PART={}
def shape(o,name,arr):
    if not o.data.shape_keys:o.shape_key_add(name="Basis")
    k=o.shape_key_add(name=name);k.data.foreach_set("co",(arr*.1).ravel());k.value=0;return k
FOOT=[];FAT=[];TIGHT=[]
for n in("base","b1","b2","b3","lid","ring"):
    d=np.load(f"{MESH}/{n}.npz");e=node(n,SH);PART[n]=e
    for k,m in(("wall","wall"),("fill","fill"),("top","wall")):
        if k+"_v" in d and len(d[k+"_v"]):
            o=npmesh(n+k,d[k+"_v"],d[k+"_f"],M[m],e)
            if n!="ring" and k=="wall":o.data.polygons.foreach_set("use_smooth",np.zeros(len(o.data.polygons),bool))
            for s,L in(("foot",FOOT),("fat",FAT),("tight",TIGHT)):
                if f"{k}_{s}" in d:L.append(shape(o,s,d[f"{k}_{s}"]))
# design-size frame
def rod(a,b,r,m,par):
    a,b=Vector(a),Vector(b);o=cyl("rod",r,(b-a).length,(a+b)/2,m,par,v=10,bev=0);o.rotation_euler=(b-a).to_track_quat("Z","Y").to_euler();return o
GH=node("ghosts",ROOT)
for y in(-2.5,2.5):
    for z in(0,4):rod((-5,y,z),(5,y,z),.022,gm,GH)
    for x in(-5,5):rod((x,y,0),(x,y,4),.022,gm,GH)
for x in(-5,5):
    for z in(0,4):rod((x,-2.5,z),(x,2.5,z),.022,gm,GH)
box("gp",(.06,5,4),(4.97,0,2),pm,ROOT,0)
em,ev=ghost("edge")
for y in(-2.5,2.5):rod((-5,y,2.12),(5,y,2.12),.009,em,ROOT)
for x in(-5,5):rod((x,-2.5,2.12),(x,2.5,2.12),.009,em,ROOT)
bpy.ops.mesh.primitive_torus_add(major_radius=1.0,minor_radius=.022,major_segments=96,minor_segments=10);tc=bpy.context.object;tc.data.materials.append(cm_);tc.parent=ROOT;tc.location=(2.4,0,4.02)
PL=node("plate",ROOT);box("pl",(15,9.5,.16),(0,0,-.09),M["plate"],PL,.05);bump(M["plate"],45,.5,4,.01)
class Caliper:
    """measures along local X between jaws, jaws point -Z, faces -Y; w = opening"""
    def __init__(s,name,texts,flip=0):
        s.root=node(name);s.f=node(name+"f",s.root);s.m=node(name+"m",s.root)
        def prism(pts,th,m,par,y=0):
            v=[(x,y-th/2,z) for x,z in pts]+[(x,y+th/2,z) for x,z in pts];n=len(pts);me=bpy.data.meshes.new("pr");me.from_pydata(v,[],[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]);me.update();o=link(bpy.data.objects.new("pr",me),par);me.materials.append(m)
            import bmesh
            bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free();b=o.modifiers.new("b","BEVEL");b.width=.035;b.segments=2;return o
        J=[(0,-3.3),(-.28,-3.3),(-.95,-1.2),(-1.15,.5),(0,.5)]
        prism(J,.3,steel,s.f);prism([(-x,z) for x,z in J],.3,steel,s.m)
        box("beam",(19,.2,.9),(8.4,.02,.75),steel,s.f,.03)
        for i in range(0,181):
            h=.34 if i%10==0 else(.24 if i%5==0 else .15);box("tk",(.018,.01,h),(i*.1,-.085,1.17-h/2),inkm,s.f,0) if i%2==0 or i%5==0 else None
        box("body",(3.7,.62,1.75),(1.95,0,.8),steel2,s.m,.12);box("lcd",(2.5,.05,1.0),(1.75,-.32,.92),lcdm,s.m,.03)
        cyl("wh",.24,.5,(2.9,0,-.2),steel,s.m,rot=(math.pi/2,0,0));cyl("bt",.13,.12,(3.35,-.33,.95),M["spool"],s.m,rot=(math.pi/2,0,0))
        s.tx=[]
        for tx in texts:
            c=bpy.data.curves.new("t","FONT");c.body=tx;c.size=.78;c.align_x="CENTER";c.align_y="CENTER";c.extrude=.002;c.materials.append(inkm);n=node("t"+tx,s.m);o=link(bpy.data.objects.new("t",c),n);o.location=(1.75,-.352,.92);o.rotation_euler=(math.pi/2,math.pi*flip,0);s.tx.append(n)
    def set(s,X,w,i):
        s.root.matrix_basis=X;s.f.matrix_basis=E((-w/2,0,0));s.m.matrix_basis=E((w/2,0,0))
        for k,n in enumerate(s.tx):n.matrix_basis=Matrix.Scale(1 if k==i else 0.0001,4)
C1=Caliper("c1",["132.6","118.3","107.9","100.0","99.8","99.6","99.4"]);C2=Caliper("c2",["61.2","55.0","50.0","49.8","49.7"],1)
C1.root.parent=C2.root.parent=ROOT
# bolt: hex socket head + thread
BO=node("bolt",ROOT);cyl("sh",.86,4.6,(0,0,-2.3),steel,BO,v=96)
def helix(r0,r1,p,n,par):
    N=64;v=[];f=[];K=int(n*N)
    for i in range(K+1):
        a=2*math.pi*i/N;z=-.25-p*i/N
        for r,dz in((r0,-p*.42),(r1,0),(r0,p*.42)):v.append((r*math.cos(a),r*math.sin(a),z+dz))
        if i:b=3*i;f+=[(b-3,b-2,b+1,b),(b-2,b-1,b+2,b+1)]
    me=bpy.data.meshes.new("hx");me.from_pydata(v,[],f);me.polygons.foreach_set("use_smooth",np.ones(len(f),bool));me.materials.append(steel);link(bpy.data.objects.new("hx",me),par)
helix(.86,.97,.24,17.5,BO);cyl("hd",1.5,1.1,(0,0,.55),steel,BO,v=96,bev=.08);cyl("sk",.72,.05,(0,0,1.1),inkm,BO,v=6,bev=0)
cam=camera(30);cam.rotation_mode="QUATERNION";KEYED.append(cam);foc=node("focus");cam.data.dof.focus_object=foc;cam.data.clip_start=.02
fl=bpy.data.lights.new("follow","AREA");fl.size=1.2;fl.energy=0;flo=link(bpy.data.objects.new("follow",fl),cam);flo.location=(.9,.9,.2)

def pose(t):
    """block root without bob: origin at the centre of the block"""
    yaw=ks(t,(0,-60),(1.2,-12),(5.4,-16),(6.8,-6),(8.4,-6),(9.6,-24),(12.6,-18),(13.8,-6),(23.2,-6),(24.4,32),(28.9,26),(30.5,-20),(35.3,-14),(36.4,-4),(40.2,-4),(41.3,0)) if t<CUT else lerp(-34,-14,outq(seg(t,CUT,51)))
    if t<CUT:
        pit=ks(t,(0,24),(1.2,0),(40.1,0),(41.4,90));dx=ks(t,(40.1,0),(41.4,-2.4));k=1-back(seg(t,-.25,1.15));p=(dx+2*k,9*k,4*k)
    else:pit=0;p=(0,0,0)
    return E(tuple(O))@E(p)@E((0,0,0),(pit,0,yaw))
def bob(t):
    a=ks(t,(1,1),(6,1),(6.8,.12),(8.3,.12),(9.4,1),(13,1),(14,.05),(23,.05),(24.2,.8),(35,.8),(36.3,.1),(40,.1),(41.3,.6),(45,.4),(45.8,.05),(47.04,.05),(47.06,1))
    return E((.07*a*math.sin(t*1.1),0,.16*a*math.sin(t*1.7)),(1.1*a*math.sin(t*1.3+1),1.0*a*math.sin(t*.9),.8*a*math.sin(t*.7)))
def parts(t):
    z=dict.fromkeys(PART,0.)
    if t<CUT:
        k=io(seg(t,8.55,9.6))*(1-io(seg(t,12.55,13.25)));z["base"]-=2.6*k;z["ring"]+=5.4*k
        k=back(seg(t,26.35,27.3))*(1-io(seg(t,29.3,30.0)))
        for i,n in enumerate(("base","b1","b2","b3","lid")):z[n]+=(i-2)*1.0*k
        k=io(seg(t,35.35,36.4))*(1-io(seg(t,39.95,40.75)));z["b3"]+=7.5*k;z["lid"]+=10.5*k;z["ring"]+=9*k
    else:
        z["base"]=-3.2*(1-back(seg(t,47.05,47.5)));k=5*(1-back(seg(t,47.4,47.95)))
        for i,n in enumerate(("b1","b2","b3","lid")):z[n]=k*(1+.22*i)
        z["ring"]=11*(1-outq(seg(t,47.95,48.6)))
    return z
KW=[(0,"W",(0,-21,7),(0,0,-.8)),(2.5,"W",(-1,-27,8),(.9,0,-1.2)),(5.35,"W",(.5,-25.5,7),(1.2,0,-1)),(6.8,"L",(4.55,-5.6,1.9),(4.86,-2.5,1.25)),(8.25,"L",(4.75,-4.3,1.75),(4.93,-2.5,1.35)),
(9.6,"W",(0,-26.5,8),(0,0,-1.1)),(12.4,"W",(-.8,-25.5,7.4),(0,0,-1.1)),(14.0,"L",(-8.5,-9.5,.2),(-4.2,-2.4,-1.9)),(15.6,"L",(-7.3,-5.9,-1.05),(-4.7,-2.5,-1.75)),(18.0,"L",(-7.0,-5.6,-1.2),(-4.75,-2.5,-1.75)),(23.0,"L",(-6.0,-6.2,-1.1),(-4.5,-2.5,-1.75)),
(24.5,"W",(-3.4,-26,15),(-.7,0,-.8)),(26.4,"W",(-2.4,-26,14.5),(-.7,0,-1.0)),(28.9,"W",(0,-23,10),(0,0,-1.7)),(33,"W",(1,-21,7),(0,0,-1)),(35.3,"W",(0,-20.5,7),(0,0,-1)),
(36.5,"L",(-5.2,-5.2,3.4),(-2.6,-2.3,.1)),(37.4,"L",(-3.5,-3.05,1.05),(-2.75,-2.42,.1)),(38.8,"L",(-2.5,-2.95,.95),(-1.7,-2.42,.1)),(39.8,"L",(-.6,-2.3,.85),(1.6,-1.0,.05)),
(41.4,"W",(0,-17,1.5),(0,0,-.6)),(44.6,"W",(.2,-13.5,.4),(0,0,-.35)),(45.8,"W",(0,-9.5,0),(0,0,0)),(CUT,"W",(0,5,0),(0,17,0))]
K2=[(CUT,"W",(-2,-26,10),(0,0,.2)),(50,"W",(0,-26,8),(0,0,-.4)),(54.13,"W",(1,-27.5,7.4),(0,0,-1.0))]
def abskeys(K):
    R=[]
    for t,m,p,q in K:
        X=pose(min(t,CUT-1e-4) if K is KW else t) if m=="L" else E(tuple(O));R.append((t,[*(X@Vector(p)),*(X@Vector(q))]))
    return R
PA,PB=abskeys(KW),abskeys(K2)
def path(t):
    K=PA if t<CUT else PB
    if t>=K[-1][0]:v=K[-1][1];return Vector(v[:3]),Vector(v[3:])
    i=next(j for j in range(len(K)-1) if t<=K[j+1][0]);v=[]
    def m(j,c):
        if j==0 or j==len(K)-1:return 0
        h0,h1=K[j][0]-K[j-1][0],K[j+1][0]-K[j][0];a,b=(K[j][1][c]-K[j-1][1][c])/h0,(K[j+1][1][c]-K[j][1][c])/h1
        return 0 if a*b<=0 else (h0+h1)*3/((2*h1+h0)/a+(h1+2*h0)/b)
    h=K[i+1][0]-K[i][0];u=(t-K[i][0])/h
    for c in range(6):
        a,b=K[i][1][c],K[i+1][1][c];v.append((2*u**3-3*u*u+1)*a+(u**3-2*u*u+u)*h*m(i,c)+(3*u*u-2*u**3)*b+(u**3-u*u)*h*m(i+1,c))
    return Vector(v[:3]),Vector(v[3:])
SMALL=Matrix.Translation((0,0,-500))
def upd(t):
    X=pose(t);R=X@bob(t)@E((0,0,-2));ROOT.matrix_basis=R
    s=ks(t,(3.4,1),(4.95,.994),(8.3,.994),(8.6,1),(23.3,1),(23.4,.994),(27.2,.994),(28.9,.945),(33.5,.945),(34.6,1))if t<CUT else 1
    ax=-(1-s)*5*(1 if t<9 else 0);SH.matrix_basis=E((ax,0,2*(1-s)*0))@Matrix.Diagonal((s,s,1,1))
    for n,z in parts(t).items():PART[n].matrix_basis=E((0,0,z))
    for k in FOOT:VALS.append((k,"value",ks(t,(13.2,0),(14.5,0),(15.6,1),(18.4,1),(19.1,.72),(19.9,.72),(20.5,.42),(21.6,.42),(23.0,0))))
    for k in FAT:VALS.append((k,"value",ks(t,(35.4,0),(36.4,0),(37.2,1),(38.7,1),(39.7,0))))
    for k in TIGHT:VALS.append((k,"value",ks(t,(40.2,0),(41.2,0),(42.3,1),(44.8,1),(45.8,0)) if t<CUT else 0))
    h=ks(t,(26.4,0),(27.0,.55),(27.3,.55),(28.9,0));[VALS.append((x,"default_value",h)) for x in hot[1:]];VALS.append((hot[0],"default_value",h*.28))
    VALS.append((gv.outputs[0],"default_value",ks(t,(14.0,0),(14.5,1),(22.9,1),(23.3,0),(27.1,0),(27.6,1),(34.8,1),(35.3,0))))
    VALS.append((pv.outputs[0],"default_value",ks(t,(5.9,0),(6.5,.9),(8.3,.9),(8.6,0))))
    VALS.append((cv.outputs[0],"default_value",ks(t,(41.6,0),(42.1,1),(45.9,1),(46.2,0))))
    VALS.append((ev.outputs[0],"default_value",ks(t,(36.3,0),(36.8,1),(39.7,1),(40.1,0))))
    k=back(seg(t,13.1,13.9))*(1-io(seg(t,23.0,23.8)));PL.matrix_basis=E((0,0,-16*(1-k)))if k>.001 else SMALL
    # calipers
    if 1.3<t<6.6:
        a=back(seg(t,1.35,2.4));w=ks(t,(2.4,13.2),(3.55,10.0),(3.7,10.0),(4.95,9.94));up=11*(1-a)+12*io(seg(t,5.55,6.35));i=0 if w>12.2 else 1 if w>11.2 else 2 if w>10.05 else 3 if t<4.1 else 4 if t<4.4 else 5 if t<4.75 else 6
        C1.set(E((ax,-1.2,5.0+up),(0,0,0)),w,i)
    elif 23.4<t<27.3:
        w=ks(t,(24.6,12.8),(25.75,9.94));C1.set(E((0,-.4,5.0+13*(1-outq(seg(t,23.5,24.5)))+14*io(seg(t,26.3,27.1)))),w,0 if w>12 else 1 if w>11 else 2 if w>10 else 6)
    else:C1.set(SMALL,10,0)
    if 23.4<t<27.3:
        w=ks(t,(24.2,7.4),(25.1,4.968));q=14*(1-outq(seg(t,23.4,24.3)))+15*io(seg(t,26.3,27.1))
        C2.set(E((-7.2-q,0,1.4))@Matrix(((0,0,-1,0),(-1,0,0,0),(0,1,0,0),(0,0,0,1)))@Matrix.Rotation(math.pi,4,"Z") if False else E((-7.2-q,0,1.4))@Matrix(((0,0,-1,0),(1,0,0,0),(0,-1,0,0),(0,0,0,1))),w,0 if w>6 else 1 if w>5.2 else 4)
    else:C2.set(SMALL,5,0)
    if t>CUT+1:
        k=seg(t,48.7,49.75);BO.matrix_basis=E((2.4,0,4.0+13*(1-outq(k))),(0,0,-900*(1-outq(k))))
    else:BO.matrix_basis=SMALL
    p,q=path(t);z=(q-p).normalized();r=z.to_track_quat("-Z","Y")
    p0,_=path(max(t-.05,CUT if t>=CUT else 0));side=(p-p0).dot(r@Vector((1,0,0)))/.05;n=lambda f,a:math.sin(t*f+a)+.5*math.sin(t*f*1.73+a*2)
    d=(q-p).length;am=.0035*d
    cam.matrix_basis=Matrix.Translation(p+Vector((am*n(1.1,0),am*n(.9,2),am*n(1.3,1))))@r.to_matrix().to_4x4()@Matrix.Rotation(D(max(-7,min(7,-side*.45))),4,"Z")
    foc.matrix_basis=Matrix.Translation(q);VALS.append((cam.data.dof,"aperture_fstop",max(.03,.03*(25/d)**1.15)*ks(t,(5.6,5),(7,1),(23.0,1),(24.0,5),(26.4,5),(27.2,1))))
    VALS.append((fl,"energy",ks(t,(6,0),(7,60),(8.2,60),(9,0),(13.6,0),(15,70),(23,70),(24,0),(36,0),(37,60),(39.8,60),(40.5,0),(45.4,0),(46.2,130),(47.04,130),(47.06,0))))
only=[round(float(x)*FPS) for x in A.only.split(",")] if A.only else None
r0,r1=(min(only),max(only)+1) if only else map(int,A.range.split(":"))
# infill (4 M vertices) is only drawn while the block is open: 2.7 -> 0.7 s a frame
HID={o:n for n,e in PART.items() for o in e.children if o.name.startswith(n+"fill")}
def bake(f):
    VALS.clear();t=max(0,f/FPS);upd(t);z=parts(t);gap=lambda t:max(parts(t).values())-min(parts(t).values())
    opened=max(gap(t+d) for d in(-.04,0,.04))>1e-3
    for o,n in HID.items():o.hide_render=not opened or z[n]>6.5;o.keyframe_insert("hide_render",frame=f)
    for o in KEYED:
        for k in("location","rotation_quaternion","scale"):o.keyframe_insert(k,frame=f)
    for o,a,x in VALS:setattr(o,a,x);o.keyframe_insert(a,frame=f)
for o in KEYED:o.matrix_parent_inverse=Matrix()
for f in (sorted({g+d for g in only for d in(-1,0,1)}) if only else range(r0-1,r1+1)):bake(f)
cutf=math.ceil(CUT*FPS)
for act in bpy.data.actions:
    for fc in (c for l in act.layers for s in l.strips for cb in s.channelbags for c in cb.fcurves):
        for k in fc.keyframe_points:k.interpolation="CONSTANT" if round(k.co.x)==cutf-1 else "LINEAR"
os.makedirs(A.out,exist_ok=True);sc.render.image_settings.file_format="JPEG";sc.render.image_settings.quality=96;sc.render.use_overwrite=False
sc.render.motion_blur_shutter=.45;sc.eevee.motion_blur_steps=1;sc.render.use_motion_blur=not only
if only:
    for f in only:sc.frame_set(f);sc.render.filepath=f"{A.out}/p_{f:05d}";sc.render.use_overwrite=True;bpy.ops.render.render(write_still=True)
else:sc.frame_start,sc.frame_end=r0,r1-1;sc.render.filepath=A.out+"/f_";bpy.ops.render.render(animation=True)
print("DONE",A.range,flush=True)
