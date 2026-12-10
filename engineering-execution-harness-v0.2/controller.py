#!/usr/bin/env python3
"""Persistent, bounded local engineering controller. Config is trusted operator input."""
import argparse, contextlib, datetime, fcntl, hashlib, html, json, os, pathlib, plistlib, re, signal, sqlite3, stat, subprocess, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
class Blocked(Exception): pass
class Failed(Exception): pass

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def digest(x): return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def git(repo,*args):
    r=subprocess.run(['git','-C',str(repo),*args],capture_output=True,text=True,timeout=60)
    if r.returncode: raise Blocked('Git command failed: '+args[0])
    return r.stdout.strip()
def status(repo): return git(repo,'status','--porcelain=v1','--untracked-files=all')
def paths(repo):
    # NUL-delimited names preserve whitespace and unusual filenames.
    result=subprocess.run(['git','-C',str(repo),'status','--porcelain=v1','-z','--untracked-files=all','--no-renames'],capture_output=True,check=True,timeout=60)
    return [x[3:].decode('utf-8','strict') for x in result.stdout.split(b'\0') if x]
def head(repo): return git(repo,'rev-parse','HEAD')
def patch(repo): return git(repo,'diff','--cached','--no-ext-diff','--binary','HEAD')
def fingerprint(repo):
    h=hashlib.sha256()
    for name in sorted(paths(repo)):
        p=repo/name; h.update(name.encode()+b'\0')
        if p.is_symlink(): h.update(os.readlink(p).encode())
        elif p.is_file():
            with p.open('rb') as f:
                for b in iter(lambda:f.read(65536),b''): h.update(b)
        else: h.update(b'<missing>')
    h.update(git(repo,'diff','--cached','--binary','HEAD').encode())
    return h.hexdigest()

def load_reviewer_key():
    """Load OPENAI_API_KEY from the ignored, owner-only controller env file."""
    if os.environ.get('OPENAI_API_KEY'): return True
    envfile=HERE.parent/'.env.local'
    if not envfile.is_file() or envfile.is_symlink(): return False
    if stat.S_IMODE(envfile.stat().st_mode)&0o077: raise Blocked('Local reviewer credential permissions must be 0600')
    try:
        ignored=subprocess.run(['git','-C',str(HERE.parent),'check-ignore','-q','--','.env.local'],capture_output=True).returncode==0
        tracked=subprocess.run(['git','-C',str(HERE.parent),'ls-files','--error-unmatch','--','.env.local'],capture_output=True).returncode==0
    except Exception: raise Blocked('Could not verify local reviewer credential Git exclusion')
    if not ignored or tracked: raise Blocked('Local reviewer credential must be ignored and untracked')
    content=envfile.read_text(encoding='utf-8-sig')
    found=None
    for line in content.splitlines():
        match=re.match(r'^\s*(?:export\s+)?OPENAI_API_KEY\s*=\s*(.*?)\s*$',line)
        if match:
            value=match.group(1)
            if len(value)>=2 and value[0]==value[-1] and value[0] in ('"',"'"): value=value[1:-1]
            else: value=re.sub(r'\s+#.*$','',value).strip()
            if value: found=value
    if not found: return False
    os.environ['OPENAI_API_KEY']=found
    return True

def check_openai_connectivity():
    if not load_reviewer_key(): raise Blocked('No OPENAI_API_KEY found in the local environment or .env.local')
    req=urllib.request.Request('https://api.openai.com/v1/models',headers={'Authorization':'Bearer '+os.environ['OPENAI_API_KEY'],'Accept':'application/json'})
    try:
        with urllib.request.urlopen(req,timeout=15) as response:
            return response.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        raise Failed('OpenAI connectivity request failed; details were suppressed to protect credentials')

def gate_environment(source=None):
    """Only pass runtime settings to project gates; never pass API or user secrets."""
    source=os.environ if source is None else source
    allowed=('PATH','HOME','TMPDIR','TMP','TEMP','LANG','LC_ALL','LC_CTYPE','SYSTEMROOT','WINDIR')
    return {k:source[k] for k in allowed if isinstance(source.get(k),str)}

def redact_excerpt(value,limit=2500):
    patterns=(
        r'-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)',
        r'\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b',
        r'(?i)(authorization\s*[:=]\s*bearer\s+)\S+',
    )
    for pattern in patterns: value=re.sub(pattern,'[REDACTED_SECRET]',value)
    return value[:limit]

def review_receipt(verdict,base,tree,diff,model,gates):
    """Persist only a bounded, redacted verdict tied to the exact reviewed revision."""
    if not isinstance(verdict,dict) or type(verdict.get('pass')) is not bool: raise Failed('Invalid independent review verdict')
    reason=verdict.get('reason')
    if not isinstance(reason,str) or not reason.strip(): raise Failed('Independent review omitted its reason')
    reason=redact_excerpt(reason,1200).replace('\x00','').strip()
    if not reason: raise Failed('Independent review omitted its reason')
    source=verdict.get('findings')
    if not isinstance(source,list) or len(source)>8: raise Failed('Invalid independent review findings')
    if verdict['pass'] is False and not source: raise Failed('Independent rejection omitted actionable findings')
    findings=[]
    for item in source:
        if not isinstance(item,dict): raise Failed('Invalid independent review finding')
        severity=item.get('severity'); path=item.get('path'); line=item.get('line'); evidence=item.get('evidence'); action=item.get('action')
        if severity not in ('critical','major','minor','info') or not isinstance(path,str) or type(line) is not int or line<0 or line>1000000 or not isinstance(evidence,str) or not isinstance(action,str):
            raise Failed('Invalid independent review finding')
        safe={'severity':severity,'path':redact_excerpt(path,240).replace('\x00','').strip(),'line':line,
              'evidence':redact_excerpt(evidence,350).replace('\x00','').strip(),
              'action':redact_excerpt(action,350).replace('\x00','').strip()}
        if not safe['path'] or not safe['evidence'] or not safe['action']:
            raise Failed('Independent review finding must cite evidence and an actionable repair')
        findings.append(safe)
    if verdict['pass'] and any(f['severity'] in ('critical','major') for f in findings):
        raise Failed('Independent approval is inconsistent with blocking findings')
    gate_receipts=[]
    for gate in gates:
        item={'name':redact_excerpt(str(gate['name']),100).strip(),'exit_code':gate['exit_code'],
              'stdout_excerpt_sha256':gate['stdout_excerpt_sha256'],'stderr_excerpt_sha256':gate['stderr_excerpt_sha256']}
        item['receipt_sha256']=hashlib.sha256(json.dumps(item,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        gate_receipts.append(item)
    receipt={'pass':verdict['pass'],'reason':reason,'findings':findings,'review_model':redact_excerpt(str(model),100).strip(),
             'base':base,'tree':tree,'patch_sha256':hashlib.sha256(diff.encode()).hexdigest(),'gate_receipts':gate_receipts}
    if len(json.dumps(receipt,sort_keys=True,separators=(',',':')).encode())>12000: raise Failed('Independent review receipt exceeds persistence budget')
    return receipt

def check_scope(changed,allowed,protected=()):
    for p in changed:
        if any(p==a.rstrip('/') or p.startswith(a.rstrip('/')+'/') for a in protected): raise Blocked('Protected gate or configuration changed: '+p)
        if not any(p==a.rstrip('/') or p.startswith(a.rstrip('/')+'/') for a in allowed):
            raise Blocked('Out-of-scope changed path: '+p)
        if any(s in p.lower().split('/') for s in ('.env','.git','node_modules')) or Path(p).name.startswith('.env') or p.lower().endswith(('.pem','.key','.p12')):
            raise Blocked('Potential secret path: '+p)

def run_process(argv,cwd,timeout,stdin=None,on_event=None,on_spawn=None,env=None):
    """Bounded process group, output captured in temporary files; no raw log persistence."""
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        p=subprocess.Popen(argv,cwd=cwd,stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True,env=env)
        try:
            if on_spawn: on_spawn(p.pid)
            if stdin is not None:
                p.stdin.write(stdin.encode()); p.stdin.close()
            start=time.monotonic(); offset=0; carry=b''
            while True:
                # pread doesn't disturb the child process's shared output offset.
                if on_event:
                    chunk=os.pread(out.fileno(),1024*1024,offset); offset+=len(chunk); carry+=chunk
                    lines=carry.split(b'\n'); carry=lines.pop()
                    for line in lines:
                        try: event=json.loads(line)
                        except (ValueError,UnicodeError): continue
                        on_event(event)
                    if len(carry)>1024*1024: raise Failed('Oversized bridge event')
                if p.poll() is not None:
                    if not on_event or offset>=os.fstat(out.fileno()).st_size: break
                    continue
                if time.monotonic()-start>timeout: raise Failed('Process timed out: '+argv[0])
                if os.fstat(out.fileno()).st_size+os.fstat(err.fileno()).st_size>20_000_000: raise Failed('Process output limit reached')
                time.sleep(.05)
            return p.returncode,os.pread(out.fileno(),6000,0).decode(errors='replace'),os.pread(err.fileno(),6000,0).decode(errors='replace')
        finally:
            # Also terminate lingering child processes in the same group.
            try: os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError: pass
            if p.poll() is None:
                try: p.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    os.killpg(p.pid,signal.SIGKILL); p.wait()

class Controller:
    def __init__(self, config_path, bridge=None, gate_runner=None):
        self.config_path=Path(config_path).resolve(); self.cfg=json.loads(self.config_path.read_text())
        self.repo=Path(self.cfg['workspace']).expanduser().resolve(); self.root=Path(self.cfg['state_dir']).expanduser().resolve()
        if self.root==self.repo or self.repo in self.root.parents or self.repo in self.config_path.parents or self.repo in HERE.parents or HERE==self.repo:
            raise ValueError('Controller, configuration and state must be outside target repository')
        self.tasks={t['id']:t for t in self.cfg['tasks']}; self.validate()
        self.root.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.db=sqlite3.connect(self.root/'ledger.sqlite3',timeout=10); self.db.row_factory=sqlite3.Row
        self.db.executescript('''PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT);
        CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,state TEXT NOT NULL DEFAULT 'pending',attempts INTEGER NOT NULL DEFAULT 0,verification_attempts INTEGER NOT NULL DEFAULT 0,thread TEXT,base TEXT,commit_sha TEXT,checkpoint TEXT,reason TEXT DEFAULT '',updated TEXT,worktree TEXT,agent_done INTEGER NOT NULL DEFAULT 0,resume_verify INTEGER NOT NULL DEFAULT 0,active_pid INTEGER,active_start TEXT);
        CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT,task TEXT,kind TEXT,data TEXT,at TEXT);''')
        # Upgrade databases created by V0.2 without changing their task ledger.
        columns={r['name'] for r in self.db.execute('PRAGMA table_info(tasks)')}
        for name,definition in [('worktree','TEXT'),('agent_done','INTEGER NOT NULL DEFAULT 0'),('resume_verify','INTEGER NOT NULL DEFAULT 0'),('active_pid','INTEGER'),('active_start','TEXT')]:
            if name not in columns: self.db.execute(f'ALTER TABLE tasks ADD COLUMN {name} {definition}')
        old=self.db.execute("SELECT value FROM meta WHERE key='config'").fetchone()
        if old and old[0]!=digest(self.cfg): raise ValueError('Configuration changed; use a new state_dir or restore the original config')
        with self.db:
            if 'verification_attempts' not in columns:
                # Older ledgers did not distinguish implementation from review attempts.
                # Carry forward the recorded spend rather than replenish the old budget.
                self.db.execute('BEGIN IMMEDIATE')
                current_columns={row['name'] for row in self.db.execute('PRAGMA table_info(tasks)')}
                if 'verification_attempts' not in current_columns:
                    self.db.execute('ALTER TABLE tasks ADD COLUMN verification_attempts INTEGER NOT NULL DEFAULT 0')
                    self.db.execute('UPDATE tasks SET verification_attempts=attempts')
            self.db.execute("INSERT OR IGNORE INTO meta VALUES('config',?)",(digest(self.cfg),))
            for id in self.tasks: self.db.execute('INSERT OR IGNORE INTO tasks(id,updated) VALUES(?,?)',(id,now()))
        self.bridge=bridge or self.call_bridge; self.gate_runner=gate_runner or run_process
    def validate(self):
        if len(self.tasks)!=len(self.cfg['tasks']) or not self.tasks: raise ValueError('Task IDs must be unique and nonempty')
        if not self.cfg.get('branch') or self.cfg['branch'] in ('main','master'): raise ValueError('Use a non-production engineering branch')
        for key in ('max_attempts','max_turn_seconds','max_tasks_per_run'):
            if not isinstance(self.cfg.get(key),int) or self.cfg[key]<1: raise ValueError('Positive limit required: '+key)
        seen=set(); visiting=set()
        def visit(id):
            if id in visiting: raise ValueError('Dependency cycle')
            if id in seen: return
            visiting.add(id); t=self.tasks[id]
            for d in t.get('depends_on',[]): visit(d)
            visiting.remove(id); seen.add(id)
        for id,t in self.tasks.items():
            if not id or not all(c.isalnum() or c in '-_' for c in id): raise ValueError('Invalid task ID')
            if t.get('mode','implement') not in ('implement','verify'): raise ValueError('Invalid task mode: '+id)
            if not t.get('acceptance') or not t.get('gates') or (t.get('mode','implement')=='implement' and not t.get('allowed_paths')): raise ValueError('Missing acceptance, paths or gates: '+id)
            if t.get('mode')=='verify' and t.get('allowed_paths'): raise ValueError('Verification-only tasks cannot authorize changes: '+id)
            if any(not p or Path(p).is_absolute() or '..' in Path(p).parts or p=='.' for p in t.get('allowed_paths',[])): raise ValueError('Invalid path scope')
            for gate in t['gates']+t.get('preflight',[]):
                if not isinstance(gate['argv'],list) or not gate['argv'] or not all(isinstance(a,str) for a in gate['argv']) or not isinstance(gate['timeout'],int) or gate['timeout']<1: raise ValueError('Invalid gate')
            visit(id)
    def row(self,id): return dict(self.db.execute('SELECT * FROM tasks WHERE id=?',(id,)).fetchone())
    def rows(self): return [self.row(i) for i in self.tasks]
    def set(self,id,**kw):
        kw['updated']=now()
        with self.db: self.db.execute('UPDATE tasks SET '+','.join(k+'=?' for k in kw)+' WHERE id=?',(*kw.values(),id))
    def event(self,id,kind,data):
        with self.db: self.db.execute('INSERT INTO events(task,kind,data,at) VALUES(?,?,?,?)',(id,kind,json.dumps(data),now()))
    def run_gate(self,argv,cwd,timeout):
        if self.gate_runner is run_process:
            return run_process(argv,cwd,timeout,env=gate_environment())
        return self.gate_runner(argv,cwd,timeout)
    @contextlib.contextmanager
    def lock(self):
        # Same workspace lock across different controller configurations.
        if not self.repo.is_dir(): raise Blocked('Workspace does not exist')
        common=Path(git(self.repo,'rev-parse','--path-format=absolute','--git-common-dir'))
        with open(common/'engineering-controller.lock','a') as f:
            try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError: raise Blocked('Another controller owns this Git repository')
            yield
    def preflight(self):
        if git(self.repo,'rev-parse','--show-toplevel')!=str(self.repo): raise Blocked('Workspace must be Git root')
        if git(self.repo,'branch','--show-current')!=self.cfg['branch']: raise Blocked('Wrong branch; controller never switches branches automatically')
        if self.cfg.get('remote_url') and git(self.repo,'remote','get-url','origin')!=self.cfg['remote_url']: raise Blocked('Unexpected origin')
        if self.cfg.get('push'):
            if not self.cfg.get('remote_url'): raise Blocked('Explicit remote_url required for push')
            git(self.repo,'fetch','origin',self.cfg['branch'])
            if head(self.repo)!=git(self.repo,'rev-parse','FETCH_HEAD'):
                raise Blocked('Local and remote differ; operator must reconcile before execution')
    def eligible(self):
        rows={r['id']:r for r in self.rows()}
        return [i for i,t in self.tasks.items() if rows[i]['state']=='pending' and all(rows[d]['state']=='accepted' for d in t.get('depends_on',[]))]
    def call_bridge(self,req,on_event):
        def spawned(pid):
            start=subprocess.run(['ps','-o','lstart=','-p',str(pid)],capture_output=True,text=True,timeout=5).stdout.strip()
            self.set(req['task_id'],active_pid=pid,active_start=start)
        try:
            rc,_,_=run_process(['node',str(HERE/'bridge.mjs')],HERE,req.get('timeout',self.cfg['max_turn_seconds']),json.dumps(req),on_event,spawned)
        finally:
            self.set(req['task_id'],active_pid=None,active_start=None)
        if rc: raise Failed('SDK/API bridge failed; check local credentials, SDK installation and connectivity')
    def run(self):
        if any(t.get('mode','implement')=='implement' for t in self.tasks.values()) and not self.cfg.get('review_model'): raise Blocked('Independent review model required')
        with self.lock():
            self.preflight()
            for r in self.rows():
                if r['state'] in ('running','verifying','committing'):
                    self.recover_interrupted(r)
            for _ in range(self.cfg['max_tasks_per_run']):
                resumable=[r for r in self.rows() if r['state']=='retryable']
                if resumable:
                    r=resumable[0]
                    work=Path(r['worktree']) if r['worktree'] else None
                    if head(self.repo)!=r['base'] or status(self.repo) or not work or not work.is_dir() or head(work)!=r['base'] or fingerprint(work)!=r['checkpoint']:
                        self.set(r['id'],state='blocked',reason='Workspace changed since controller checkpoint'); break
                    self.execute(r['id'])
                else:
                    if status(self.repo): raise Blocked('Workspace is dirty; preserve/reconcile changes before execution')
                    ids=self.eligible()
                    if not ids: break
                    self.execute(ids[0])
                if any(r['state'] in ('failed','blocked') for r in self.rows()) and status(self.repo): break
            return self.rows()
    def recover_interrupted(self,r):
        """Recover only in the task's private worktree; never repair the operator checkout."""
        id=r['id']; work=Path(r['worktree']).resolve() if r['worktree'] else None
        try:
            self.stop_orphan(r)
            if status(self.repo): raise Blocked('Operator checkout is dirty; preserve and reconcile it before recovery')
            if not work or not work.is_dir():
                self.set(id,state='pending',reason='Recovered before worktree creation; task will restart')
                return
            if self.root not in work.parents: raise Blocked('Interrupted worktree is outside controller state directory')
            if r['state']=='committing':
                self.recover_commit(r,work)
                return
            if head(work)!=r['base']: raise Blocked('Interrupted worktree HEAD changed; manual reconciliation required')
            changed=paths(work); check_scope(changed,self.tasks[id]['allowed_paths'],self.tasks[id].get('protected_paths',[]))
            checkpoint=fingerprint(work)
            resume_verify=int(r['state']=='verifying' and bool(r['agent_done']))
            self.set(id,state='retryable',checkpoint=checkpoint,resume_verify=resume_verify,active_pid=None,active_start=None,reason='Recovered interrupted execution in isolated worktree')
            self.event(id,'recovered',{'worktree':str(work),'checkpoint':checkpoint,'resume_verification':bool(resume_verify)})
        except Exception as e:
            reason=str(e) if isinstance(e,(Blocked,Failed)) else type(e).__name__
            self.set(id,state='blocked',reason='Interrupted task needs reconciliation: '+reason,active_pid=None,active_start=None)
    def recover_commit(self,r,work):
        """Finish only a commit whose exact tree and diff were independently approved."""
        id=r['id']; base=r['base']
        approved=self.db.execute("SELECT data FROM events WHERE task=? AND kind='review' ORDER BY seq DESC LIMIT 1",(id,)).fetchone()
        if not approved: raise Blocked('Interrupted commit has no persisted independent review receipt')
        review=json.loads(approved['data'])
        if review.get('pass') is not True or review.get('base')!=base or not review.get('patch_sha256') or not review.get('tree'):
            raise Blocked('Interrupted commit review receipt is incomplete')
        work_head=head(work)
        if work_head==base:
            diff=patch(work)
            if not diff or hashlib.sha256(diff.encode()).hexdigest()!=review['patch_sha256'] or git(work,'write-tree')!=review['tree']:
                raise Blocked('Interrupted staged patch differs from its independent review receipt')
            git(work,'commit','-m',f'engineering({id}): {self.tasks[id]["title"][:90]}')
            work_head=head(work)
        else:
            if git(work,'rev-parse','HEAD^')!=base or git(work,'rev-parse','HEAD^{tree}')!=review['tree']:
                raise Blocked('Interrupted commit does not match the reviewed base and tree')
            diff=git(work,'diff','--binary',base,work_head)
            if hashlib.sha256(diff.encode()).hexdigest()!=review['patch_sha256']:
                raise Blocked('Interrupted commit diff differs from its independent review receipt')
        main_head=head(self.repo)
        if main_head==base:
            git(self.repo,'merge','--ff-only',work_head)
        elif main_head!=work_head:
            raise Blocked('Operator branch advanced during interrupted commit recovery')
        if head(self.repo)!=work_head or git(self.repo,'rev-parse','HEAD^{tree}')!=review['tree'] or git(self.repo,'rev-parse','HEAD^')!=base or status(self.repo):
            raise Blocked('Recovered commit does not match the reviewed checkpoint')
        if self.cfg.get('push'): git(self.repo,'push','origin',f'HEAD:refs/heads/{self.cfg["branch"]}')
        self.set(id,state='accepted',commit_sha=work_head,reason='Recovered verified commit after controller interruption',active_pid=None,active_start=None)
        self.event(id,'recovered_commit',{'sha':work_head,'patch_sha256':review['patch_sha256']})
        git(self.repo,'worktree','remove','--force',str(work))
        self.set(id,worktree=None,checkpoint=None)
    def stop_orphan(self,r):
        """Stop only the exact bridge process recorded by this task; reject PID reuse."""
        pid=r.get('active_pid')
        if not pid: return
        try:
            start=subprocess.run(['ps','-o','lstart=','-p',str(pid)],capture_output=True,text=True,timeout=5).stdout.strip()
            if not start: return
            if start!=r.get('active_start'): raise Blocked('Recorded bridge PID was reused; inspect process state')
            cmd=subprocess.run(['ps','-o','command=','-p',str(pid)],capture_output=True,text=True,timeout=5).stdout
            if 'bridge.mjs' not in cmd or os.getpgid(pid)!=pid: raise Blocked('Recorded process identity no longer matches the Codex bridge')
            os.killpg(pid,signal.SIGTERM)
            deadline=time.monotonic()+2
            while time.monotonic()<deadline:
                if not subprocess.run(['ps','-p',str(pid)],capture_output=True).returncode: time.sleep(.05)
                else: break
            if subprocess.run(['ps','-p',str(pid)],capture_output=True).returncode==0: os.killpg(pid,signal.SIGKILL)
        except ProcessLookupError: return
        except PermissionError: raise Blocked('Cannot safely stop interrupted Codex bridge')
    def execute(self,id):
        t=self.tasks[id]; r=self.row(id); base=r['base'] if r['state']=='retryable' and r['base'] else head(self.repo)
        resume_verify=bool(r['resume_verify'])
        if r['verification_attempts']>=self.cfg['max_attempts']:
            self.set(id,state='failed',resume_verify=0,reason='Independent review attempt budget exhausted')
            return
        if r['attempts']>=self.cfg['max_attempts'] and not resume_verify:
            self.set(id,state='blocked',reason='Attempt budget exhausted');return
        # Reuse same thread within this task only. Base revisions may differ after operator reconciliation.
        # Fail before spending model resources if operator-owned prerequisites are missing.
        for file in t.get('required_files',[]):
            if not Path(file).expanduser().is_file():
                self.set(id,state='blocked',reason='Required operator file is missing: '+file); return
        for gate in t.get('preflight',[]):
            try:
                rc,_,_=self.run_gate(gate['argv'],self.repo,gate['timeout'])
                self.event(id,'preflight',{'name':gate['name'],'exit_code':rc})
                if rc: raise Blocked('Prerequisite failed: '+gate['name'])
            except Exception:
                self.set(id,state='blocked',reason='Prerequisite failed: '+gate['name']); return
        if head(self.repo)!=base or status(self.repo):
            self.set(id,state='blocked',reason='Prerequisite changed workspace'); return
        if t.get('mode')=='verify':
            self.verify_only(t,base)
            return
        work=Path(r['worktree']).resolve() if r['worktree'] else (self.root/'worktrees'/id)
        if r['state']=='retryable':
            if not work.is_dir() or head(work)!=base or fingerprint(work)!=r['checkpoint']:
                self.set(id,state='blocked',reason='Isolated checkpoint changed since controller recovery'); return
        else:
            work.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            if work.exists(): self.set(id,state='blocked',reason='Unexpected task worktree already exists'); return
            try: git(self.repo,'worktree','add','--detach',str(work),base)
            except Exception: self.set(id,state='blocked',reason='Could not create isolated task worktree'); return
        self.set(id,state='running',attempts=r['attempts']+(0 if resume_verify else 1),base=base,worktree=str(work),agent_done=int(resume_verify),resume_verify=0,active_pid=None,active_start=None,reason='')
        completed=False; verdict=None; phase='agent'; review_error_recorded=False; review_meta={}
        review_events=0; review_call_completed=False
        def agent_event(e):
            nonlocal completed
            if e.get('type')=='thread': self.set(id,thread=e['id'])
            elif e.get('type')=='usage': self.event(id,'usage',e.get('usage',{}))
            elif e.get('type')=='done': completed=True
        def review_event(e):
            nonlocal verdict,review_error_recorded,review_events
            if e.get('type')!='review': return
            review_events+=1
            if review_events>1:
                self.event(id,'review_error',{'status':'duplicate_verdict','reason':'Independent reviewer returned multiple verdicts',**review_meta['identity']})
                review_error_recorded=True
                verdict=None
                return
            try:
                verdict=review_receipt(e,review_meta['base'],review_meta['tree'],review_meta['diff'],review_meta['model'],review_meta['gates'])
            except Exception as error:
                raw=json.dumps(e,sort_keys=True,default=str)
                diagnostic={'status':'invalid_verdict','reason':redact_excerpt(str(error),500),
                    'response_sha256':hashlib.sha256(raw.encode()).hexdigest(),**review_meta['identity']}
                if e.get('pass') is False and isinstance(e.get('reason'),str):
                    diagnostic['reported_rejection_reason']=redact_excerpt(e['reason'],500).replace('\x00','').strip()
                self.event(id,'review_error',diagnostic)
                review_error_recorded=True; verdict=None
        try:
            prompt='Implement exactly this bounded engineering task in the current checkout. Do not commit, push, deploy, change branches, edit controller state, weaken gates, expose credentials, or bypass approvals. Preserve unrelated work. Implement actual functionality, run relevant tests. Stop with explicit blockers. Task data: '+json.dumps(t)+'\nPrevious checkpoint: '+json.dumps({k:r[k] for k in ('reason','base','commit_sha')})
            if not resume_verify:
                self.bridge({'mode':'agent','cwd':str(work),'thread':r['thread'],'model':self.cfg.get('agent_model'),'prompt':prompt,'timeout':self.cfg['max_turn_seconds'],'task_id':id},agent_event)
                if not completed: raise Failed('No completed SDK turn receipt')
                self.set(id,agent_done=1)
            else:
                self.set(id,agent_done=1)
            if head(work)!=base or head(self.repo)!=base or git(self.repo,'branch','--show-current')!=self.cfg['branch']: raise Blocked('Agent changed a protected HEAD or branch')
            changed=paths(work)
            if not changed: raise Failed('No implementation changes')
            check_scope(changed,t['allowed_paths'],t.get('protected_paths',[]))
            # Tests are operator-owned commands, not agent claims. No shell interpolation.
            self.set(id,state='verifying',checkpoint=fingerprint(work)); receipts=[]; review_receipts=[]; pre_gate=fingerprint(work); phase='gates'
            for gate in t['gates']:
                cwd=(work/gate.get('cwd','.')).resolve()
                if cwd!=work and work not in cwd.parents: raise Blocked('Gate cwd outside task worktree')
                start=time.monotonic(); rc,out,err=self.run_gate(gate['argv'],cwd,gate['timeout'])
                receipt={'name':gate['name'],'exit_code':rc,'seconds':round(time.monotonic()-start,3),'stdout_excerpt_sha256':hashlib.sha256(out.encode()).hexdigest(),'stderr_excerpt_sha256':hashlib.sha256(err.encode()).hexdigest()}
                receipts.append(receipt); review_receipts.append({**receipt,'stdout_excerpt':redact_excerpt(out),'stderr_excerpt':redact_excerpt(err)}); self.event(id,'gate',receipt)
                if rc: raise Failed('Acceptance gate failed: '+gate['name'])
            if head(work)!=base or head(self.repo)!=base or fingerprint(work)!=pre_gate: raise Blocked('Workspace changed during verification')
            changed=paths(work); check_scope(changed,t['allowed_paths'],t.get('protected_paths',[]))
            if not changed: raise Failed('No changes after tests')
            git(work,'add','--',*changed)
            diff=patch(work)
            if not diff: raise Failed('Empty staged patch')
            if 'GIT binary patch' in diff: raise Blocked('Binary patch requires manual review')
            import re
            if re.search(r'-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b',diff): raise Blocked('Potential credential in patch')
            evidence={'task':t,'patch':diff,'gates':review_receipts}
            if len(json.dumps(evidence).encode())>self.cfg.get('max_review_bytes',90000): raise Blocked('Review evidence exceeds budget; split task or reduce gate output')
            # Only bounded, redacted operator-owned test output is sent; raw logs are never persisted.
            phase='review'
            tree=git(work,'write-tree'); patch_sha256=hashlib.sha256(diff.encode()).hexdigest()
            gate_receipt_hashes=[]
            for gate in receipts:
                item={'name':redact_excerpt(str(gate['name']),100).strip(),'exit_code':gate['exit_code'],
                      'stdout_excerpt_sha256':gate['stdout_excerpt_sha256'],'stderr_excerpt_sha256':gate['stderr_excerpt_sha256']}
                gate_receipt_hashes.append({'name':item['name'],'receipt_sha256':hashlib.sha256(json.dumps(item,sort_keys=True,separators=(',',':')).encode()).hexdigest()})
            review_meta={'base':base,'tree':tree,'diff':diff,'model':self.cfg['review_model'],'gates':receipts,
                         'identity':{'base':base,'tree':tree,'patch_sha256':patch_sha256,'review_model':self.cfg['review_model'],
                                     'gate_receipt_sha256':gate_receipt_hashes}}
            # Persist the charge before contacting the provider, including calls
            # that time out or are interrupted before producing a verdict.
            self.set(id,verification_attempts=r['verification_attempts']+1)
            self.bridge({'mode':'review','task_id':id,'model':self.cfg['review_model'],'evidence':evidence,'timeout':self.cfg['max_turn_seconds'],'timeout_ms':self.cfg['max_turn_seconds']*1000},review_event)
            review_call_completed=True
            if not verdict:
                if not review_error_recorded:
                    self.event(id,'review_error',{'status':'missing_verdict','reason':'Independent reviewer returned no valid verdict',**review_meta['identity']})
                    review_error_recorded=True
                raise Failed('Independent review did not return a valid verdict')
            self.event(id,'review',verdict)
            if verdict.get('pass') is not True: raise Failed('Independent review did not approve')
            if patch(work)!=diff or git(work,'diff','--name-only') or head(work)!=base or head(self.repo)!=base or status(self.repo) or set(paths(work))!=set(changed): raise Blocked('Workspace changed after review')
            self.set(id,state='committing')
            git(work,'commit','-m',f'engineering({id}): {t["title"][:90]}')
            work_sha=head(work)
            if git(work,'rev-parse','HEAD^{tree}')!=tree or git(work,'rev-parse','HEAD^')!=base or head(self.repo)!=base or status(self.repo): raise Blocked('Commit differs from verified checkpoint')
            git(self.repo,'merge','--ff-only',work_sha)
            sha=head(self.repo); self.set(id,commit_sha=sha)
            if sha!=work_sha or git(self.repo,'rev-parse','HEAD^{tree}')!=tree or git(self.repo,'rev-parse','HEAD^')!=base or status(self.repo): raise Blocked('Integrated commit differs from verified checkpoint')
            if self.cfg.get('push'): git(self.repo,'push','origin',f'HEAD:refs/heads/{self.cfg["branch"]}')
            self.set(id,state='accepted',reason='Required commands and independent review passed')
            self.event(id,'accepted',{'sha':sha,'pushed':bool(self.cfg.get('push'))})
            git(self.repo,'worktree','remove','--force',str(work)); self.set(id,worktree=None,checkpoint=None,active_pid=None,active_start=None)
        except Exception as e:
            reason=str(e) if isinstance(e,(Blocked,Failed)) else type(e).__name__
            if phase=='review' and not review_error_recorded and not review_call_completed and review_meta:
                try:self.event(id,'review_error',{'status':'review_call_failed','reason':redact_excerpt(reason,500),**review_meta['identity']})
                except Exception:pass
            state='blocked' if isinstance(e,Blocked) else 'failed'; checkpoint=None
            current=self.row(id)
            review_budget_left=current['verification_attempts']<self.cfg['max_attempts']
            retry_verification=phase=='review' and (not review_call_completed or verdict is None)
            implementation_budget_left=current['attempts']<self.cfg['max_attempts']
            if isinstance(e,Failed) and not current['commit_sha'] and review_budget_left and (retry_verification or implementation_budget_left):
                try:
                    if head(self.repo)==base and head(work)==base and git(self.repo,'branch','--show-current')==self.cfg['branch']:
                        check_scope(paths(work),t['allowed_paths'],t.get('protected_paths',[])); checkpoint=fingerprint(work); state='retryable'
                except Exception: pass
            resume_after_error=int(state=='retryable' and retry_verification)
            self.set(id,state=state,reason=reason,checkpoint=checkpoint,resume_verify=resume_after_error,active_pid=None,active_start=None)
            self.event(id,'stop',{'reason':reason})
    def verify_only(self,t,base):
        """Operator-defined evidence gates for an unchanged revision; never call agent or commit."""
        id=t['id']
        try:
            if status(self.repo): raise Blocked('Verification requires clean workspace')
            for dep in t.get('depends_on',[]):
                previous=self.row(dep)
                if self.tasks[dep].get('mode')=='verify' and previous['base']!=base: raise Blocked('Verification dependency belongs to an older revision; use a fresh verification state')
            self.set(id,state='verifying',attempts=self.row(id)['attempts']+1)
            for gate in t['gates']:
                cwd=(self.repo/gate.get('cwd','.')).resolve()
                if cwd!=self.repo and self.repo not in cwd.parents: raise Blocked('Gate cwd outside repo')
                rc,out,err=self.run_gate(gate['argv'],cwd,gate['timeout'])
                self.event(id,'gate',{'name':gate['name'],'exit_code':rc,'stdout_excerpt_sha256':hashlib.sha256(out.encode()).hexdigest(),'stderr_excerpt_sha256':hashlib.sha256(err.encode()).hexdigest()})
                if head(self.repo)!=base or status(self.repo) or git(self.repo,'branch','--show-current')!=self.cfg['branch']: raise Blocked('Verification changed workspace')
                if rc: raise Failed('Acceptance gate failed: '+gate['name'])
            self.set(id,state='accepted',base=base,reason='Verification-only gates passed at existing HEAD; no new commit or AI review')
            self.event(id,'verified_existing',{'sha':base,'pushed':False})
        except Exception as e:
            self.set(id,state='blocked' if isinstance(e,Blocked) else 'failed',reason=str(e) if isinstance(e,(Blocked,Failed)) else type(e).__name__)
            self.event(id,'stop',{'reason':self.row(id)['reason']})
    def retry(self,id,reimplement=False):
        with self.lock():
            r=self.row(id)
            if r['state'] not in ('failed','blocked'): raise Blocked('Only failed/blocked tasks may be retried')
            if r['commit_sha']: raise Blocked('Commit already exists; reconcile checkpoint manually')
            if r['verification_attempts']>=self.cfg['max_attempts']: raise Blocked('Independent review attempt budget exhausted')
            if status(self.repo): raise Blocked('Preserve/reconcile operator checkout changes before retry')
            work=Path(r['worktree']) if r['worktree'] else None
            if work and work.exists():
                if head(self.repo)!=r['base'] or head(work)!=r['base']:
                    raise Blocked('Failed checkpoint changed; inspect and reconcile manually')
                check_scope(paths(work),self.tasks[id]['allowed_paths'],self.tasks[id].get('protected_paths',[]))
                resume_verify=int(bool(r['agent_done']) and not reimplement)
                if r['attempts']>=self.cfg['max_attempts'] and not resume_verify: raise Blocked('Attempt budget exhausted')
                reason='Operator requested verification retry' if resume_verify else 'Operator requested implementation retry'
                self.set(id,state='retryable',checkpoint=fingerprint(work),resume_verify=resume_verify,reason=reason)
            else:
                if r['attempts']>=self.cfg['max_attempts']: raise Blocked('Attempt budget exhausted')
                self.set(id,state='pending',resume_verify=0)
    def dashboard(self,dest):
        rows=self.rows(); n=sum(r['state']=='accepted' for r in rows)
        e=html.escape
        body=''.join('<tr>'+''.join('<td>'+e(str(x or ''))+'</td>' for x in (r['id'],self.tasks[r['id']]['title'],r['state'],r['attempts'],r['commit_sha'],r['reason']))+'</tr>' for r in rows)
        Path(dest).write_text(f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Engineering execution</title><style>body{{font:15px system-ui;max-width:1100px;margin:48px auto;padding:0 20px;color:#202b3b;background:#f5f7fa}}h1{{font-size:28px}}table{{border-collapse:collapse;width:100%;background:white}}td,th{{text-align:left;padding:12px;border-bottom:1px solid #ddd;overflow-wrap:anywhere}}progress{{width:100%;height:22px}}</style><h1>Engineering execution</h1><p>{n} of {len(rows)} tasks accepted · {e(now())}</p><progress max="{len(rows)}" value="{n}"></progress><table><thead><tr><th>Task</th><th>Title</th><th>State</th><th>Attempts</th><th>Commit</th><th>Reason</th></tr></thead><tbody>{body}</tbody></table><p>Acceptance reflects configured gates, not complete product maturity.</p></html>''')

def main():
    p=argparse.ArgumentParser();p.add_argument('--config'); sub=p.add_subparsers(dest='cmd',required=True)
    sub.add_parser('status'); sub.add_parser('events'); run=sub.add_parser('run');run.add_argument('--execute',action='store_true',help='Authorize agent changes and sending staged patch to reviewer')
    retry=sub.add_parser('retry');retry.add_argument('task');retry.add_argument('--reimplement',action='store_true',help='Use a remaining bounded agent attempt instead of resuming verification');dash=sub.add_parser('dashboard');dash.add_argument('output');launch=sub.add_parser('launchd-template');launch.add_argument('output')
    sub.add_parser('check-openai',help='Verify OpenAI API authentication without displaying credentials')
    a=p.parse_args()
    if a.cmd=='check-openai':
        try:
            code=check_openai_connectivity()
            print(f'OpenAI API responded with HTTP {code}; authentication '+('passed' if code==200 else 'did not pass'))
            return 0 if code==200 else 2
        except (Blocked,Failed) as e:
            print(str(e),file=sys.stderr);return 2
    if not a.config: p.error('--config is required for this command')
    c=Controller(a.config)
    try:
        if a.cmd=='status': print(json.dumps(c.rows(),indent=2))
        elif a.cmd=='events': print(json.dumps([dict(r) for r in c.db.execute('SELECT * FROM events ORDER BY seq')],indent=2))
        elif a.cmd=='run':
            if not a.execute: print(json.dumps({'eligible':c.eligible(),'note':'Dry run; no agent execution'},indent=2));return
            if any(t.get('mode','implement')=='implement' and c.row(i)['state']!='accepted' for i,t in c.tasks.items()):
                if not load_reviewer_key(): raise Blocked('Reviewer requires OPENAI_API_KEY in the local environment or controller .env.local')
                rc,_,_=run_process(['node','--input-type=module','-e',"import.meta.resolve('@openai/codex-sdk'); import.meta.resolve('openai');"],HERE,15)
                if rc: raise Blocked('Install Codex SDK and OpenAI SDK locally first')
            rows=c.run(); print(json.dumps(rows,indent=2)); return 2 if any(r['state'] in ('blocked','failed') for r in rows) else 0
        elif a.cmd=='retry': c.retry(a.task,a.reimplement)
        elif a.cmd=='dashboard': c.dashboard(a.output)
        elif a.cmd=='launchd-template':
            import shutil
            node=shutil.which('node')
            if not node: raise Blocked('Node not installed')
            path=str(Path(node).parent)+':/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin'
            data={'Label':'local.engineering-controller','ProgramArguments':[sys.executable,str(Path(__file__).resolve()),'--config',str(c.config_path),'run','--execute'],'WorkingDirectory':str(HERE),'StartInterval':900,'RunAtLoad':False,'EnvironmentVariables':{'PATH':path},'StandardOutPath':str(c.root/'launchd.out'),'StandardErrorPath':str(c.root/'launchd.err')}
            with open(a.output,'wb') as f: plistlib.dump(data,f)
    except (Blocked,Failed) as e: print(str(e),file=sys.stderr);return 2
    finally:
        if a.cmd=='run' and a.execute: c.dashboard(c.root/'dashboard.html')
        c.db.close()
    return 0
if __name__=='__main__': sys.exit(main())
