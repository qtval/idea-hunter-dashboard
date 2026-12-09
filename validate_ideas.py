#!/usr/bin/env python3
"""Validate ideas.json before publishing. Usage: python3 validate_ideas.py [ideas.json]"""
import json,sys
f=sys.argv[1] if len(sys.argv)>1 else 'ideas.json'
d=json.load(open(f)); errs=[]
if not isinstance(d.get('ideas'),list): errs.append('top-level "ideas" array missing')
ids=set()
for n,i in enumerate(d.get('ideas',[])):
    for k in ('id','title','one_line_pitch','category','status','rank'):
        if i.get(k) in (None,''): errs.append(f'idea[{n}] missing {k}')
    if i.get('id') in ids: errs.append(f'duplicate id {i.get("id")}')
    ids.add(i.get('id'))
    if i.get('category') not in ('AI','physical product','digital','service','local','content'): errs.append(f'idea[{n}] bad category {i.get("category")!r}')
    if i.get('status') not in ('new','rising','stable','fading'): errs.append(f'idea[{n}] bad status {i.get("status")!r}')
    for k in ('score','est_margin_pct'):
        v=i.get(k)
        if v is not None and not (isinstance(v,(int,float)) and 0<=v<=100): errs.append(f'idea[{n}] {k} must be 0-100 or null')
    for k in ('difficulty','launch_from_israel_fit'):
        v=i.get(k)
        if v is not None and not (isinstance(v,int) and 1<=v<=5): errs.append(f'idea[{n}] {k} must be 1-5 or null')
    c=i.get('startup_cost_usd')
    if c is not None and not (isinstance(c,dict) and isinstance(c.get('min'),(int,float)) and isinstance(c.get('max'),(int,float))): errs.append(f'idea[{n}] startup_cost_usd must be null or {{min,max}} numbers')
    for k in ('extra_images','source_links','demand_evidence','trend_data','countries_seen','risks','how_to_launch'):
        if not isinstance(i.get(k,[]),list): errs.append(f'idea[{n}] {k} must be an array')
print('OK' if not errs else '\n'.join(errs)); sys.exit(1 if errs else 0)
