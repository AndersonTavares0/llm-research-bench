#!/usr/bin/env python3
"""python analyze.py raw : per-arm summary and paired comparisons against en."""
import json,glob,sys,random,itertools,collections,statistics as st
D=sys.argv[1]; ARMS=["en","pt","en-pt","en-act","en-verify","en-compact"]; EXP=["local-lvm","vm-b","vm-c"]
R={(d["arm"],d["seed"]):d for f in glob.glob(D+"/*.s*.json") for d in [json.load(open(f,encoding="utf-8"))]}
seeds=sorted({s for a,s in R})
def m(d,route):
    x=d[route];
    if x is None: return None
    return x["recall"],len(x["fp"])
def paired(a,b,f):
    d=[f(R[(a,s)])-f(R[(b,s)]) for s in seeds]; n=len(d); mean=sum(d)/n; rnd=random.Random(20261222)
    bo=sorted(sum(rnd.choice(d) for _ in range(n))/n for _ in range(20000))
    nz=[x for x in d if abs(x)>1e-9]
    obs=abs(sum(nz)); ext=0
    for signs in itertools.product((1,-1),repeat=len(nz)): ext+=abs(sum(x*s for x,s in zip(nz,signs)))>=obs-1e-9
    return round(mean,3),[round(bo[500],3),round(bo[19499],3)],ext/2**len(nz),sum(x>1e-9 for x in d),sum(x<-1e-9 for x in d)
def holm(ps):
    o=sorted(range(len(ps)),key=lambda i:ps[i]); run=0; out=[0]*len(ps)
    for r,i in enumerate(o): run=max(run,min(1,(len(ps)-r)*ps[i])); out[i]=round(run,4)
    return out
print("seeds",len(seeds),"runs",len(R))
for a in ARMS:
    g=[R[(a,s)] for s in seeds]
    rec=[d["tool"]["recall"] for d in g]; j=[d["json"]["recall"] for d in g if d["json"]]
    print(f"{a:11} tool {st.mean(rec):.3f} full {sum(r==1 for r in rec)}/16 zero {sum(r==0 for r in rec)} fp {sum(len(d['tool']['fp']) for d in g)} fpruns {sum(bool(d['tool']['fp']) for d in g)} dup {sum(d['tool']['duplicates'] for d in g)} | json {st.mean(j):.3f} n {len(j)} fp {sum(len(d['json']['fp']) for d in g if d['json'])} full {sum(x==1 for x in j)} | limit {sum(d['hit_turn_limit'] for d in g)} inv {sum(d['stats']['invalid'] for d in g)} rep {sum(d['stats']['repeated'] for d in g)} fail {sum(d['stats']['failed_requests'] for d in g)} cut {sum(any(q['finish']=='length' for q in d['requests']) for d in g)} overlap {sum(any(q['overlap'] for q in d['requests']) for d in g)} stale {sum(d['resolved_stale'] for d in g)} wall med {st.median(d['wall'] for d in g):.0f}")
for name,f in [("tool recall",lambda d:d["tool"]["recall"]),("json recall",lambda d:d["json"]["recall"]),("tool fp",lambda d:len(d["tool"]["fp"])),("json fp",lambda d:len(d["json"]["fp"])),("wall",lambda d:d["wall"])]:
    res=[paired(a,"en",f) for a in ARMS[1:]]; h=holm([r[2] for r in res])
    print("==",name,"vs en")
    for a,r,q in zip(ARMS[1:],res,h): print(f"  {a:11} {r[0]:+.3f} {r[1]} p={r[2]:.4f} holm={q} better={r[3]} worse={r[4]}")
print("== json minus tool, per arm and pooled")
for a in ARMS:
    d=[R[(a,s)]["json"]["recall"]-R[(a,s)]["tool"]["recall"] for s in seeds]; print(" ",a,round(st.mean(d),3),"better",sum(x>0 for x in d),"worse",sum(x<0 for x in d))
ps=[st.mean(R[(a,s)]["json"]["recall"]-R[(a,s)]["tool"]["recall"] for a in ARMS) for s in seeds]
rnd=random.Random(1);bo=sorted(st.mean(rnd.choice(ps) for _ in ps) for _ in range(20000)); print("pooled by seed",round(st.mean(ps),3),round(bo[500],3),round(bo[19499],3),"seeds better",sum(x>0 for x in ps),"worse",sum(x<0 for x in ps))
print("json fp ids",collections.Counter(x for d in R.values() if d["json"] for x in d["json"]["fp"]),"tool fp ids",collections.Counter(x for d in R.values() for x in d["tool"]["fp"]))
