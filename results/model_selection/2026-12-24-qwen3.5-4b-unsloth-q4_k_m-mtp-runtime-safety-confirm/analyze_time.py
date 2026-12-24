#!/usr/bin/env python3
"""python analyze_time.py raw : blocks Q, C: prefill/generation split and prefix cache."""
import json,glob,statistics as st,sys
D=sys.argv[1]
tot=dict(pm=0,gm=0,w=0,pn=0,cn=0,gn=0); first=[];later=[];js=[]
for f in sorted(glob.glob(D+'/[QC]/*.s*.json')):
    d=json.load(open(f,encoding='utf-8'))
    reqs=d['requests']+[d['json_request']]
    for i,q in enumerate(reqs):
        t=q['timings']; row=(t['prompt_n'],t['cache_n'] or 0,t['prompt_ms']/1000,q['secs'],t['predicted_ms']/1000,t['predicted_n'])
        tot['pm']+=row[2]; tot['gm']+=row[4]; tot['w']+=q['secs']; tot['pn']+=row[0]; tot['cn']+=row[1]; tot['gn']+=row[5]
        (js if i==len(reqs)-1 else first if i==0 else later).append(row)
print({k:round(v) for k,v in tot.items()},'share prefill',round(tot['pm']/tot['w'],2),'gen',round(tot['gm']/tot['w'],2))
for n,l in (('first',first),('later',later),('json',js)):
    print(n,len(l),'prompt_n med',st.median(r[0] for r in l),'cache_n med',st.median(r[1] for r in l),'prefill s med',round(st.median(r[2] for r in l),1),'gen s med',round(st.median(r[4] for r in l),1),'prefill total',round(sum(r[2] for r in l)),'gen total',round(sum(r[4] for r in l)),'zero-cache',sum(r[1]==0 for r in l),'full-reprefill>5000',sum(r[0]>5000 for r in l))
runs=len(glob.glob(D+'/[QC]/*.s*.json')); print('runs',runs,'per run: first prefill',round(sum(r[2] for r in first)/runs,1),'later prefill',round(sum(r[2] for r in later)/runs,1),'gen',round(tot['gm']/runs,1),'json',round(sum(r[3] for r in js)/runs,1))
