"""POV workbench: gloved hands holding real sliced infill. 1 unit = 10 mm."""
import bpy,math,numpy as np,os
from mathutils import Matrix,Vector,Euler
HERE=os.path.dirname(os.path.abspath(__file__));MESH=os.path.join(HERE,"..","mesh")
def hexc(h):
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)];return tuple(x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c)+(1,)
def mat(n,c,rough=.5,metal=0,**k):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=hexc(c);b.inputs["Roughness"].default_value=rough;b.inputs["Metallic"].default_value=metal
    for a,v in k.items(): b.inputs[a.replace("_"," ")].default_value=v
    return m
def bump(m,scale,strength,detail=3,dist=.02,stretch=None):
    t=m.node_tree;n=t.nodes.new("ShaderNodeTexNoise");n.inputs["Scale"].default_value=scale;n.inputs["Detail"].default_value=detail
    co=t.nodes.new("ShaderNodeTexCoord");src=co.outputs["Object"]
    if stretch: mp=t.nodes.new("ShaderNodeMapping");mp.inputs["Scale"].default_value=stretch;t.links.new(src,mp.inputs[0]);src=mp.outputs[0]
    t.links.new(src,n.inputs["Vector"]);b=t.nodes.new("ShaderNodeBump");b.inputs["Strength"].default_value=strength;b.inputs["Distance"].default_value=dist
    t.links.new(n.outputs[0],b.inputs["Height"]);t.links.new(b.outputs[0],t.nodes["Principled BSDF"].inputs["Normal"]);return m
def link(o,par=None):
    bpy.context.scene.collection.objects.link(o)
    if par:o.parent=par
    return o
def empty(n,par=None):return link(bpy.data.objects.new(n,None),par)
def box(n,s,loc,m,par=None,bev=.06,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.name=n;o.scale=s;bpy.ops.object.transform_apply(scale=True);o.location=loc;o.rotation_euler=rot;o.data.materials.append(m);o.parent=par
    if bev: b=o.modifiers.new("b","BEVEL");b.width=bev;b.segments=3;o.modifiers.new("w","WEIGHTED_NORMAL")
    bpy.ops.object.shade_smooth();return o
def cyl(n,r,d,loc,m,par=None,rot=(0,0,0),v=64,bev=.03):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=d,vertices=v);o=bpy.context.object;o.name=n;o.location=loc;o.rotation_euler=rot;o.data.materials.append(m);o.parent=par
    if bev: b=o.modifiers.new("b","BEVEL");b.width=bev;b.segments=2;b.limit_method="ANGLE"
    bpy.ops.object.shade_auto_smooth() if hasattr(bpy.ops.object,"shade_auto_smooth") else bpy.ops.object.shade_smooth();return o
def npmesh(n,v,f,m,par=None,s=.1):
    me=bpy.data.meshes.new(n);me.vertices.add(len(v));me.vertices.foreach_set("co",(v*s).ravel());me.loops.add(f.size);me.loops.foreach_set("vertex_index",f.ravel());me.polygons.add(len(f));me.polygons.foreach_set("loop_start",np.arange(0,f.size,4,dtype="i4"));me.update(calc_edges=True);me.polygons.foreach_set("use_smooth",np.ones(len(f),bool));me.materials.append(m)
    return link(bpy.data.objects.new(n,me),par)
FINGERS=["index-finger","middle-finger","ring-finger","pinky-finger"]
class Hand:
    """WebXR generic hand (MIT). Local: fingers -Z, thumb +Y, palm -X. Joints are flat, so FK is done here."""
    def __init__(s,name,glove,par,mirror=False):
        have=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=os.path.join(HERE,"hand.glb"));new=[o for o in bpy.data.objects if o not in have]
        s.arm=next(o for o in new if o.type=="ARMATURE");s.mesh=next(o for o in new if o.type=="MESH" and "hand" in o.name.lower())
        for o in new:
            if o not in(s.arm,s.mesh): bpy.data.objects.remove(o)
        s.root=empty(name,par);s.flip=empty(name+"_f",s.root);s.flip.scale=(-10*10 if mirror else 100,100,100);s.arm.parent=s.flip;s.arm.matrix_parent_inverse=Matrix()
        for md in s.mesh.modifiers: md.show_viewport=True
        me=s.mesh.data;me.materials.clear();me.materials.append(glove)
        import bmesh
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bm.to_mesh(me);bm.free()
        d=s.mesh.modifiers.new("puff","DISPLACE");d.strength=.0009;d.mid_level=0
        u=s.mesh.modifiers.new("sub","SUBSURF");u.levels=2;u.render_levels=2
        me.polygons.foreach_set("use_smooth",np.ones(len(me.polygons),bool))
        s.rest={b.name:(s.arm.matrix_basis@b.matrix_local).copy() for b in s.arm.data.bones};s.rot=s.arm.matrix_basis.copy()
        s.P={k:v.translation.copy() for k,v in s.rest.items()}
        for b in s.arm.pose.bones:b.rotation_mode="QUATERNION"
    def pose(s,curl,spread=(6,1,-4,-9),thumb=(0,0,0,10,10),frame=None):
        """curl: per finger (proximal, intermediate, distal) degrees; thumb: metacarpal x,y,z then two flexions"""
        W={"wrist":Matrix()}
        about=lambda M,p,R:M@Matrix.Translation(p)@R@Matrix.Translation(-p)
        r=lambda a,ax:Matrix.Rotation(math.radians(a),4,ax)
        for i,f in enumerate(FINGERS):
            c=curl[i];M=Matrix();W[f+"-metacarpal"]=M
            for j,(bn,a) in enumerate((("phalanx-proximal",c[0]),("phalanx-intermediate",c[1]),("phalanx-distal",c[2]))):
                n=f"{f}-{bn}";R=r(a,"Y")
                if j==0:R=r(spread[i],"X")@R
                M=about(M,s.P[n],R);W[n]=M
            W[f+"-tip"]=M
        M=about(Matrix(),s.P["thumb-metacarpal"],r(thumb[0],"X")@r(thumb[1],"Y")@r(thumb[2],"Z"));W["thumb-metacarpal"]=M
        ax=(s.P["thumb-tip"]-s.P["thumb-phalanx-proximal"]).cross(Vector((-1,0,0))).normalized()
        for n,a in(("thumb-phalanx-proximal",thumb[3]),("thumb-phalanx-distal",thumb[4])):
            M=about(M,s.P[n],Matrix.Rotation(math.radians(a),4,ax));W[n]=M
        W["thumb-tip"]=M;s.W=W;inv=s.rot.inverted()
        for b in s.arm.pose.bones:
            b.matrix_basis=b.bone.matrix_local.inverted()@inv@W[b.name]@s.rest[b.name]
            if frame is not None:
                b.keyframe_insert("location",frame=frame);b.keyframe_insert("rotation_quaternion",frame=frame)
def sleeve(par,m_c,m_s,mirror):
    # glove cuff and hoodie sleeve along local +Z from the wrist
    for n,prof,m in(("cuff",[(3.0,4.5),(3.25,5.6),(3.45,7.2),(3.5,8.4),(3.62,8.5),(3.6,8.7),(3.4,8.7)],m_c),("sleeve",[(3.6,7.7),(4.0,7.75),(4.25,8.1),(4.25,10),(4.05,10.3),(4.6,11.5),(4.9,15),(5.3,30),(5.6,60)],m_s)):
        N=48;v=[];f=[]
        for r,z in prof:
            for i in range(N):
                a=2*math.pi*i/N;v.append((r*.86*math.cos(a)+3.2,r*math.sin(a)*1.02-.8,z))
        for j in range(len(prof)-1):
            for i in range(N):f.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
        me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.materials.append(m);o=link(bpy.data.objects.new(n,me),par);o.scale=(-1 if mirror else 1,1,1);u=o.modifiers.new("s","SUBSURF");u.levels=u.render_levels=2;me.polygons.foreach_set("use_smooth",np.ones(len(me.polygons),bool))
def tile(name,par,M,lab=None):
    d=np.load(f"{MESH}/{name}.npz");e=empty("tile_"+(lab or name),par);e["parts"]=[]
    for k,m in(("wall",M["wall"]),("fill",M["fill"]),("top",M["fill"])):
        if len(d[k+"_v"]):npmesh(f"{name}_{k}",d[k+"_v"],d[k+"_f"],m,e)
    return e
def materials():
    M={"fill":bump(mat("fill","#ff5a24",.45),9,.25,dist=.01),"wall":bump(mat("wall","#efe9dc",.5),9,.2,dist=.01),"glove":mat("glove","#3b3e47",.58),"cuff":mat("cuff","#2b2d35",.55),"sleeve":mat("sleeve","#4a4e59",.95,Sheen_Weight=.4),
    "bench":mat("bench","#c9bfae",.6),"dark":mat("dark","#3a3d46",.5),"grey":mat("grey","#8d9097",.35,.6),"plate":mat("plate","#33363d",.75),"brass":mat("brass","#e0a03a",.25,1),"card":mat("card","#fffdf8",.7),"lime":mat("lime","#c7f36b",.5),"wallp":mat("wallp","#ece7dc",.9),"spool":mat("spool","#ff552e",.4),"ink":mat("ink","#101115",.5)}
    bump(M["glove"],95,.55,5,.0016,(1,1,.45));bump(M["sleeve"],14,.6,6,.05);return M
def world(M):
    sc=bpy.context.scene;w=bpy.data.worlds.new("w");sc.world=w;w.use_nodes=True;w.node_tree.nodes["Background"].inputs[0].default_value=(.75,.82,1,1);w.node_tree.nodes["Background"].inputs[1].default_value=.22
    def area(n,loc,at,size,e,c):
        l=bpy.data.lights.new(n,"AREA");l.size=size;l.energy=e;l.color=c;o=link(bpy.data.objects.new(n,l));o.location=loc;o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat("-Z","Y").to_euler();return o
    area("key",(-45,-10,75),(0,30,10),24,78000,(1,.93,.84));area("fill",(60,-20,40),(0,30,10),40,15000,(.82,.9,1));area("rim",(20,90,60),(0,30,15),20,40000,(1,.95,.9))
    box("bench",(260,120,4),(0,50,-2),M["bench"]);box("back",(400,2,200),(0,112,60),M["wallp"])
    # printer: enclosed box, open door, lit inside
    p=empty("printer");p.location=(2,78,0);H=62;L=52
    for n,s,l in(("base",(L,44,9),(0,0,4.5)),("roof",(L,44,5),(0,0,H-2.5)),("pl",(4.5,44,H),(-L/2+2.2,0,H/2)),("pr",(4.5,44,H),(L/2-2.2,0,H/2)),("pb",(L,2,H),(0,20,H/2))):box(n,s,l,M["dark"],p,.8)
    box("inner",(L-9,.4,H-14),(0,18.6,H/2+2),M["grey"],p,0);box("bed",(33,30,1.2),(0,-2,17),M["plate"],p,.2);box("rail",(L-9,2,2),(0,2,44),M["grey"],p,.3);box("head",(8,7,10),(6,0,41),M["ink"],p,.8);cyl("noz",.5,1.6,(6,0,35.4),M["brass"],p)
    l=bpy.data.lights.new("in","AREA");l.size=26;l.energy=52000;l.specular_factor=0;o=link(bpy.data.objects.new("in",l),p);o.location=(0,-6,56)
    box("screen",(12,.6,7),(15,-22.4,H-1),M["ink"],p,.3);box("scr",(10.6,.1,5.6),(15,-22.8,H-1),M["lime"],p,0)
    for x,y,c in((-44,74,"spool"),(-44,74,"lime"),(44,80,"card")):
        z=3.5 if c!="lime" else 10.8;cyl("s"+c,9.6,5.4,(x,y,z),M[c]);cyl("sa"+c,10.2,.5,(x,y,z-3.1),M["dark"]);cyl("sb"+c,10.2,.5,(x,y,z+3.1),M["dark"]);cyl("sc"+c,2.8,7,(x,y,z),M["ink"])
    return p
CAM=Vector((0,-6,46));PITCH=math.radians(-24)
def camera(lens=30,fstop=.022):
    sc=bpy.context.scene;c=bpy.data.cameras.new("cam");o=link(bpy.data.objects.new("cam",c));o.location=CAM;o.rotation_euler=(math.pi/2+PITCH,0,0);c.sensor_fit="VERTICAL";c.sensor_height=36;c.lens=lens;c.dof.use_dof=True;c.dof.aperture_fstop=fstop;c.clip_end=2000;sc.camera=o;return o
def setup(samples=32):
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
    sc.render.engine="BLENDER_EEVEE" if "BLENDER_EEVEE" in [e.identifier for e in type(sc.render).bl_rna.properties["engine"].enum_items] or True else "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x,sc.render.resolution_y,sc.render.fps=1080,1920,30;sc.eevee.taa_render_samples=samples
    for k,v in(("use_raytracing",True),("use_shadows",True),("use_fast_gi",True)):
        if hasattr(sc.eevee,k):setattr(sc.eevee,k,v)
    sc.view_settings.view_transform="Khronos PBR Neutral";return sc

def _fk(P,curl,spread,thumb):
    r=lambda a,ax:Matrix.Rotation(math.radians(a),4,ax);ab=lambda M,p,R:M@Matrix.Translation(p)@R@Matrix.Translation(-p);O={}
    for i,f in enumerate(FINGERS):
        M=Matrix();O[f]=[P[f+"-phalanx-proximal"]]
        for j,b in enumerate(("phalanx-proximal","phalanx-intermediate","phalanx-distal")):
            R=r(curl[i][j],"Y")
            if j==0:R=r(spread[i],"X")@R
            M=ab(M,P[f"{f}-{b}"],R);O[f].append(M@P[f+"-"+("phalanx-intermediate","phalanx-distal","tip")[j]])
    M=ab(Matrix(),P["thumb-metacarpal"],r(thumb[0],"X")@r(thumb[1],"Y")@r(thumb[2],"Z"));O["thumb"]=[P["thumb-metacarpal"],M@P["thumb-phalanx-proximal"]]
    ax=(P["thumb-tip"]-P["thumb-phalanx-proximal"]).cross(Vector((-1,0,0))).normalized()
    for n,a,q in(("thumb-phalanx-proximal",thumb[3],"thumb-phalanx-distal"),("thumb-phalanx-distal",thumb[4],"thumb-tip")):
        M=ab(M,P[n],Matrix.Rotation(math.radians(a),4,ax));O["thumb"].append(M@P[q])
    return O
ARMW=90
BASE=Matrix(((0,0,1),(0,1,0),(-1,0,0)))
def grip(P,goal,arm,half,root0,rot0=(0,0,-50),free=(),iters=9000,seed=3):
    """search a natural right-hand pose: goal {finger: view point of the tip centre}, arm = view direction of the forearm, half = box to stay out of (hx,hy,hz) or None"""
    rng=np.random.default_rng(seed)
    x0=np.array([*root0,*rot0]+[25,30,18]*4+[4,0,-4,-8]+[-8,12,0,12,15],float);sg=np.array([.8]*3+[9]*3+[9]*12+[3]*4+[7]*5)
    lo=np.array([-30]*3+[-180]*3+[-12,2,0]*4+[-8,-8,-12,-16]+[-45,-35,-35,-15,-10],float);hi=np.array([30]*3+[180]*3+[80,95,60]*4+[14,8,6,4]+[35,50,35,50,65],float)
    arm=Vector(arm).normalized()
    def dec(x):return Matrix.Translation(x[:3])@Euler([math.radians(a) for a in x[3:6]]).to_matrix().to_4x4()@BASE.to_4x4(),[tuple(x[6+3*i:9+3*i]) for i in range(4)],tuple(x[18:22]),tuple(x[22:27])
    def cost(x):
        R,c,s,t=dec(x);O=_fk(P,c,s,t);e=0;T=lambda p:R@(p*100)
        for f,g in goal.items(): e+=30*(T(O[f][-1])-Vector(g)).length_squared
        e+=ARMW*(1-(R.to_3x3()@Vector((0,0,1))).dot(arm))
        if half:
            for f,ps in O.items():
                q=[T(p) for p in ps];pts=[(q[i].lerp(q[i+1],k),i) for i in range(len(q)-1) for k in(0,.33,.66)]+[(q[-1],9)]
                for p,i in pts:
                    d=max(abs(p.x)-half[0],abs(p.y)-half[1],abs(p.z)-half[2]);
                    if d<.8:e+=12*(.8-d)**2
        for i in range(4):
            a,b,d=c[i];e+=.004*((d-.6*b)**2)/10+.0006*(a-25)**2+.0006*(b-32)**2
            if i:e+=.0025*((c[i][0]-c[i-1][0]-3)**2+(c[i][1]-c[i-1][1]-3)**2)
        e+=.0012*sum(v*v for v in t[:3])+.0006*((t[3]-12)**2+(t[4]-15)**2);return e
    best=None
    for rs in range(3):
        x=x0.copy();x[3:6]+=rng.normal(0,14,3)*(rs>0);c=cost(x);st=1.
        for k in range(iters):
            y=np.clip(x+rng.normal(0,1,27)*sg*st*(rng.random(27)<.22),lo,hi);d=cost(y)
            if d<c:x,c=y,d;st=min(1.5,st*1.12)
            else:st=max(.01,st*.988)
        if best is None or c<best[0]:best=(c,x)
    R,c,s,t=dec(best[1]);O=_fk(P,c,s,t);print("GRIP",round(best[0],2),{f:[round(v,1) for v in R@(O[f][-1]*100)] for f in O},"root",[round(v,1) for v in best[1][:6]],"thumb",[round(v) for v in t],flush=True);return best[1].tolist()
def unpack(x,mir=False):
    m=Euler([math.radians(a) for a in x[3:6]]).to_matrix()
    M=Matrix.Translation(x[:3])@(m@BASE).to_4x4()
    if mir:F=Matrix.Scale(-1,4,(1,0,0));M=F@M@F
    return M,dict(curl=[tuple(x[6+3*i:9+3*i]) for i in range(4)],spread=tuple(x[18:22]),thumb=tuple(x[22:27]))

def clipmat(src,name):
    """copy of a material cut away where dot(n,object position)>c; returns (material, value node c, normal node)"""
    m=src.copy();m.name=name;t=m.node_tree;b=t.nodes["Principled BSDF"];out=next(n for n in t.nodes if n.type=="OUTPUT_MATERIAL")
    co=t.nodes.new("ShaderNodeTexCoord");d=t.nodes.new("ShaderNodeVectorMath");d.operation="DOT_PRODUCT";t.links.new(co.outputs["Object"],d.inputs[0])
    v=t.nodes.new("ShaderNodeValue");v.name="CUT";s=t.nodes.new("ShaderNodeMath");s.operation="SUBTRACT";t.links.new(d.outputs["Value"],s.inputs[0]);t.links.new(v.outputs[0],s.inputs[1])
    g=t.nodes.new("ShaderNodeMath");g.operation="GREATER_THAN";g.inputs[1].default_value=0;t.links.new(s.outputs[0],g.inputs[0])
    e=t.nodes.new("ShaderNodeMath");e.operation="GREATER_THAN";e.inputs[1].default_value=-.09;t.links.new(s.outputs[0],e.inputs[0])
    gl=t.nodes.new("ShaderNodeValue");gl.name="GLOW";gl.outputs[0].default_value=0;q=t.nodes.new("ShaderNodeMath");q.operation="MULTIPLY";t.links.new(e.outputs[0],q.inputs[0]);t.links.new(gl.outputs[0],q.inputs[1])
    b.inputs["Emission Color"].default_value=hexc("#c7f36b");t.links.new(q.outputs[0],b.inputs["Emission Strength"])
    tr=t.nodes.new("ShaderNodeBsdfTransparent");mx=t.nodes.new("ShaderNodeMixShader");t.links.new(g.outputs[0],mx.inputs[0]);t.links.new(b.outputs[0],mx.inputs[1]);t.links.new(tr.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],out.inputs["Surface"])
    return m,v,d,gl
