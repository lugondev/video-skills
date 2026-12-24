"""block.gcode -> build/mesh/*.npz. Slabs of the 100x50x40 ABS block, hole walls apart; shape targets: foot (elephant foot), fat (over-extrusion), tight (small hole)."""
import sys,os,numpy as np,math
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
import toolpath as T
P=[p for p in T.parse(H+"/../slice/work/gyroid.gcode")]
print({k:sum(1 for p in P if p[0]==k) for k in {p[0] for p in P}})
w=np.array([q for p in P if p[0]=="Outer wall" for q in p[2]]);c=(w.min(0)+w.max(0))/2;print("size",w.max(0)-w.min(0),c)
hc=c+np.array([24,0])
WALL=("Outer wall","Inner wall","Overhang wall");FILL=("Sparse infill",);TOP=("Internal solid infill","Top surface","Bridge","Bottom surface","Internal Bridge","Gap infill","Floating vertical shell")
ring=lambda p:p[0] in WALL and max(math.dist(q,hc) for q in p[2])<13
SEC=list(T.SEC)
def sw(S,f=1):
    T.SEC=[(u*f,w) for u,w in SEC];r=T.sweep(S,c,0);T.SEC=list(SEC);return r
def contour(v,keep):
    """outward unit direction and distance from the design outline 100x50"""
    dx,dy=50-np.abs(v[:,0]),25-np.abs(v[:,1]);n=np.zeros((len(v),2));g=2.2
    n[:,0]=np.sign(v[:,0])*np.clip(1-dx/g,0,1);n[:,1]=np.sign(v[:,1])*np.clip(1-dy/g,0,1);return n
out=H+"/../mesh";os.makedirs(out,exist_ok=True)
for name,a,b in(("base",0,3),("b1",3,12),("b2",12,21),("b3",21,30),("lid",30,40)):
    S=[p for p in P if a+1e-6<p[1]<=b+1e-6 and not ring(p)];r={}
    for k,fs in(("wall",WALL),("fill",FILL),("top",TOP)):
        s=[p for p in S if p[0] in fs];v,f=sw(s);r[k+"_v"],r[k+"_f"]=v,f
        if name=="base" and len(v):
            u=v.copy();k2=np.clip(1-v[:,2]/1.5,0,1)**1.6;u[:,:2]+=contour(v,0)*(k2*2.4)[:,None];r[k+"_foot"]=u
        if name in("b1","b2") and k=="wall":
            u,_=sw(s,1.75);u=u.copy();u[:,:2]+=contour(v,0)*.32;r["wall_fat"]=u.astype("f4")
    np.savez(f"{out}/{name}.npz",**r);print(name,{k:x.shape for k,x in r.items()})
S=[p for p in P if ring(p)];v,f=sw(S);u=v.copy();d=v[:,:2]-np.array([24,0]);r0=np.linalg.norm(d,axis=1)[:,None];u[:,:2]=np.array([24,0])+d*(1-2.0/r0*np.clip(1-(r0-10)/2.2,0,1))
np.savez(f"{out}/ring.npz",wall_v=v,wall_f=f,wall_tight=u.astype("f4"));print("ring",v.shape)
