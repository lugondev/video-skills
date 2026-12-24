"""gcode of one sliced 60x60x30 box -> npz: swept beads (verts, quads) for walls and infill between two heights, in mm, centred."""
import sys,re,math,numpy as np
SEC=[(-.225,-.03),(-.17,-.095),(.17,-.095),(.225,-.03),(.225,.03),(.17,.095),(-.17,.095),(-.225,.03)]
def parse(p):
    feat=None;z=0;x=y=0;h=.2;paths=[];cur=None
    for ln in open(p):
        if ln.startswith("; FEATURE:"): feat=ln[11:].strip();cur=None;continue
        if ln.startswith("; Z_HEIGHT:"): z=float(ln[11:]);cur=None;continue
        m=re.match(r"G([0123]) ",ln)
        if not m: continue
        a={k:float(v) for k,v in re.findall(r"([XYZEIJ])(-?\d*\.?\d+)",ln.split(";")[0])}
        nx,ny=a.get("X",x),a.get("Y",y)
        if a.get("E",0)>0 and ("X" in a or "Y" in a) and z>0:
            if cur is None: cur=(feat,z,[(x,y)]);paths.append(cur)
            if m[1] in "23" and "I" in a or "J" in a:
                cx,cy=x+a.get("I",0),y+a.get("J",0);r=math.hypot(x-cx,y-cy);a0=math.atan2(y-cy,x-cx);a1=math.atan2(ny-cy,nx-cx);d=a1-a0
                if m[1]=="2" and d>=0: d-=2*math.pi
                if m[1]=="3" and d<=0: d+=2*math.pi
                n=max(1,int(abs(d)*r/.4))
                for i in range(1,n+1): cur[2].append((cx+r*math.cos(a0+d*i/n),cy+r*math.sin(a0+d*i/n)))
            else: cur[2].append((nx,ny))
        elif "X" in a or "Y" in a: cur=None
        x,y=nx,ny
    return paths
def thin(p,d=.22):
    o=[p[0]]
    for q in p[1:-1]:
        if math.dist(o[-1],q)>=d:o.append(q)
    if math.dist(o[-1],p[-1])>1e-3:o.append(p[-1])
    return o
MAXSEG=0
def split(p):
    if not MAXSEG:return p
    o=[p[0]]
    for a,b in zip(p,p[1:]):
        n=max(1,int(np.ceil(np.linalg.norm(b-a)/MAXSEG)))
        o+=[a+(b-a)*i/n for i in range(1,n+1)]
    return np.array(o)
def sweep(paths,c,z0):
    V=[];F=[];n0=0;Z=[]
    for _,z,p in paths:
        p=split(np.array(thin(p)))
        if len(p)<2: continue
        d=np.diff(p,axis=0);d/=np.linalg.norm(d,axis=1)[:,None]+1e-9
        closed=np.linalg.norm(p[0]-p[-1])<.02 and len(p)>3
        a=np.vstack([d[-1:] if closed else d[:1],d]);b=np.vstack([d,d[:1] if closed else d[-1:]])
        na=np.stack([-a[:,1],a[:,0]],1);nb=np.stack([-b[:,1],b[:,0]],1);m=na+nb;l=np.linalg.norm(m,axis=1)[:,None];m=np.where(l>.3,m/np.maximum(l,.3),na)
        s=1/np.clip((m*na).sum(1),.5,1);k=len(p)
        for (u,w) in SEC:
            V.append(np.column_stack([p-c+m*(u*s)[:,None],np.full(k,z-.1-z0+w)]))
        idx=n0+np.arange(8*k).reshape(8,k)
        for i in range(8):
            j=(i+1)%8;F.append(np.stack([idx[i,:-1],idx[i,1:],idx[j,1:],idx[j,:-1]],1))
        n0+=8*k
        for e,o in((0,((0,1,2,3),(0,3,4,7),(4,5,6,7))),(-1,((3,2,1,0),(7,4,3,0),(7,6,5,4)))):
            V.append(np.stack([v[e] for v in V[-8:]]) if e==0 else np.stack([v[-1] for v in V[-9:-1]]))
            F.append(np.array(o,dtype=idx.dtype)+n0);n0+=8
    return (np.vstack(V).astype("f4"),np.vstack(F).astype("i4")) if V else (np.zeros((0,3),"f4"),np.zeros((0,4),"i4"))
if __name__=="__main__":
    MAXSEG=float(sys.argv[5]) if len(sys.argv)>5 else 0
    src,out,z0,z1=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4])
    P=[p for p in parse(src) if p[0] in("Outer wall","Inner wall","Sparse infill","Internal solid infill","Top surface","Bridge","Bottom surface","Internal Bridge","Gap infill")]
    w=np.array([q for p in P if p[0]=="Outer wall" for q in p[2]]);c=(w.min(0)+w.max(0))/2
    S=[p for p in P if z0+1e-6<p[1]<=z1+1e-6]
    r={}
    for k,fs in(("wall",("Outer wall","Inner wall")),("fill",("Sparse infill",)),("top",("Internal solid infill","Top surface","Bridge","Bottom surface","Internal Bridge","Gap infill"))): r[k+"_v"],r[k+"_f"]=sweep([p for p in S if p[0] in fs],c,z0)
    np.savez(out,**r);print(out,c,{k:v.shape for k,v in r.items()},w.min(0)-c,w.max(0)-c)
