import io
import json
import unittest
from unittest.mock import patch, MagicMock
from direct.llm import explain
from direct.pipeline import analyse
from direct.voice import transcribe

class BackendTests(unittest.TestCase):
    def test_local_summary_request(self):
        report=analyse([{'role':'Patient','text':'I have wheezing.'}])
        fake=io.BytesIO(json.dumps({'message':{'content':'Educational summary.'}}).encode())
        with patch('urllib.request.urlopen',return_value=fake) as call:
            self.assertEqual(explain(report),'Educational summary.')
            request=call.call_args.args[0]
            self.assertEqual(request.full_url,'http://localhost:11434/api/chat')
            self.assertFalse(json.loads(request.data)['stream'])
    def test_recorded_voice_adapter_with_stub(self):
        model=MagicMock()
        model.transcribe.return_value=([type('Segment',(),{'text':' I have wheezing. '})()],None)
        with patch('direct.voice.get_model',return_value=model):
            self.assertEqual(transcribe(b'not actual audio'),'I have wheezing.')
        from pathlib import Path
        self.assertFalse(Path(model.transcribe.call_args.args[0]).exists())
