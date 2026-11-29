"""Only score traceable current positive/negative evidence; never infer absence."""
def rank(conditions, state):
    results=[]
    for c in conditions:
        support=[];against=[];missing=[];score=0
        for feature,weight in c['weights'].items():
            e=state.get(feature)
            if e and e['status']=='present':
                support.append({**e,'weight':weight});score+=weight
            elif e and e['status']=='absent':
                against.append({**e,'weight':weight});score-=weight
            else:
                missing.append(feature)
        if support:
            results.append({'id':c['id'],'name':c['name'],'score':score,'max_score':sum(c['weights'].values()),'support':support,'against':against,'missing':missing,'source':c['source']})
    return sorted(results,key=lambda x:(-x['score'],-len(x['support']),x['id']))

RED_FLAGS={
    'thunderclap':'Sudden or worst-ever headache', 'severe_dyspnea':'Severe breathing difficulty',
    'confusion':'New confusion', 'weakness':'Focal weakness or facial droop',
    'chest_pain':'Chest pain or pressure', 'hemoptysis':'Coughing blood', 'cyanosis':'Blue lips or skin'
}

def red_flags(state):
    return [{'feature':f,'label':label,'evidence':state[f]} for f,label in RED_FLAGS.items()
            if f in state and state[f]['status'] in ('present','uncertain')]
