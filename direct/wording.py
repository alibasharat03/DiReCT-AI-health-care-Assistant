"""Conservative wording cleanup. Never infers diagnoses, medicines or missing facts."""
import re
FIXES={'medcine':'medication','medicin':'medication','medicines':'medications','meds':'medications','allargy':'allergy','alergy':'allergy','allergys':'allergies','feaver':'fever','hedache':'headache','headach':'headache','docter':'doctor','brething':'breathing','sometime':'sometimes','becoz':'because','bcoz':'because','plz':'please'}
def polish(text):
 text=re.sub(r'\s+',' ',text).strip()
 if text.lower().strip(' .!') in ('none','nothing else','no more','nothing'):return 'Nothing else to add.'
 text=re.sub(r'\b(?:'+ '|'.join(FIXES)+r')\b',lambda m:FIXES[m.group().lower()],text,flags=re.I)
 rules=[(r'\bi hav\b','I have'),(r'\bi has\b','I have'),(r'\bi is\b','I am'),(r'\bi dont\b','I do not'),(r"\bi don't\b",'I do not'),(r'\bi no take\b','I do not take'),(r'\bi taking\b','I am taking'),(r'\bi am take\b','I am taking'),(r'\bi have not any\b','I do not have any'),(r'\bsince (\d+) days?\b',r'for \1 days'),(r'\bfrom (\d+) days?\b',r'for \1 days'),(r'\bi\b','I')]
 for pattern,value in rules:text=re.sub(pattern,value,text,flags=re.I)
 text=re.sub(r'\bI am taking (.+?) for (\d+) days\b',r'I have been taking \1 for \2 days',text)
 if text:text=text[0].upper()+text[1:]
 if text and text[-1] not in '.!?':text+='.'
 return text
