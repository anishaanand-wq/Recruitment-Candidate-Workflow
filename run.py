"""Run from this folder: python3 run.py  (Python 3.8+, standard library only)."""
import csv, json, sqlite3
from datetime import datetime
FIELDS = ['application_id','role','status','submitted_date','reviewer_role']
ALLOWED = {'status': {'pending','open','closed'}, 'role': {'owner','agent','requester'},
           'reviewer_role': {'recruiter','viewer'}}

def check_rows(rows):
    """Return (errors, warnings) per row. Never edits a value."""
    seen, out = set(), []
    for r in rows:
        errors = [f'missing {f}' for f in FIELDS if not (r.get(f) or '').strip()]
        errors += [f'unknown {f}: {r[f]}' for f, ok in ALLOWED.items() if r.get(f) and r[f] not in ok]
        if r.get('application_id') in seen: errors.append('duplicate application_id')
        seen.add(r.get('application_id'))
        warnings = []
        try: datetime.fromisoformat(r.get('submitted_date') or '')
        except ValueError:
            if r.get('submitted_date'): warnings.append('submitted_date is not ISO')
        out.append((errors, warnings))
    return out

def fresh_db():
    db = sqlite3.connect(':memory:')
    db.executescript(open('schema.sql').read())
    db.executemany('INSERT INTO users VALUES (?,?)', [('CAND-1','candidate'),('CAND-2','candidate'),
                   ('REC-1','recruiter'),('VIEW-1','viewer')])
    db.execute("INSERT INTO applications(application_id,candidate_id) VALUES ('SYN-1','CAND-1')")
    return db

def act(db, actor, action, frm, to):
    try:
        db.execute('INSERT INTO application_events(application_id,actor_id,action,from_status,to_status)'
                   " VALUES ('SYN-1',?,?,?,?)", (actor, action, frm, to))
        result = 'allowed'
    except sqlite3.IntegrityError as e:
        result = f'rejected: {e}'
    status = db.execute('SELECT status FROM applications').fetchone()[0]
    return f'{result}; status={status}'

SUBMIT = ('CAND-1','submit','draft','pending')
REVIEW = ('REC-1','start_review','pending','open')
CLOSE = ('REC-1','close','open','closed')

def flow(*steps):
    db = fresh_db()
    return [act(db, *s) for s in steps][-1]

def direct_update():
    db = fresh_db()
    try:
        db.execute("UPDATE applications SET status='closed'"); return 'allowed'
    except sqlite3.IntegrityError as e: return f'rejected: {e}'

def main():
    rows = list(csv.DictReader(open('input/practice-data.csv', newline='')))
    checks = check_rows(rows)
    transitions = fresh_db().execute('SELECT * FROM transitions').fetchall()
    with open('output/applications_checked.csv','w',newline='') as f:
        w = csv.writer(f)
        w.writerow(FIELDS + ['recruiter_actions','import_result','notes'])
        for r, (err, warn) in zip(rows, checks):
            # actions depend on the reviewer's permission, taken from reviewer_role
            acts = [a for s,_,role,a in transitions if s == r['status'] and role == r['reviewer_role']]
            w.writerow([r[k] for k in FIELDS] + ['|'.join(acts) or 'none',
                       'rejected' if err else 'accepted', '; '.join(err + warn)])

    summary = (f"rows={len(rows)} rejected={sum(bool(e) for e,_ in checks)} "
               f"date_warnings={sum(bool(w) for _,w in checks)}")
    blank = dict(rows[0], status='')
    cases = [
      ('T01','Normal input: 24 practice rows','rows=24 rejected=0 date_warnings=24', summary),
      ('T02','Missing or empty input: blank status','missing status; value left blank',
        f"{check_rows([blank])[0][0][0]}; value left {'blank' if blank['status']=='' else 'changed'}"),
      ('T03','Constraint violation: viewer starts review','rejected: transition not permitted; status=pending',
        flow(SUBMIT, ('VIEW-1','start_review','pending','open'))),
      ('T04','Full path: submit, review, close','allowed; status=closed', flow(SUBMIT, REVIEW, CLOSE)),
      ('T05',"Candidate withdraws another candidate's application",'rejected: candidate does not own application; status=pending',
        flow(SUBMIT, ('CAND-2','withdraw','pending','closed'))),
      ('T06','Reopen a closed application','rejected: transition not permitted; status=closed',
        flow(SUBMIT, REVIEW, CLOSE, ('REC-1','start_review','closed','open'))),
      ('T07','Stale request: status already changed','rejected: stale or unknown application; status=open',
        flow(SUBMIT, REVIEW, ('REC-1','reject','pending','closed'))),
      ('T08','Direct status update bypasses events','rejected: change status through application_events', direct_update()),
      ('T09','Empty file (no rows)','0 results', f'{len(check_rows([]))} results'),
    ]
    with open('output/validation-results.csv','w',newline='') as f:
        w = csv.writer(f)
        w.writerow(['test_id','test_case','expected','observed','pass_fail','evidence'])
        for tid, name, exp, obs in cases:
            res = 'PASS' if exp == obs else 'FAIL'
            w.writerow([tid,name,exp,obs,res,f'python3 run.py, case {tid}; see output/run-log.txt'])
            print(tid, res, '|', obs)

if __name__ == '__main__':
    main()
