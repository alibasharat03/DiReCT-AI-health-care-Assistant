"""Synthetic smoke benchmark, not clinical performance validation."""
import json
import time
from direct.pipeline import ROOT, analyse

def main():
    cases=json.loads((ROOT/'data/cases.json').read_text());rows=[]
    for c in cases:
        start=time.perf_counter()
        r=analyse([{'role':'Patient','text':t} for t in c['turns']])
        ids=[d['id'] for d in r['differential']]
        traceable=all(r['turns'][e['turn_id']-1]['text'][e['start']:e['end']]==e['quote'] for e in r['evidence'])
        rows.append({'id':c['id'],'expected':c['expected'],'predicted':ids[0] if ids else None,'top1':bool(ids and ids[0]==c['expected']),'top3':c['expected'] in ids[:3],'traceable':traceable,'latency_ms':round((time.perf_counter()-start)*1000,3)})
    out={'dataset':'10 hand-authored synthetic examples; designed with the lexicon; NOT held-out or clinical validation.','n':len(rows),'top1':sum(r['top1'] for r in rows)/len(rows),'top3':sum(r['top3'] for r in rows)/len(rows),'all_spans_traceable':all(r['traceable'] for r in rows),'cases':rows}
    (ROOT/'reports/evaluation.json').write_text(json.dumps(out,indent=2))
    print(json.dumps(out,indent=2))
if __name__=='__main__': main()
