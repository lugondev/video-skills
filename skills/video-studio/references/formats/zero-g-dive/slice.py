import json,os,sys,subprocess,zipfile,re,struct
W=sys.argv[1]; os.makedirs(W,exist_ok=True)
P="/Applications/BambuStudio.app/Contents/Resources/profiles/BBL"; B="/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
idx={}
for k in ("machine","process","filament"):
    for r,_,fs in os.walk(f"{P}/{k}"):
        for f in fs:
            if f.endswith(".json"):
                try: d=json.load(open(os.path.join(r,f)))
                except Exception: continue
                idx[(k,d.get("name"))]=d
def flat(k,n):
    d=idx[(k,n)]; b=flat(k,d["inherits"]) if d.get("inherits") else {}
    for i in d.get("include",[]) or []:
        if (k,i) in idx: b={**b,**flat(k,i)}
    return {**b,**d}
m=flat("machine","Bambu Lab H3C 0.4 nozzle"); m["from"]="system"; m.pop("inherits",None); json.dump(m,open(W+"/machine.json","w"))
fil=sorted([n for (k,n) in idx if n and k=="filament" and "H3C" in n and n.startswith("Bambu ABS @")],key=len)[0]
f=flat("filament",fil); f["from"]="system"; f.pop("inherits",None); json.dump(f,open(W+"/fil.json","w"))
base=flat("process","0.20mm Standard @BBL H3C"); base["from"]="system"; base.pop("inherits",None); base["curr_bed_type"]="Textured PEI Plate"
print({k:base.get(k) for k in("sparse_infill_pattern","sparse_infill_density","wall_loops","top_shell_layers","sparse_infill_line_width","sparse_infill_speed","sparse_infill_acceleration")},fil)
R={}
for pat in ("gyroid",):
    d=dict(base); d["sparse_infill_pattern"]=pat; d["sparse_infill_density"]="15%"; json.dump(d,open(f"{W}/p-{pat}.json","w"))
    out=f"{W}/{pat}.gcode.3mf"
    if os.path.exists(out): os.remove(out)
    r=subprocess.run([B,"--debug","1","--load-settings",f"{W}/machine.json;{W}/p-{pat}.json","--load-filaments",W+"/fil.json","--arrange","1","--slice","0","--export-3mf",out,W+"/block.stl"],capture_output=True,text=True,cwd=W)
    if not os.path.exists(out): print(pat,"FAIL",(r.stdout+r.stderr)[-400:]); continue
    z=zipfile.ZipFile(out); g=z.read("Metadata/plate_1.gcode").decode(); open(f"{W}/{pat}.gcode","w").write(g)
    c=z.read("Metadata/slice_info.config").decode()
    R[pat]={"time":re.search(r"total estimated time: ([^\n]+)",g)[1],"model":re.search(r"model printing time: ([^;\n]+)",g)[1],"g":re.search(r'used_g="([\d.]+)"',c)[1],"pat":re.search(r"; sparse_infill_pattern = (.*)",g)[1],"dens":re.search(r"; sparse_infill_density = (.*)",g)[1]}
    print(pat,R[pat],flush=True)
json.dump(R,open(W+"/result.json","w"),indent=1)
