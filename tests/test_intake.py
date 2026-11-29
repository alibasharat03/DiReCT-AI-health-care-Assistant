import os,tempfile,unittest
from unittest.mock import patch
from direct.intake import *
from direct.reporting import pdf_bytes
from direct.storage import save_visit,load_visit,list_visits,mark_reviewed
class IntakeTests(unittest.TestCase):
 def fill(self,v,items):
  for k,x in items:
   self.assertEqual(current_question(v).id,k);self.assertTrue(answer(v,k,x)[0],(k,x))
 def profile(self):
  v=new_visit();self.fill(v,[('height','five feet eleven'),('age','thirty two years old'),('weight','eighty kilograms'),('gender','male')]);return v
 def test_profile_voice_numbers(self):
  v=self.profile();self.assertEqual(v['answers']['age'],'32');self.assertEqual(v['answers']['weight'],'76-80 kg')
 def test_chest_current(self):
  v=self.profile();self.fill(v,[('issue','Chest pain'),('chest_now','Yes')]);self.assertTrue(urgency(v)['stop']);self.assertIsNone(current_question(v))
 def test_chest_uncertain(self):
  v=self.profile();self.fill(v,[('issue','Chest pain'),('chest_now','Not sure')]);self.assertTrue(urgency(v)['stop'])
 def test_chest_adaptive(self):
  v=self.profile();self.fill(v,[('issue','Chest pain'),('chest_now','No'),('severity','Mild - I can do my usual tasks'),('chest_last','More than 3 days ago'),('chest_exertion','stairs'),('chest_spread','left shoulder'),('chest_other','No'),('chest_rest','Yes'),('onset','More than a week ago'),('details','nothing else')])
  self.assertEqual(current_question(v).id,'review');self.assertEqual(urgency(v)['level'],'Staff review now');self.assertTrue(any('Exertion' in x['name'] for x in clinical_summary(v)['patterns']))
 def test_unknown_reprompts(self):
  v=self.profile();answer(v,'issue','Headache');self.assertFalse(answer(v,'severity','banana')[0]);self.assertEqual(current_question(v).id,'severity')
 def test_stale_question(self):self.assertFalse(answer(new_visit(),'gender','Male')[0])
 def test_child(self):
  v=new_visit();answer(v,'height',HEIGHTS[0]);answer(v,'age','12');self.assertEqual(urgency(v)['level'],'Staff help now');self.assertIsNone(current_question(v))
 def test_urgent_preempts(self):
  v=new_visit();answer(v,'height','I cannot breathe.');self.assertTrue(urgency(v)['stop']);undo(v);self.assertFalse(urgency(v)['stop'])
 def test_current_chest_free_speech(self):
  v=new_visit();answer(v,'height','I have chest pain right now.');self.assertTrue(urgency(v)['stop'])
 def test_negated_alert(self):
  v=self.profile();answer(v,'issue','I have no chest pain, just a headache.');self.assertFalse(urgency(v)['stop'])
 def test_headache_pattern(self):
  v=self.profile();self.fill(v,[('issue','Headache'),('severity','Moderate - it gets in the way'),('head_sudden','No'),('head_weakness','No'),('onset','1-3 days ago'),('head_side','One side'),('head_kind','Throbbing or pulsing'),('head_light','Yes'),('nausea','Yes'),('details','nothing else')]);s=clinical_summary(v)
  self.assertEqual(current_question(v).id,'review');self.assertEqual(s['patterns'][0]['name'],'Migraine');self.assertTrue(s['evidence'])
 def test_negative_symptom(self):
  v=self.profile();self.fill(v,[('issue','Headache'),('severity','Mild - I can do my usual tasks'),('head_sudden','No'),('head_weakness','No'),('onset','Today'),('head_side','Both sides'),('head_kind','A tight band or pressure'),('head_light','No'),('nausea','No'),('details','none')]);self.assertTrue(any(e['feature']=='nausea' and e['status']=='absent' for e in clinical_summary(v)['evidence']))
 def test_undo_branch(self):
  v=self.profile();answer(v,'issue','Headache');undo(v);answer(v,'issue','Chest pain');self.assertEqual(current_question(v).id,'chest_now')
 def test_ranges(self):
  self.assertEqual(parse_answer(QUESTIONS['weight'],'50.5 kg'),'51-55 kg');self.assertEqual(parse_answer(QUESTIONS['gender'],'female'),'Female');self.assertIsNone(parse_answer(QUESTIONS['height'],'5 feet 19 inches'))
 def test_storage(self):
  with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'DIRECT_DATA_DIR':td}):
   v=self.profile();self.fill(v,[('issue','Chest pain'),('chest_now','Yes')]);s=clinical_summary(v);pdf=pdf_bytes(s);self.assertTrue(pdf.startswith(b'%PDF'))
   save_visit(s,pdf);save_visit(s,pdf);self.assertEqual(len(list_visits()),1);self.assertEqual(load_visit(v['id'])['pdf'],pdf);mark_reviewed(v['id']);self.assertEqual(load_visit(v['id'])['state'],'Reviewed by staff')
 def test_mixed_yes_no(self):self.assertIsNone(parse_answer(QUESTIONS['chest_now'],'yes no'))
