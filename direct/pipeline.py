import json
from pathlib import Path
from .tracker import extract, latest_state
from .verifier import rank, red_flags
from .questions import suggest
ROOT=Path(__file__).resolve().parent.parent
KB=json.loads((ROOT/'data/criteria.json').read_text())

def analyse(turns):
    evidence=[]
    for i,turn in enumerate(turns,1):
        evidence.extend(extract(turn['text'],KB['features'],i,turn.get('role','Patient')))
    state=latest_state(evidence)
    differential=rank(KB['conditions'],state)
    return {'version':'1.0','turns':turns,'evidence':evidence,'state':state,
            'differential':differential,'flags':red_flags(state),
            'questions':suggest(differential,KB['conditions'],state,KB['questions']),
            'limitations':'Preliminary pattern analysis. Heuristic scores are not probabilities. Six patterns only; not clinically validated. No diagnosis or treatment.'}
