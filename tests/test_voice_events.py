import unittest
from direct.intake import new_visit,current_question
from direct.voice_events import consume
class VoiceEventTests(unittest.TestCase):
 def event(self,v,**kw):
  return {'id':'speech-1','visit_id':v['id'],'question':'height','revision':0,'text':'five feet eleven',**kw}
 def test_spoken_answer_advances_without_button(self):
  v=new_visit();seen=set();r=consume(v,self.event(v),0,seen)
  self.assertTrue(r['accepted']);self.assertEqual(current_question(v).id,'age');self.assertEqual(r['revision'],1)
 def test_retry_does_not_answer_next_question_twice(self):
  v=new_visit();seen=set();event=self.event(v)
  first=consume(v,event,0,seen);second=consume(v,{**event,'delivery_attempt':2},1,seen)
  self.assertEqual(len(v['events']),1);self.assertEqual(second['ack'],event['id']);self.assertEqual(second['revision'],1)
 def test_unknown_speech_reprompts_and_acknowledges(self):
  v=new_visit();r=consume(v,self.event(v,text='banana'),0,set())
  self.assertFalse(r['accepted']);self.assertEqual(r['ack'],'speech-1');self.assertEqual(r['revision'],1);self.assertEqual(current_question(v).id,'height')
 def test_old_visit_cannot_answer_current_patient(self):
  v=new_visit();r=consume(v,self.event(v,visit_id='old-patient'),0,set())
  self.assertFalse(r['accepted']);self.assertFalse(v['events']);self.assertEqual(r['ack'],'speech-1')
 def test_old_question_cannot_advance(self):
  v=new_visit();r=consume(v,self.event(v,question='age'),0,set())
  self.assertFalse(r['accepted']);self.assertFalse(v['events'])
 def test_revision_mismatch_is_explicitly_acknowledged(self):
  v=new_visit();r=consume(v,self.event(v,revision=9),0,set())
  self.assertEqual(r['ack'],'speech-1');self.assertFalse(v['events'])
