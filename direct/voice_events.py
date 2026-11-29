"""Idempotent voice answer ingestion, shared by callback and rerun fallback."""
from .intake import current_question, answer

def consume(visit,event,revision,seen):
    if not isinstance(event,dict) or not isinstance(event.get('id'),str):
        return None
    event_id=event['id']
    result={'ack':event_id,'revision':revision,'changed':False,'message':'','accepted':False}
    if event_id in seen:
        return result
    q=current_question(visit)
    text=event.get('text')
    if event.get('visit_id')!=visit['id']:
        result['message']='This answer belongs to an earlier check-in. Please answer the question shown.'
    elif not q or q.kind=='review':
        result['message']='No spoken answer is needed on this screen.'
    elif event.get('question')!=q.id or event.get('revision')!=revision:
        result['message']='The question has changed. Please answer the question shown.'
    elif not isinstance(text,str) or not text.strip():
        result['message']='I could not hear an answer. Please try again.'
    else:
        ok,msg=answer(visit,q.id,text[:3000])
        result.update(accepted=ok,message=msg,revision=revision+1,changed=True)
    seen.add(event_id)
    return result
