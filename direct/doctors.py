"""Editable clinic directory and schedule-derived referral options."""
import json,sqlite3,uuid,threading,re,os
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from .storage import data_dir
SPECIALTIES=['General Physician','Cardiologist','Orthopaedic Surgeon','Gynaecologist','Paediatrician','Neurologist','Urologist','Psychologist','Dermatologist','ENT Specialist']
SEEDS=[('basharat','Dr. Basharat Ali Awan','Cardiologist','BA'),('saad','Dr. Mirza Saad Baig','General Physician','SB'),('abdullah','Dr. Abdullah Atta','Orthopaedic Surgeon','AA'),('talal','Dr. Talal Ur Rehman','Paediatrician','TR'),('ayesha','Dr. Ayesha Khan','Gynaecologist','AK'),('farhan','Dr. Farhan Malik','General Physician','FM'),('sana','Dr. Sana Ahmed','Neurologist','SA'),('omar','Dr. Omar Hassan','Urologist','OH'),('hina','Dr. Hina Shah','Paediatrician','HS'),('zain','Dr. Zain Ali','Cardiologist','ZA')]
DOCTORS=[{'id':i,'name':n,'specialty':s,'initials':a,'color':['teal','blue','amber','purple'][idx%4],'days':[],'start':'09:00','end':'17:00','schedule_confirmed':False,'active':True} for idx,(i,n,s,a) in enumerate(SEEDS)]
_lock=threading.RLock()
def db():
 c=sqlite3.connect(data_dir()/'directory.sqlite3',timeout=15);c.row_factory=sqlite3.Row
 c.execute('CREATE TABLE IF NOT EXISTS doctors (id TEXT PRIMARY KEY,data TEXT NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY,value TEXT NOT NULL)')
 if not c.execute('SELECT 1 FROM doctors LIMIT 1').fetchone():c.executemany('INSERT INTO doctors VALUES(?,?)',[(d['id'],json.dumps(d)) for d in DOCTORS])
 c.commit();return c

def get_setting(key):
 with _lock,db() as c:
  r=c.execute('SELECT value FROM settings WHERE key=?',(key,)).fetchone();return r['value'] if r else None

def first_setting(key,value):
 with _lock,db() as c:
  result=c.execute('INSERT OR IGNORE INTO settings VALUES(?,?)',(key,value));return result.rowcount==1

def all_doctors(include_inactive=False):
 with _lock,db() as c:rows=[json.loads(r['data']) for r in c.execute('SELECT data FROM doctors ORDER BY rowid')]
 return rows if include_inactive else [d for d in rows if d.get('active',True)]

def update_doctor(body,doctor_id=None):
 if not isinstance(body,dict):raise ValueError('Please enter doctor details.')
 name=' '.join(str(body.get('name','')).split());specialty=body.get('specialty','')
 if not 3<=len(name)<=100:raise ValueError('Enter a doctor name (3-100 characters).')
 if specialty not in SPECIALTIES:raise ValueError('Choose a listed speciality.')
 days=body.get('days',[]);start=body.get('start','09:00');end=body.get('end','17:00')
 if not isinstance(days,list) or any(type(x)!=int or x<0 or x>6 for x in days):raise ValueError('Choose valid days.')
 if not all(isinstance(t,str) and re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',t) for t in (start,end)) or end<=start:raise ValueError('Closing time must be later than opening time on the same day.')
 confirmed=body.get('schedule_confirmed') is True
 if confirmed and not days:raise ValueError('Choose at least one day before confirming hours.')
 with _lock,db() as c:
  old=c.execute('SELECT data FROM doctors WHERE id=?',(doctor_id,)).fetchone() if doctor_id else None
  if doctor_id and not old:raise ValueError('Doctor profile not found.')
  d=json.loads(old['data']) if old else {'id':uuid.uuid4().hex,'color':'teal'}
  initials=''.join(w[0] for w in name.replace('Dr.','').split()[:2]).upper()
  d.update(name=name,specialty=specialty,initials=initials,days=sorted(set(days)),start=start,end=end,schedule_confirmed=confirmed,active=body.get('active',True) is True)
  c.execute('INSERT OR REPLACE INTO doctors VALUES(?,?)',(d['id'],json.dumps(d)));return d

def availability(d,now=None):
 zone=ZoneInfo(os.environ.get('DIRECT_CLINIC_TIMEZONE','Asia/Karachi'));now=(now or datetime.now(zone)).astimezone(zone)
 if not d.get('schedule_confirmed') or not d.get('days'):return {'label':'Hours not confirmed','scheduled_now':False,'next':None,'timezone':str(zone)}
 current=now.strftime('%H:%M');active=now.weekday() in d['days'] and d['start']<=current<d['end']
 next_start=None
 for i in range(8):
  day=now+timedelta(days=i)
  if day.weekday() in d['days']:
   hour,minute=map(int,d['start'].split(':'));candidate=day.replace(hour=hour,minute=minute,second=0,microsecond=0)
   if candidate>now:next_start=candidate;break
 return {'label':f"Scheduled now · until {d['end']}" if active else ('Next hours · '+next_start.strftime('%a %d %b, %H:%M') if next_start else 'No upcoming hours'),'scheduled_now':active,'next':next_start.isoformat() if next_start else None,'timezone':str(zone),'hours':d['start']+'–'+d['end']}

def directory(include_inactive=False):return [{**d,'availability':availability(d)} for d in all_doctors(include_inactive)]

def recommendations(visit):
 if visit['urgency']['level']=='Urgent help now':return []
 a=visit['answers'];age=int(a.get('age',18))
 desired='Paediatrician' if age<18 else {'Chest pain':'Cardiologist','Headache':'Neurologist','Pain when peeing':'Urologist'}.get(a.get('issue'),'General Physician')
 if a.get('issue')=='Something else':
  raw=' '.join(e.get('raw','') for e in visit.get('events',[])).lower()
  if re.search(r'\b(knee|joint|bone|fracture|back pain)\b',raw):desired='Orthopaedic Surgeon'
  elif re.search(r'\b(menstrual|periods|pregnan|gynaec|gynec)',raw):desired='Gynaecologist'
 candidates=[d for d in directory() if d['specialty'] in (desired,'General Physician')]
 for d in candidates:d['reason']='Matches the reported symptom category.' if d['specialty']==desired else 'General assessment and referral support.'
 return sorted(candidates,key=lambda d:(d['specialty']!=desired,not d['availability']['scheduled_now'],d['name']))[:4]
