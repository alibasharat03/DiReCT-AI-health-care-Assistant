"""Deterministic, inspectable patient intake. Not a diagnostic or validated triage model."""
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import re
import uuid
from .pipeline import analyse
from .wording import polish

@dataclass(frozen=True)
class Question:
    id: str
    text: str
    options: tuple = ()
    help: str = ''
    kind: str = 'choice'

HEIGHTS=("Below 4 ft 5 in", "4 ft 5 in - 4 ft 11 in", "5 ft - 5 ft 5 in", "5 ft 6 in - 5 ft 11 in", "6 ft - 6 ft 5 in", "6 ft 6 in or taller", "Not sure")
WEIGHTS=("Below 40 kg", "40-44 kg", "45-50 kg")+tuple(f'{n}-{n+4} kg' for n in range(51,151,5))+("151 kg or more", "Not sure")
YES=("Yes", "No", "Not sure")
QUESTIONS={
 'height':Question('height','How tall are you?',HEIGHTS,'Choose the closest height range.'),
 'age':Question('age','How old are you?',(), 'Enter your age in years, or say it aloud.','age'),
 'weight':Question('weight','What is your weight?',WEIGHTS,'Choose the closest weight range.','select'),
 'gender':Question('gender','What is your gender?',('Male','Female','Another identity','Prefer not to say'),'This is recorded for your doctor. It does not decide your symptoms.'),
 'issue':Question('issue','What is bothering you most?',('Chest pain','Headache','Cough or fever','Breathing trouble','Pain when peeing','Stomach pain','Something else'),'Choose one, or describe it in your own words.','issue'),
 'severity':Question('severity','How bad does it feel?',('Mild - I can do my usual tasks','Moderate - it gets in the way','Severe - it is hard to manage','Not sure'),'If you feel very unwell, call a staff member now.'),
 'onset':Question('onset','When did this problem start?',('Today','1-3 days ago','4-7 days ago','More than a week ago','Not sure')),
 'chest_now':Question('chest_now','Do you have chest pain right now?',YES,'Chest pain needs a clinician. Do not wait here if you feel unwell.'),
 'chest_last':Question('chest_last','When did you last have chest pain?',('Less than 12 hours ago','12-72 hours ago','More than 3 days ago','Not sure')),
 'chest_exertion':Question('chest_exertion','Does it happen when you climb stairs or walk?',('Climbing stairs','Walking','Both stairs and walking','Even when resting','No clear link','Not sure'),'Do not exercise to test this.'),
 'chest_spread':Question('chest_spread','Does the pain move to a shoulder, arm, jaw or back?',('Left shoulder or arm','Right shoulder or arm','Both shoulders or arms','Jaw or back','It does not spread','Not sure')),
 'chest_other':Question('chest_other','With the chest pain, have you felt sweaty, sick, faint or short of breath?',YES),
 'chest_rest':Question('chest_rest','Does the chest pain get better when you rest?',YES),
 'head_sudden':Question('head_sudden','Did a very bad headache start suddenly, or is it your worst-ever headache?',YES),
 'head_weakness':Question('head_weakness','Do you have new weakness, trouble speaking, confusion or loss of vision?',YES),
 'head_side':Question('head_side','Where is the head pain?',('One side','Both sides','Not sure')),
 'head_kind':Question('head_kind','What does the head pain feel like?',('Throbbing or pulsing','A tight band or pressure','Something else','Not sure')),
 'head_light':Question('head_light','Does bright light bother you more than usual?',YES),
 'nausea':Question('nausea','Do you feel sick or nauseous?',YES),
 'breath_severe':Question('breath_severe','Are you struggling to breathe, unable to speak normally, or noticing blue lips?',YES),
 'cough_have':Question('cough_have','Have you been coughing?',YES),
 'cough_fever':Question('cough_fever','Have you had a fever or high temperature?',YES),
 'cough_phlegm':Question('cough_phlegm','Are you coughing up phlegm or mucus?',YES),
 'cough_aches':Question('cough_aches','Do you have body aches and feel very tired?',YES),
 'cough_pain':Question('cough_pain','Do you get pain when breathing in?',YES),
 'wheeze':Question('wheeze','Do you hear a whistling sound when you breathe?',YES),
 'tight':Question('tight','Does your chest feel tight?',YES),
 'trigger':Question('trigger','Is breathing worse with exercise, dust or cold air?',YES),
 'urine_burning':Question('urine_burning','Does it burn or hurt when you pee?',YES),
 'urine_often':Question('urine_often','Are you peeing more often than usual?',YES),
 'urine_fever':Question('urine_fever','Do you have fever, pain in your side or back, or feel very unwell?',YES),
 'stomach_urgent':Question('stomach_urgent','Is the stomach pain sudden or severe, or are you vomiting blood or passing black or bloody stools?',YES),
 'stomach_place':Question('stomach_place','Where does your stomach hurt?',('Upper part','Lower part','Right side','Left side','All over','Not sure')),
 'details':Question('details','Is there anything else the doctor should know?',(), 'Tell us about symptoms, medicines, allergies or health conditions. Or say "nothing else".','text'),
 'review':Question('review','Please check your answers before we save your report.',(), 'You can go back and correct an answer.','review'),
}
ROUTES={
 'Chest pain':['chest_now','severity','chest_last','chest_exertion','chest_spread','chest_other','chest_rest','onset'],
 'Headache':['severity','head_sudden','head_weakness','onset','head_side','head_kind','head_light','nausea'],
 'Cough or fever':['breath_severe','severity','onset','cough_have','cough_fever','cough_phlegm','cough_aches','cough_pain'],
 'Breathing trouble':['breath_severe','severity','onset','wheeze','tight','trigger','cough_fever'],
 'Pain when peeing':['severity','onset','urine_burning','urine_often','urine_fever'],
 'Stomach pain':['stomach_urgent','severity','onset','stomach_place'],
 'Something else':['severity','onset'],
}

def new_visit():
    now=datetime.now(timezone.utc)
    return {'id':uuid.uuid4().hex,'token':'D-'+now.strftime('%m%d')+'-'+uuid.uuid4().hex[:5].upper(),'patient_id':'P-'+uuid.uuid4().hex[:10].upper(),'patient_name':'','created':now.isoformat(),'answers':{},'events':[],'ack':'','saved':False}

def route(visit):
    a=visit['answers']
    ids=['height','age','weight','gender','issue']
    issue=a.get('issue','')
    ids+=ROUTES.get(issue,[])
    if issue: ids+=['details','review']
    return ids

def urgency(visit):
    a=visit['answers'];reason=[e['urgent_reason'] for e in visit['events'] if e.get('urgent_reason')];level='Review required'
    def now(s):
        reason.append(s)
    if a.get('age') and int(a['age'])<18:
        return {'level':'Staff help now','reasons':['A staff member should help with assessments for anyone under 18.'],'stop':True}
    # Phrase alerts use assertion-aware extraction, not raw keyword matching.
    texts=[e['raw'] for e in visit['events'] if e.get('raw')]
    extracted=analyse([{'role':'Patient','text':t} for t in texts])
    for f in extracted['flags']:
        if f['feature'] in ('thunderclap','severe_dyspnea','confusion','weakness','hemoptysis','cyanosis'):
            now(f['label'])
    if a.get('chest_now') in ('Yes','Not sure'): now('Chest pain is present now, or current pain is uncertain.')
    if a.get('head_sudden') in ('Yes','Not sure'): now('Sudden, worst-ever or uncertain severe headache.')
    if a.get('head_weakness') in ('Yes','Not sure'): now('Possible new neurological symptoms.')
    if a.get('breath_severe') in ('Yes','Not sure'): now('Possible severe breathing difficulty.')
    if a.get('stomach_urgent') in ('Yes','Not sure'): now('Possible urgent abdominal symptoms.')
    if reason: return {'level':'Urgent help now','reasons':list(dict.fromkeys(reason)),'stop':True}
    if a.get('issue')=='Chest pain':
        level='Staff review now'
        reason.append('Chest pain requires a clinician; this app cannot rule out a heart problem.')
        if a.get('chest_spread') and a['chest_spread']!='It does not spread': reason.append('Reported or uncertain pain spreading beyond the chest.')
        if a.get('chest_other') in ('Yes','Not sure'): reason.append('Associated symptoms reported or uncertain.')
        if a.get('chest_last') in ('Less than 12 hours ago','12-72 hours ago','Not sure'): reason.append('Recent or uncertain timing of chest pain.')
    if a.get('urine_fever') in ('Yes','Not sure'):
        level='Staff review now';reason.append('Urinary symptoms with possible fever, side/back pain or feeling very unwell.')
    if a.get('severity','').startswith('Severe'):
        level='Staff review now';reason.append('Patient described severe symptoms.')
    return {'level':level,'reasons':reason or ['A clinician must review this preliminary information.'],'stop':False}

def current_question(visit):
    if urgency(visit)['stop']: return None
    for q in route(visit):
        if q not in visit['answers']: return QUESTIONS[q]
    return None

NUMBERS={'zero':0,'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,'eleven':11,'twelve':12,'thirteen':13,'fourteen':14,'fifteen':15,'sixteen':16,'seventeen':17,'eighteen':18,'nineteen':19,'twenty':20,'thirty':30,'forty':40,'fifty':50,'sixty':60,'seventy':70,'eighty':80,'ninety':90,'hundred':100}
def numbers(text):
    text=text.lower().replace('-',' ')
    def repl(m):
        tokens=m.group().split();total=0
        for token in tokens:
            n=NUMBERS[token]
            if n==100: total=max(1,total)*100
            else: total+=n
        return str(total)
    words='|'.join(NUMBERS)
    text=re.sub(r'\b(?:'+words+r')(?:\s+(?:'+words+r'))*\b',repl,text)
    return text

def parse_answer(q, raw):
    text=raw.strip();t=numbers(text.lower())
    if not text: return None
    for opt in q.options:
        if text.lower()==opt.lower(): return opt
    spoken_option=re.fullmatch(r'(?:option|number)\s+(\d{1,2})[.!]?',t)
    if spoken_option and q.options and 1<=int(spoken_option.group(1))<=len(q.options):return q.options[int(spoken_option.group(1))-1]
    if q.kind=='age':
        m=re.search(r'\b(\d{1,3})\b',t)
        return str(int(m.group(1))) if m and 0<=int(m.group(1))<=120 else None
    if q.id=='height':
        # Normalize common speech output: 5 foot 11, 5.11, five eleven, 180 cm.
        ht=t.replace(' and ',' ').replace('point','.')
        raw_height=text.lower().strip(' .')
        short=re.fullmatch(r'(four|five|six|seven) (zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven)',raw_height)
        if short:ht=f"{NUMBERS[short.group(1)]} feet {NUMBERS[short.group(2)]}"
        m=re.search(r"(\d)\s*(?:ft|feet|foot|'|′)\s*(\d{1,2})?",ht)
        decimal=re.search(r"(?<!\d)([2-8])\s*\.\s*(\d{1,2})(?:\s*(?:feet|foot|ft))?\b",ht.strip())
        if m or decimal:
            found=decimal or m;ft=int(found.group(1));inch=int(found.group(2) or 0)
            if not 2<=ft<=8 or inch>11:return None
            n=ft*12+inch
        else:
            m=re.search(r'(\d{2,3})\s*(?:cm|centim)',ht)
            if not m:return 'Not sure' if re.search(r'not sure|don.t know',ht) else None
            cm=int(m.group(1))
            if not 70<=cm<=250:return None
            n=round(cm/2.54)
        return HEIGHTS[0 if n<53 else 1 if n<60 else 2 if n<66 else 3 if n<72 else 4 if n<78 else 5]
    if q.id=='weight':
        # No spoken unit in the weight context means kilograms.
        hits=re.findall(r'(?<![\d.])(\d{1,3}(?:\.\d+)?)(?![\d.])',t)
        if hits:
            if len(set(hits))>1:
                vals=[float(x) for x in hits]
                for opt in WEIGHTS:
                    bounds=re.match(r'(\d+)-(\d+) kg',opt)
                    if bounds and min(vals)>=int(bounds.group(1)) and max(vals)<=int(bounds.group(2)):return opt
                return None
            n=float(hits[0])
            if re.search(r'\blb[s]?\b|\bpound',t):n*=0.45359237
            if not 10<=n<=450:return None
            n=__import__('math').ceil(n)
            if n<40:return WEIGHTS[0]
            if n<45:return WEIGHTS[1]
            if n<=50:return WEIGHTS[2]
            if n>=151:return '151 kg or more'
            start=51+int((n-51)//5)*5
            return f'{start}-{start+4} kg'
        return 'Not sure' if re.search(r'not sure|don.t know',t) else None
    if q.id=='gender':
        for pattern,answer in [(r'\bfemale|\bwoman','Female'),(r'\bmale|\bman','Male'),(r'prefer|rather not','Prefer not to say'),(r'non.?binary|another|other','Another identity')]:
            if re.search(pattern,t):return answer
        return None
    if q.id=='issue':
        t=re.split(r'\b(?:but|just|instead)\b',t)[-1]
        for pattern,answer in [(r'chest|heart pain','Chest pain'),(r'head|migraine','Headache'),(r'breath|wheez','Breathing trouble'),(r'cough|fever|flu','Cough or fever'),(r'pee|urin|dysuria','Pain when peeing'),(r'stomach|tummy|abdom','Stomach pain')]:
            if re.search(pattern,t):return answer
        return 'Something else'
    if q.kind=='text': return polish(text[:3000])
    if q.id=='severity':
        if re.search(r'severe|very bad|unbearable|\b(?:[7-9]|10)\b',t):return q.options[2]
        if re.search(r'moderate|medium|\b[4-6]\b',t):return q.options[1]
        if re.search(r'mild|little|\b[0-3]\b',t):return q.options[0]
    if q.options==YES:
        if re.search(r'not sure|don.t know|maybe|unsure',t):return 'Not sure'
        neg=bool(re.search(r'\bno\b|\bnot\b|\bdon.t\b|\bnever\b',t))
        pos=bool(re.search(r'\byes\b|\byeah\b|\byep\b|\bi do\b|\bi have\b',t))
        if neg and re.search(r'\byes\b|\byeah\b|\byep\b',t):return None
        if neg:return 'No'
        if pos:return 'Yes'
    # Spoken option numbers are accepted only when unambiguous.
    m=re.fullmatch(r'(?:option |number )?(\d{1,2})[.!]?',t)
    if m and 1<=int(m.group(1))<=len(q.options):return q.options[int(m.group(1))-1]
    # Match discriminating plain words to offered choices.
    aliases={
      'chest_exertion':[(r'\bboth\b','Both stairs and walking'),(r'stair','Climbing stairs'),(r'walk','Walking'),(r'rest','Even when resting'),(r'no|neither','No clear link')],
      'chest_spread':[(r'\bboth\b','Both shoulders or arms'),(r'left','Left shoulder or arm'),(r'right','Right shoulder or arm'),(r'jaw|back','Jaw or back'),(r'no|doesn.t|does not','It does not spread')],
      'head_side':[(r'both|two|2','Both sides'),(r'one|1','One side')],
      'head_kind':[(r'throb|puls','Throbbing or pulsing'),(r'band|pressure','A tight band or pressure')],
      'onset':[(r'today|this morning|hour','Today'),(r'yesterday|[1-3] days','1-3 days ago'),(r'[4-7] days|a week','4-7 days ago'),(r'more|weeks|months|years','More than a week ago')],
      'chest_last':[(r'[1-9] hours|today|this morning','Less than 12 hours ago'),(r'yesterday|[1-3] days','12-72 hours ago'),(r'week|month|[4-9] days','More than 3 days ago')],
      'stomach_place':[(r'upper|top','Upper part'),(r'lower|bottom','Lower part'),(r'right','Right side'),(r'left','Left side'),(r'all|everywhere','All over')],
    }
    for pat,opt in aliases.get(q.id,[]):
        if re.search(pat,t):return opt
    if 'Not sure' in q.options and re.search(r'not sure|don.t know|unsure',t):return 'Not sure'
    return None

def answer(visit,qid,raw):
    q=current_question(visit)
    if not q or q.id!=qid: return False,'That question has changed. Please answer the question shown.'
    # Emergency language must pre-empt normal questionnaire parsing, even in profile questions.
    immediate=analyse([{'role':'Patient','text':raw}])['flags']
    chest_now=any(f['feature']=='chest_pain' and f['evidence']['status']=='present' for f in immediate) and bool(re.search(r'\bnow\b|right now|currently',raw.lower()))
    chest_severe=any(f['feature']=='chest_pain' and f['evidence']['status']=='present' for f in immediate) and bool(re.search(r'\bsevere\b|unbearable|crushing',raw.lower()))
    if chest_now or chest_severe or any(f['feature'] in ('severe_dyspnea','thunderclap','weakness','cyanosis','hemoptysis','confusion') for f in immediate):
        canonical=parse_answer(q,raw) if q.id=='issue' else None
        if canonical:visit['answers'][qid]=canonical
        visit['events'].append({'question_id':qid,'question':q.text,'raw':raw,'answer':canonical or 'Urgent symptom reported','urgent_reason':'An urgent symptom was reported during the interview.'})
        return True,'Please get a staff member now. Do not wait to finish these questions.'
    value=parse_answer(q,raw)
    if value is None:return False,'I did not understand that answer. Please choose a button, or say the option number.'
    visit['answers'][qid]=value
    derived={}
    if q.id=='issue' and re.search(r'\b(?:severe|moderate|mild|unbearable)\b',raw,re.I):
        sev=parse_answer(QUESTIONS['severity'],raw)
        if sev:derived['severity']=sev;visit['answers']['severity']=sev
    visit['events'].append({'question_id':qid,'question':q.text,'raw':raw,'answer':value,'derived_answers':derived})
    return True,'Thank you. '+('Please get a staff member now.' if urgency(visit)['stop'] else 'Your answer has been noted.')

def undo(visit):
    if not visit['events']:return
    visit['events'].pop()
    visit['answers']={e['question_id']:e['answer'] for e in visit['events'] if e['answer']!='Urgent symptom reported'}
    for e in visit['events']:visit['answers'].update(e.get('derived_answers',{}))
    visit['saved']=False

# Structured answers are converted to explicit assertions; isolated yes/no never feeds the NLP baseline.
PHRASES={
 'cough_have':('I have cough.','I have no cough.'),
 'head_light':('I have light sensitivity.','I have no light sensitivity.'),
 'nausea':('I have nausea.','I have no nausea.'),
 'cough_fever':('I have fever.','I have no fever.'),
 'cough_phlegm':('I have phlegm.','I have no phlegm.'),
 'cough_aches':('I have body aches and fatigue.','I have no body aches and no fatigue.'),
 'cough_pain':('I have pain when breathing.','I have no pain when breathing.'),
 'wheeze':('I have wheezing.','I have no wheezing.'),
 'tight':('I have chest tightness.','I have no chest tightness.'),
 'trigger':('Symptoms occur with exercise and cold air.',''),
 'urine_burning':('I have dysuria.','I have no dysuria.'),
 'urine_often':('I have frequent urination.','I have no frequent urination.'),
}
def clinical_summary(visit):
    a=visit['answers'];phrases=[]
    chief={'Headache':'I have headache.','Cough or fever':'I have cough.','Breathing trouble':'I have shortness of breath.','Pain when peeing':'I have pain when urinating.'}
    # A broad category must not imply a specific symptom: cough OR fever is deliberately not added.
    if a.get('issue') in ('Headache','Breathing trouble'):phrases.append(chief[a['issue']])
    for k,(yes,no) in PHRASES.items():
        if a.get(k)=='Yes':phrases.append(yes)
        elif a.get(k)=='No' and no:phrases.append(no)
    if a.get('head_side')=='One side':phrases.append('The headache is on one side.')
    elif a.get('head_side')=='Both sides':phrases.append('The headache is on both sides.')
    if a.get('head_kind')=='Throbbing or pulsing':phrases.append('The headache is throbbing.')
    elif a.get('head_kind')=='A tight band or pressure':phrases.append('The headache feels like a tight band.')
    if a.get('details') and a['details'].lower() not in ('nothing else','no','none'):phrases.append(a['details'])
    report=analyse([{'role':'Patient','text':p} for p in phrases])
    u=urgency(visit)
    patterns=[]
    if a.get('issue')=='Chest pain':
        patterns=[{'name':'Chest pain - heart-related causes need clinician assessment','basis':'Chest symptoms cannot be diagnosed or ruled out from this questionnaire.','source':'https://www.nhs.uk/symptoms/chest-pain/'}]
        if a.get('chest_exertion') in ('Climbing stairs','Walking','Both stairs and walking'):
            patterns.append({'name':'Exertion-related chest pain pattern','basis':'Patient reports symptoms during stairs or walking; clinician should assess for heart-related causes.','source':'https://www.nhs.uk/conditions/angina/'})
    elif a.get('issue') in ('Stomach pain','Something else'):
        patterns=[{'name':'Cause not established','basis':'The present knowledge base cannot safely assess this complaint.'}]
    else:
        for r in report['differential'][:3]:
            # A shared nonspecific symptom alone is insufficient for a named pattern.
            if len(r['support'])>=2 and r['score']>0:
                patterns.append({'name':r['name'],'basis':'; '.join(dict.fromkeys(e['context'] for e in r['support'])),'source':r['source']})
    return {'visit_id':visit['id'],'token':visit['token'],'patient_name':visit.get('patient_name',''),'patient_id':visit.get('patient_id',''),'created':visit['created'],'answers':a,'events':visit['events'],'urgency':u,'patterns':patterns,'evidence':report['evidence'],'status':'Pre-assessment only. A clinician must review this report. It is not a diagnosis.','next_step':'Get a staff member now. Do not wait for the routine queue.' if u['level'] in ('Urgent help now','Staff help now') else 'Show this report to clinic staff and a clinician. Do not use it to decide that it is safe to wait.'}
