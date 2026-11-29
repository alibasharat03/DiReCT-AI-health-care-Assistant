import os,tempfile,unittest
from unittest.mock import patch
from direct.webapp import create_app
from direct.intake import QUESTIONS,parse_answer,HEIGHTS
class DirectAppTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.patch=patch.dict(os.environ,{'DIRECT_DATA_DIR':self.tmp.name,'DIRECT_STAFF_PIN':'staff-test'});self.patch.start()
  self.app=create_app({'TESTING':True,'SECRET_KEY':'test-key'});self.c=self.app.test_client();self.boot=self.c.get('/api/session').json;self.h={'X-CSRF-Token':self.boot['csrf']};self.v=self.c.post('/api/visits',json={'patient_name':'Test Patient'},headers=self.h).json
 def tearDown(self):self.patch.stop();self.tmp.cleanup()
 def post(self,path,body):return self.c.post(path,json=body,headers=self.h)
 def say(self,text,event_id=None):
  r=self.post('/api/visits/'+self.v['id']+'/answers',{'event_id':event_id or str(self.v['revision']),'question':self.v['question']['id'],'revision':self.v['revision'],'text':text});self.assertEqual(r.status_code,200,r.json);self.v=r.json;return r
 def profile(self):
  for raw in ['five feet eleven','thirty two','80 kg kg','male']:self.say(raw)
 def test_context_numeric_units(self):
  for raw in ['80','80 kgs','80 kilogram','80 kilo','80 kg kg','eighty kilograms','my weight is 80']:
   self.assertEqual(parse_answer(QUESTIONS['weight'],raw),'76-80 kg',raw)
  for raw in ['five feet eleven','five eleven','5.11','5 feet and 11 inches','180 cm']:
   self.assertEqual(parse_answer(QUESTIONS['height'],raw),HEIGHTS[3],raw)
  self.assertEqual(parse_answer(QUESTIONS['weight'],'76 to 80 kilograms'),'76-80 kg')
 def test_voice_http_profile_no_form_button(self):
  self.say('five feet eleven');self.assertEqual(self.v['question']['id'],'age')
  self.say('32');self.assertEqual(self.v['question']['id'],'weight')
  self.say('80 kg kg');self.assertEqual(self.v['answers']['weight'],'76-80 kg');self.assertEqual(self.v['question']['id'],'gender')
 def test_natural_severe_chest(self):
  self.profile();self.say('I have a severe pain in chest')
  self.assertEqual(self.v['answers']['issue'],'Chest pain');self.assertTrue(self.v['urgency']['stop']);self.assertTrue(self.v['saved'])
 def test_moderate_chest_derived_severity(self):
  self.profile();self.say('I have moderate chest pain');self.assertEqual(self.v['question']['id'],'chest_now');self.say('No');self.assertEqual(self.v['question']['id'],'chest_last')
 def test_unknown_reprompts(self):
  self.say('banana');self.assertFalse(self.v['accepted']);self.assertEqual(self.v['question']['id'],'height');self.assertEqual(self.v['revision'],1)
 def test_idempotent_retry(self):
  v=self.v.copy();body={'event_id':'same-id','question':'height','revision':0,'text':'five feet eleven'}
  for i in range(2):r=self.post('/api/visits/'+v['id']+'/answers',body);self.assertEqual(r.status_code,200)
  self.assertEqual(len(r.json['events']),1);self.assertEqual(r.json['question']['id'],'age')
 def test_unknown_retry_stays_rejected(self):
  body={'event_id':'bad-id','question':'height','revision':0,'text':'banana'}
  self.post('/api/visits/'+self.v['id']+'/answers',body);r=self.post('/api/visits/'+self.v['id']+'/answers',body);self.assertFalse(r.json['accepted'])
 def test_cookie_and_csrf_isolation(self):
  other=self.app.test_client();self.assertEqual(other.get('/api/visits/'+self.v['id']).status_code,404)
  self.assertEqual(self.c.post('/api/visits',json={}).status_code,403)
 def test_staff_names_and_assignment(self):
  names=[d['name'] for d in self.boot['doctors']]
  self.assertEqual(names[:4],['Dr. Basharat Ali Awan','Dr. Mirza Saad Baig','Dr. Abdullah Atta','Dr. Talal Ur Rehman']);self.assertGreaterEqual(len(names),8)
  self.profile();self.say('Chest pain');self.say('Yes');vid=self.v['id']
  self.assertEqual(self.c.get('/api/staff/visits').status_code,403)
  self.assertEqual(self.post('/api/staff/login',{'pin':'staff-test'}).status_code,200)
  self.assertEqual(self.post('/api/staff/visits/'+vid+'/assign',{'doctor_id':'basharat'}).status_code,200)
  self.assertEqual(self.c.get('/api/staff/visits').json['visits'][0]['doctor_id'],'basharat')
  pdf=self.c.get('/api/visits/'+vid+'/pdf');self.assertEqual(pdf.mimetype,'application/pdf');self.assertTrue(pdf.data.startswith(b'%PDF'))
 def test_full_report_flow(self):
  self.profile()
  for raw in ['Headache','Moderate - it gets in the way','No','No','Today','One side','Throbbing or pulsing','Yes','Yes','nothing else']:self.say(raw)
  self.assertEqual(self.v['question']['kind'],'review')
  r=self.post('/api/visits/'+self.v['id']+'/confirm',{});self.assertTrue(r.json['saved']);self.assertTrue(r.json['pdf_url'])
 def test_html_no_iframe(self):
  with self.c.get('/') as response:text=response.data.decode()
  self.assertNotIn('<iframe',text);self.assertIn('DiReCTcare',text)
