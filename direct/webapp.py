"""Same-origin browser -> Python API, replacing the iframe widget transport."""
import os,secrets,time,threading
from io import BytesIO
from dataclasses import asdict
from flask import Flask,jsonify,request,session,send_file,send_from_directory
from .pipeline import ROOT
from .intake import new_visit,current_question,answer,undo,urgency,route,clinical_summary
from .reporting import pdf_bytes
from .storage import save_visit,list_visits,load_visit,mark_reviewed,assign_doctor,refresh_report
from .doctors import directory,all_doctors,update_doctor,recommendations,SPECIALTIES,get_setting,first_setting
from werkzeug.security import generate_password_hash,check_password_hash
import re
VERSION='care'

def create_app(test_config=None):
    app=Flask(__name__,static_folder=str(ROOT/'web'),static_url_path='/assets')
    app.config.update(SECRET_KEY=os.environ.get('DIRECT_SESSION_SECRET') or secrets.token_hex(32),MAX_CONTENT_LENGTH=65536,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Strict')
    if test_config:app.config.update(test_config)
    visits={};lock=threading.RLock()
    def fail(message,status=400,**extra):return jsonify(error=message,**extra),status
    @app.before_request
    def guard():
        if request.method in ('POST','PUT','DELETE'):
            origin=request.headers.get('Origin')
            if origin and origin.rstrip('/')!=request.host_url.rstrip('/'):return fail('Request origin not allowed.',403)
            if not session.get('csrf') or not secrets.compare_digest(request.headers.get('X-CSRF-Token',''),session['csrf']):return fail('Session expired. Refresh the page.',403)
    @app.after_request
    def headers(r):
        r.headers['Cache-Control']='no-store';r.headers['X-Content-Type-Options']='nosniff';r.headers['X-Frame-Options']='DENY';r.headers['Referrer-Policy']='same-origin';return r
    def get_visit(vid):
        if session.get('visit_id')!=vid:return None
        return visits.get(vid)
    def state(item):
        v=item['visit'];u=urgency(v)
        if u['stop'] and not v['saved']:save(v)
        q=current_question(v) if not v['saved'] else None
        return {'id':v['id'],'token':v['token'],'patient_name':v.get('patient_name',''),'patient_id':v.get('patient_id',''),'recommended_doctors':recommendations({'answers':v['answers'],'urgency':u,'events':v['events']}) if v['saved'] else [],'selected_doctor':v.get('selected_doctor'),'revision':item['revision'],'question':asdict(q) if q else None,'answers':v['answers'],'events':v['events'],'urgency':u,'saved':v['saved'],'completed':len(v['answers']),'total':max(6,len(route(v))),'pdf_url':f"/api/visits/{v['id']}/pdf" if v['saved'] else None,'patterns':clinical_summary(v)['patterns'] if v['saved'] else []}
    def save(v):
        summary=clinical_summary(v);save_visit(summary,pdf_bytes(summary));v['saved']=True
    def staff():return session.get('staff_until',0)>time.time()
    def configured():return bool(os.environ.get('DIRECT_STAFF_PIN') or get_setting('staff_pin_hash'))
    @app.get('/')
    def index():return send_from_directory(ROOT/'web','index.html')
    @app.get('/api/session')
    def bootstrap():
        if 'csrf' not in session:session['csrf']=secrets.token_urlsafe(24)
        return jsonify(csrf=session['csrf'],staff_configured=configured(),doctors=directory(),specialties=SPECIALTIES)
    @app.post('/api/visits')
    def start():
        body=request.get_json(silent=True) or {}
        name=' '.join(body.get('patient_name','').split()) if isinstance(body.get('patient_name',''),str) else ''
        if not 2<=len(name)<=80 or not any(c.isalpha() for c in name):return fail('Please type the patient name (2-80 characters).')
        with lock:
            old=session.get('visit_id');visits.pop(old,None)
            v=new_visit();v['patient_name']=name;visits[v['id']]={'visit':v,'revision':0,'seen':{}};session['visit_id']=v['id'];session.pop('staff_until',None)
            return jsonify(state(visits[v['id']]))
    @app.get('/api/visits/<vid>')
    def get_state(vid):
        with lock:
            item=get_visit(vid)
            return jsonify(state(item)) if item else fail('Check-in not found. Start a new check-in.',404)
    @app.post('/api/visits/<vid>/answers')
    def submit(vid):
        body=request.get_json(silent=True) or {}
        with lock:
            item=get_visit(vid)
            if not item:return fail('Check-in expired. Start again.',404)
            event_id=body.get('event_id');raw=body.get('text');q=current_question(item['visit'])
            if not isinstance(event_id,str) or not 1<=len(event_id)<=100 or not isinstance(raw,str) or not raw.strip() or len(raw)>3000:return fail('Please give a short answer.')
            if event_id in item['seen']:return jsonify({**state(item),'ack':event_id,**item['seen'][event_id],'duplicate':True})
            if item['visit']['saved'] or not q or q.kind=='review':return fail('This check-in is ready for review.',409,state=state(item))
            if q.id!=body.get('question') or item['revision']!=body.get('revision'):return fail('The question changed. Please answer the question shown.',409,state=state(item))
            ok,message=answer(item['visit'],q.id,raw)
            item['seen'][event_id]={'accepted':ok,'message':message};item['revision']+=1
            return jsonify({**state(item),'ack':event_id,'accepted':ok,'message':message})
    @app.post('/api/visits/<vid>/back')
    def back(vid):
        with lock:
            item=get_visit(vid)
            if not item:return fail('Check-in not found.',404)
            if item['visit']['saved']:return fail('A saved report is retained. Start a new check-in to correct it.',409)
            undo(item['visit']);item['revision']+=1;return jsonify(state(item))
    @app.post('/api/visits/<vid>/confirm')
    def confirm(vid):
        with lock:
            item=get_visit(vid)
            if not item:return fail('Check-in not found.',404)
            q=current_question(item['visit'])
            if not item['visit']['saved'] and (not q or q.kind!='review'):return fail('Complete the questions and review your answers first.',409)
            if not item['visit']['saved']:save(item['visit'])
            return jsonify(state(item))
    @app.get('/api/visits/<vid>/pdf')
    def pdf(vid):
        if not get_visit(vid) and not staff():return fail('Access denied.',403)
        saved=load_visit(vid)
        if not saved:return fail('Report is not saved yet.',404)
        return send_file(BytesIO(saved['pdf']),mimetype='application/pdf',as_attachment=True,download_name=saved['summary']['token']+'-pre-assessment.pdf')
    @app.post('/api/staff/setup')
    def setup():
        if configured():return fail('Staff access is already configured.',409)
        body=request.get_json(silent=True) or {};pin=body.get('pin','')
        if not isinstance(pin,str) or not 8<=len(pin)<=128:return fail('Choose an access code with 8-128 characters.')
        if not first_setting('staff_pin_hash',generate_password_hash(pin)):return fail('Staff access is already configured.',409)
        session['staff_until']=time.time()+600;return jsonify(ok=True)
    @app.post('/api/staff/login')
    def login():
        if not configured():return fail('Set up staff access first.',403)
        body=request.get_json(silent=True) or {};pin=body.get('pin','');envpin=os.environ.get('DIRECT_STAFF_PIN','')
        good=isinstance(pin,str) and (secrets.compare_digest(pin,envpin) if envpin else check_password_hash(get_setting('staff_pin_hash'),pin))
        if not good:return fail('Access code not recognised.',403)
        session['staff_until']=time.time()+600;return jsonify(ok=True)
    @app.post('/api/staff/logout')
    def logout():session.pop('staff_until',None);return jsonify(ok=True)
    @app.get('/api/staff/visits')
    def records():
        if not staff():return fail('Unlock staff records first.',403)
        return jsonify(visits=list_visits(),doctors=directory(True),specialties=SPECIALTIES)
    @app.post('/api/staff/visits/<vid>/review')
    def reviewed(vid):
        if not staff():return fail('Staff access required.',403)
        mark_reviewed(vid);return jsonify(ok=True)
    @app.post('/api/staff/visits/<vid>/assign')
    def assign(vid):
        if not staff():return fail('Staff access required.',403)
        doctor=(request.get_json(silent=True) or {}).get('doctor_id','')
        if doctor not in [d['id'] for d in all_doctors()]+['']:return fail('Choose a listed doctor.')
        if not load_visit(vid):return fail('Visit not found.',404)
        assign_doctor(vid,doctor);return jsonify(ok=True)
    @app.get('/api/doctors')
    def public_doctors():return jsonify(doctors=directory())
    @app.post('/api/staff/doctors')
    def add_doctor():
        if not staff():return fail('Staff access required.',403)
        try:return jsonify(doctor=update_doctor(request.get_json(silent=True)),doctors=directory(True))
        except ValueError as e:return fail(str(e))
    @app.post('/api/staff/doctors/<did>')
    def edit_doctor(did):
        if not staff():return fail('Staff access required.',403)
        try:return jsonify(doctor=update_doctor(request.get_json(silent=True),did),doctors=directory(True))
        except ValueError as e:return fail(str(e))
    @app.post('/api/visits/<vid>/note')
    def edit_note(vid):
        with lock:
            item=get_visit(vid)
            if not item:return fail('Check-in not found.',404)
            v=item['visit'];q=current_question(v)
            raw=(request.get_json(silent=True) or {}).get('text','')
            if v['saved'] or not q or q.kind!='review' or not v['events'] or v['events'][-1]['question_id']!='details':return fail('This note cannot be edited on this screen.',409)
            if not isinstance(raw,str) or not raw.strip() or len(raw)>3000:return fail('Enter a short note.')
            undo(v);answer(v,'details',raw);item['revision']+=1;return jsonify(state(item))
    @app.post('/api/visits/<vid>/select-doctor')
    def choose_doctor(vid):
        with lock:
            item=get_visit(vid)
            if not item:return fail('Check-in not found.',404)
            v=item['visit']
            if not v['saved']:return fail('Save the report first.',409)
            if urgency(v)['level']=='Urgent help now':return fail('Get staff help now; do not wait to choose a routine appointment.',409)
            did=(request.get_json(silent=True) or {}).get('doctor_id')
            doctor=next((d for d in directory() if d['id']==did),None)
            if not doctor:return fail('Choose an active doctor.')
            v['selected_doctor']={'id':doctor['id'],'name':doctor['name'],'specialty':doctor['specialty'],'availability':doctor['availability']['label'],'status':'Patient preference - reception must confirm a time.'}
            assign_doctor(vid,did)
            summary=clinical_summary(v);summary['selected_doctor']=v['selected_doctor'];refresh_report(summary,pdf_bytes(summary))
            return jsonify(state(item))
    return app
