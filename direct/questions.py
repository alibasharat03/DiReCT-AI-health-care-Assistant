"""Choose unknown features which discriminate between leading candidate patterns."""
def suggest(ranked, conditions, state, questions, limit=3):
    if not ranked:
        return [{'feature':'opening','question':'What is the main symptom, when did it start, and how has it changed?','utility':0,'reason':'Establish the presenting complaint.'}]
    ids={r['id'] for r in ranked[:3]}
    candidates=[c for c in conditions if c['id'] in ids]
    utilities=[]
    for f,q in questions.items():
        if f in state and state[f]['status'] in ('present','absent'):
            continue
        weights=[c['weights'].get(f,0) for c in candidates]
        utility=max(weights)+(max(weights)-min(weights))
        if utility:
            utilities.append({'feature':f,'question':q,'utility':utility,'reason':'Unresolved feature that may distinguish the leading patterns.'})
    return sorted(utilities,key=lambda x:(-x['utility'],x['feature']))[:limit]
