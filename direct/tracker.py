"""Bounded lexical extraction with assertion, speaker and evidence offsets."""
import re

def extract(text, features, turn_id, role='Patient'):
    if role != 'Patient' and role != 'Observation':
        return []
    out = []
    for clause in re.finditer(r"[^.!?;\n]+[.!?;]?", text):
        sentence = clause.group()
        if sentence.rstrip().endswith('?'):
            continue
        # Conjunctions that commonly end negation scope.
        for part in re.finditer(r"(?:^|\bbut\b|\bhowever\b)(.*?)(?=\bbut\b|\bhowever\b|$)", sentence, re.I):
            content = part.group(1)
            start = clause.start() + part.start(1)
            for feature, aliases in features.items():
                for alias in sorted(aliases, key=len, reverse=True):
                    for hit in re.finditer(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', content, re.I):
                        before = content[max(0,hit.start()-90):hit.start()].lower()
                        # Use a bounded scope; this is intentionally not a full dependency parser.
                        before = re.split(r'\b(?:with|although|yet)\b', before)[-1]
                        after = content[hit.end():hit.end()+35].lower()
                        state = 'present'
                        if re.search(r'\b(?:maybe|possibly|possible|might|unsure|not sure)\b(?:\W+\w+){0,6}\W*$', before):
                            state = 'uncertain'
                        elif re.search(r"\b(?:no|not|without|denies|deny|never|don't have|do not have)\b(?:\W+\w+){0,6}\W*$", before) or re.match(r'\s+(?:is |has )?(?:absent|resolved|gone)\b', after):
                            state = 'absent'
                        elif re.search(r'\b(?:used to|previously|history of|last year)\b',before):
                            state = 'historical'
                        # Other people's symptoms must not become patient evidence.
                        if re.search(r'\b(?:mother|father|sister|brother|friend|wife|husband)\b', before):
                            state = 'other_person'
                        a,b=start+hit.start(),start+hit.end()
                        out.append({'feature':feature,'status':state,'turn_id':turn_id,'start':a,'end':b,'quote':text[a:b],'context':content.strip(),'role':role})
                    if any(x['feature']==feature and x['turn_id']==turn_id and start <= x['start'] < start+len(content) for x in out):
                        break
    return sorted(out,key=lambda e:(e['start'],e['feature']))

def latest_state(evidence):
    state = {}
    for e in evidence:
        if e['status'] != 'other_person':
            state[e['feature']] = e
    return state
