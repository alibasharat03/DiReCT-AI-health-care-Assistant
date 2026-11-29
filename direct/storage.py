"""Single-machine local records. Not an encrypted clinical EHR."""
import json
import os
import sqlite3
from pathlib import Path
from .pipeline import ROOT

def data_dir():
    default=Path(os.environ['LOCALAPPDATA'])/'DiReCT'/'clinic_data' if os.name=='nt' and os.environ.get('LOCALAPPDATA') else Path.home()/'.local'/'share'/'DiReCT'/'clinic_data'
    path=Path(os.environ.get('DIRECT_DATA_DIR',str(default))).expanduser()
    path.mkdir(parents=True,exist_ok=True,mode=0o700)
    return path

def connect():
    db=sqlite3.connect(data_dir()/'visits.sqlite3',timeout=15)
    db.row_factory=sqlite3.Row
    db.execute('CREATE TABLE IF NOT EXISTS visits (id TEXT PRIMARY KEY, token TEXT NOT NULL, created TEXT NOT NULL, urgency TEXT NOT NULL, issue TEXT, state TEXT NOT NULL DEFAULT "Waiting for staff", summary TEXT NOT NULL, pdf BLOB NOT NULL)')
    if 'doctor_id' not in {r['name'] for r in db.execute('PRAGMA table_info(visits)')}:
        db.execute("ALTER TABLE visits ADD COLUMN doctor_id TEXT NOT NULL DEFAULT ''")
        db.commit()
    cols={r['name'] for r in db.execute('PRAGMA table_info(visits)')}
    for col in ('patient_name','patient_id'):
        if col not in cols:db.execute(f"ALTER TABLE visits ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
    db.commit()
    return db

def save_visit(summary,pdf):
    # PDF and JSON commit together; repeat saves of the same visit are idempotent.
    with connect() as db:
        db.execute('INSERT OR IGNORE INTO visits(id,token,created,urgency,issue,summary,pdf) VALUES(?,?,?,?,?,?,?)',(summary['visit_id'],summary['token'],summary['created'],summary['urgency']['level'],summary['answers'].get('issue','Not collected'),json.dumps(summary),pdf))
        db.execute('UPDATE visits SET patient_name=?,patient_id=? WHERE id=?',(summary.get('patient_name',''),summary.get('patient_id',''),summary['visit_id']))
    return summary['visit_id']

def list_visits():
    with connect() as db:return [dict(r) for r in db.execute('SELECT id,token,created,urgency,issue,state,doctor_id,patient_name,patient_id FROM visits ORDER BY created DESC LIMIT 200')]

def load_visit(visit_id):
    with connect() as db:
        row=db.execute('SELECT * FROM visits WHERE id=?',(visit_id,)).fetchone()
    if not row:return None
    return {'summary':json.loads(row['summary']),'pdf':row['pdf'],'state':row['state']}

def mark_reviewed(visit_id):
    with connect() as db:db.execute('UPDATE visits SET state="Reviewed by staff" WHERE id=?',(visit_id,))

def assign_doctor(visit_id,doctor_id):
    with connect() as db:db.execute('UPDATE visits SET doctor_id=? WHERE id=?',(doctor_id,visit_id))

def refresh_report(summary,pdf):
    with connect() as db:db.execute('UPDATE visits SET summary=?,pdf=? WHERE id=?',(json.dumps(summary),pdf,summary['visit_id']))
