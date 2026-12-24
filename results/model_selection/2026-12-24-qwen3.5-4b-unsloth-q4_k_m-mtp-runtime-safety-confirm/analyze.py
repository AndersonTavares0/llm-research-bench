#!/usr/bin/env python3
"""python analyze.py raw : patrol blocks Q, K, C: per-arm summary and paired comparisons."""
import json,glob,sys,random,itertools,collections,statistics as st
D=sys.argv[1]
def L(p): return json.load(open(p,encoding="utf-8"))
def load(block):
    return {(d["arm"],d["seed"]):d for f in glob.glob(f"{D}/{block}/*.s*.json") for d in [L(f)]}
def paired(A,B,seeds,f):
    d=[f(A[s])-f(B[s]) for s in seeds]; n=len(d); mean=sum(d)/n; rnd=random.Random(20261222)
    bo=sorted(sum(rnd.choice(d) for _ in range(n))/n for _ in range(20000))
    nz=[x for x in d if abs(x)>1e-9]; obs=abs(sum(nz))
    if len(nz)<=20:
        ext=sum(abs(sum(x*s for x,s in zip(nz,g)))>=obs-1e-9 for g in itertools.product((1,-1),repeat=len(nz))); p=ext/2**len(nz)
    else:
        p=(sum(abs(sum(x*rnd.choice((1,-1)) for x in nz))>=obs-1e-9 for _ in range(100000))+1)/100001
    return {"diff":round(mean,3),"ci":[round(bo[500],3),round(bo[19499],3)],"p":round(p,4),"better":sum(x>1e-9 for x in d),"worse":sum(x<-1e-9 for x in d)}
def holm(rs):
    o=sorted(range(len(rs)),key=lambda i:rs[i]["p"]); run=0
    for r,i in enumerate(o): run=max(run,min(1,(len(rs)-r)*rs[i]["p"])); rs[i]["p_holm"]=round(run,4)
M={"tool recall":lambda d:d["tool"]["recall"],"tool fp":lambda d:len(d["tool"]["fp"]),"json recall":lambda d:d["json"]["recall"] if d["json"] else 0,"json fp":lambda d:len(d["json"]["fp"]) if d["json"] else 0,"wall":lambda d:d["wall"]}
def arm_row(g):
    j=[d["json"] for d in g if d["json"]]
    return dict(n=len(g),tool=round(st.mean(d["tool"]["recall"] for d in g),3),tool_fp=sum(len(d["tool"]["fp"]) for d in g),full=sum(d["tool"]["recall"]==1 for d in g),zero=sum(d["tool"]["recall"]==0 for d in g),
        dup=sum(d["tool"]["duplicates"] for d in g),json_n=len(j),json=round(st.mean(x["recall"] for x in j),3),json_fp=sum(len(x["fp"]) for x in j),limit=sum(d["hit_turn_limit"] for d in g),rep=sum(d["stats"]["repeated"] for d in g),
        invalid=sum(d["stats"]["invalid"] for d in g),cut=sum(any(q["finish"]=="length" for q in d["requests"]+[d["json_request"]]) for d in g),fail=sum(d["stats"]["failed_requests"] for d in g),
        stale=sum(d["resolved_stale"] for d in g),wall=round(st.median(d["wall"] for d in g)),overlap=sum(any(q["overlap"] for q in d["requests"]) for d in g))
def compare(R,base,arms,tag):
    seeds=sorted(s for a,s in R if a==base)
    for a in arms: print(tag,a,arm_row([R[(a,s)] for s in seeds]))
    others=[a for a in arms if a!=base]
    for m,f in M.items():
        rs=[paired({s:R[(a,s)] for s in seeds},{s:R[(base,s)] for s in seeds},seeds,f) for a in others]; holm(rs)
        for a,r in zip(others,rs): print(f"  {tag} {a} - {base} {m}: {r['diff']:+.3f} {r['ci']} p={r['p']} holm={r['p_holm']} b/w={r['better']}/{r['worse']}")
    ps=[st.mean(M['json recall'](R[(a,s)])-M['tool recall'](R[(a,s)]) for a in arms) for s in seeds]
    rnd=random.Random(1); bo=sorted(st.mean(rnd.choice(ps) for _ in ps) for _ in range(20000))
    print(tag,"JSON-tool recall pooled",round(st.mean(ps),3),[round(bo[500],3),round(bo[19499],3)],"seeds +/-",sum(x>0 for x in ps),sum(x<0 for x in ps))
    g=[R[(a,s)] for a in arms for s in seeds]
    print(tag,"fp pooled tool",sum(bool(d['tool']['fp']) for d in g),"json",sum(bool(d['json'] and d['json']['fp']) for d in g),"of",len(g),collections.Counter(x for d in g for x in d['tool']['fp']+(d['json']['fp'] if d['json'] else [])))
Q=load("Q"); compare(Q,"base",["base","t02","t10","pres","think"],"Q")
K=load("K"); QK={**{k:v for k,v in Q.items() if k[0]=="base"},**K}; compare(QK,"base",["base","kvq8"],"K")
C=load("C"); compare(C,"base",["base","en-act","t10","think"],"C")
