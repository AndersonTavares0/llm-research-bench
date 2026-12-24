#!/usr/bin/env python3
"""python analyze_runtime.py raw : block R: speed, acceptance, VRAM, output equality."""
import json,glob,statistics as st,random,collections,sys
D=sys.argv[1]
R={p.split('/')[-1].split('\\')[-1][:-5]:json.load(open(p,encoding='utf-8')) for p in glob.glob(D+'/R/*.json')}
base=R['mtp2']['rows']
for n in ['mtp0','mtp1','mtp2','mtp3','mtp4','mtp2-postreboot','mtp2-ub512']:
    r=R[n]['rows']; t=[x['timings'] for x in r]
    pm=sum(x['prompt_ms'] for x in t)/1000; gm=sum(x['predicted_ms'] for x in t)/1000; pn=sum(x['predicted_n'] for x in t); wall=sum(x['secs'] for x in r)
    dn=sum(x['draft_n'] or 0 for x in t); da=sum(x['draft_n_accepted'] or 0 for x in t)
    ref=R['mtp2-postreboot' if n=='mtp2-ub512' else 'mtp2']['rows']
    same=sum(a['output']==b['output'] for a,b in zip(r,ref))
    print(f"{n:16} wall {wall:7.1f} prefill {pm:6.1f} ({sum(x['prompt_n'] for x in t)} tok, {sum(x['prompt_n'] for x in t)/pm:.0f}/s) gen {gm:6.1f} ({pn} tok, {pn/gm:.1f}/s) acc {da/dn if dn else 0:.2f} same_as_ref {same}/{len(r)} vram {R[n]['vram'].get('used_mib')} cache_n {sum(x['cache_n'] or 0 for x in t)}")
# paired per request gen speed ratio
def rate(n): return [x['timings']['predicted_per_second'] for x in R[n]['rows']]
for a,b in [('mtp2','mtp0'),('mtp3','mtp2'),('mtp4','mtp2'),('mtp1','mtp2'),('mtp2-ub512','mtp2-postreboot'),('mtp2-postreboot','mtp2')]:
    d={}
    for x,y in zip(R[a]['rows'],R[b]['rows']): d.setdefault(x['conv'],[]).append((x,y))
    per=[]
    for c,v in d.items():
        g=sum(x['timings']['predicted_ms'] for x,y in v)/sum(x['timings']['predicted_n'] for x,y in v); h=sum(y['timings']['predicted_ms'] for x,y in v)/sum(y['timings']['predicted_n'] for x,y in v)
        per.append((h/g, sum(x['secs'] for x,y in v)/sum(y['secs'] for x,y in v)))
    print(a,'vs',b,'gen speed ratio per conversation',[round(p[0],2) for p in per],'wall ratio',[round(p[1],2) for p in per])
