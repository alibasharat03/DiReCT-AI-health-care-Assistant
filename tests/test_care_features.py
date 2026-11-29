import os,tempfile,unittest,sqlite3
from datetime import datetime,timezone
from unittest.mock import patch
from direct.webapp import create_app
from direct.doctors import availability,all_doctors,get_setting
from direct.wording import polish
from direct.storage import load_visit,data_dir
from pypdf import PdfReader
from io import BytesIO
class CareFeatures(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,{'DIRECT_DATA_DIR':self.tmp.name,'DIRECT_STAFF_PIN':'','DIRECT_CLINIC_TIMEZONE':'Asia/Karachi'});self.env.start()
  self.app=create_app({'TESTING':True,'SECRET_KEY':'feature-test'});self.c=self.app.test_client();boot=self.c.get('/api/session').json;self.h={'X-CSRF-Token':boot['csrf']}
 def tearDown(self):self.env.stop();self.tmp.cleanup()
 def post(self,url,body):return self.c.post(url,json=body,headers=self.h)
 def setup_staff(self):self.assertEqual(self.post('/api/staff/setup',{'pin':'clinic-private-code'}).status_code,200)
 def visit(self):
  v=self.post('/api/visits',{'patient_name':'Amina Test'}).json
  for raw in ['five feet eleven','42','80','Female','Headache','Mild - I can do my usual tasks','No','No','Today','Both sides','A tight band or pressure','No','No','i dont have fever. i taking aspirin 75 mg from 2 days']:
   r=self.post('/api/visits/'+v['id']+'/answers',{'event_id':str(v['revision']),'revision':v['revision'],'question':v['question']['id'],'text':raw});self.assertEqual(r.status_code,200,r.json);v=r.json
  self.assertEqual(v['question']['kind'],'review');return v
 def test_physical_name_required_and_id_distinct(self):
  self.assertEqual(self.post('/api/visits',{}).status_code,400)
  v=self.post('/api/visits',{'patient_name':'Amina Test'}).json
  self.assertEqual(v['patient_name'],'Amina Test');self.assertTrue(v['patient_id'].startswith('P-'));self.assertNotEqual(v['patient_id'],v['token'])
 def test_setup_persistent_hash_and_no_overwrite(self):
  self.setup_staff();hashed=get_setting('staff_pin_hash');self.assertNotEqual(hashed,'clinic-private-code');self.assertIn('scrypt',hashed)
  self.assertEqual(self.post('/api/staff/setup',{'pin':'other-private-code'}).status_code,409)
  self.post('/api/staff/logout',{});self.assertEqual(self.post('/api/staff/login',{'pin':'wrong'}).status_code,403)
  self.assertEqual(self.post('/api/staff/login',{'pin':'clinic-private-code'}).status_code,200)
 def test_add_edit_doctor_persistent(self):
  body={'name':'Dr. Test Physician','specialty':'General Physician','days':[0,2,4],'start':'10:00','end':'16:00','schedule_confirmed':True,'active':True}
  self.assertEqual(self.post('/api/staff/doctors',body).status_code,403);self.setup_staff()
  added=self.post('/api/staff/doctors',body);self.assertEqual(added.status_code,200);did=added.json['doctor']['id']
  self.assertTrue(next(d for d in all_doctors() if d['id']==did)['schedule_confirmed'])
  body['active']=False;self.assertEqual(self.post('/api/staff/doctors/'+did,body).status_code,200);self.assertFalse(any(d['id']==did for d in all_doctors()))
 def test_invalid_hours_rejected(self):
  self.setup_staff();r=self.post('/api/staff/doctors',{'name':'Dr. Schedule Test','specialty':'Cardiologist','days':[0],'start':'17:00','end':'09:00','schedule_confirmed':True})
  self.assertEqual(r.status_code,400)
 def test_default_hours_not_fabricated(self):
  self.assertTrue(all(d['schedule_confirmed'] is False for d in all_doctors()));self.assertEqual(availability(all_doctors()[0])['label'],'Hours not confirmed')
 def test_schedule_timezone_and_closing_boundary(self):
  d={'days':[0],'start':'09:00','end':'17:00','schedule_confirmed':True}
  self.assertTrue(availability(d,datetime(2026,10,26,8,tzinfo=timezone.utc))['scheduled_now'])
  self.assertFalse(availability(d,datetime(2026,10,26,12,tzinfo=timezone.utc))['scheduled_now'])
 def test_note_preserves_negation_dose_and_original(self):
  v=self.visit();note=v['events'][-1];self.assertIn('do not have fever',note['answer']);self.assertIn('aspirin 75 mg',note['answer']);self.assertIn('for 2 days',note['answer']);self.assertIn('i dont',note['raw'])
  edited=self.post('/api/visits/'+v['id']+'/note',{'text':'i no take medcine'});self.assertEqual(edited.status_code,200);self.assertEqual(edited.json['events'][-1]['answer'],'I do not take medication.')
 def test_patient_doctor_choice_and_named_pdf(self):
  v=self.visit();v=self.post('/api/visits/'+v['id']+'/confirm',{}).json
  self.assertTrue(v['recommended_doctors']);doctor=v['recommended_doctors'][0]
  r=self.post('/api/visits/'+v['id']+'/select-doctor',{'doctor_id':doctor['id']});self.assertEqual(r.status_code,200)
  record=load_visit(v['id']);self.assertEqual(record['summary']['patient_name'],'Amina Test');self.assertEqual(record['summary']['selected_doctor']['id'],doctor['id'])
  text=' '.join(p.extract_text() for p in PdfReader(BytesIO(record['pdf'])).pages)
  for word in ['Amina Test',v['patient_id'],doctor['name'],'Patient said:']:self.assertIn(word,text)
 def test_urgent_no_routine_doctor_selection(self):
  v=self.post('/api/visits',{'patient_name':'Urgent Test'}).json
  r=self.post('/api/visits/'+v['id']+'/answers',{'event_id':'urgent','revision':0,'question':'height','text':'I cannot breathe.'});self.assertTrue(r.json['saved']);self.assertEqual(r.json['recommended_doctors'],[])
  self.assertEqual(self.post('/api/visits/'+v['id']+'/select-doctor',{'doctor_id':'basharat'}).status_code,409)
 def test_public_ui_has_no_development_badges(self):
  with self.c.get('/') as response:html=response.data.decode().lower()
  self.assertNotIn('prototype',html);self.assertNotIn('3.0',html);self.assertIn('doctor review required',html)
