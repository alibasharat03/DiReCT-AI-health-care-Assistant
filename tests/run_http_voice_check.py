"""Run the actual JS voice controller against a real local HTTP server."""
import os,sys,tempfile,threading,subprocess
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from waitress import create_server
from direct.webapp import create_app
with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'DIRECT_DATA_DIR':td}):
 app=create_app({'SECRET_KEY':'integration-test-only'})
 server=create_server(app,host='127.0.0.1',port=0,threads=4)
 thread=threading.Thread(target=server.run,daemon=True);thread.start()
 try:
  result=subprocess.run(['node',str(Path(__file__).with_name('check_direct_voice_http.js')),f'http://127.0.0.1:{server.effective_port}'],timeout=25,capture_output=True,text=True)
  print(result.stdout);print(result.stderr,end='');code=result.returncode
 finally:server.close()
 sys.exit(code)
