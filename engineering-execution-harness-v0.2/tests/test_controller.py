import hashlib, json, os, signal, tempfile, time, unittest, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from controller import Controller, Blocked, git, head, patch, review_receipt, run_process, Failed

class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.repo=self.root/'repo'; self.repo.mkdir()
        git(self.repo,'init','-b','develop'); git(self.repo,'config','user.email','test@example.invalid');git(self.repo,'config','user.name','Fixture')
        (self.repo/'app').mkdir(); (self.repo/'app'/'a.txt').write_text('start')
        git(self.repo,'add','.');git(self.repo,'commit','-m','baseline');self.base=head(self.repo)
        self.config=self.root/'config.json'; self.calls=[]
        self.cfg={'workspace':str(self.repo),'state_dir':str(self.root/'state'),'branch':'develop','review_model':'fixture-review','max_attempts':3,'max_turn_seconds':10,'max_tasks_per_run':4,'tasks':[{ 'id':id,'title':id,'acceptance':['fixture criterion'],'allowed_paths':['app'],'depends_on':deps,'gates':[{'name':'test','argv':[sys.executable,'-c','assert True'],'timeout':5}]} for id,deps in [('A',[]),('B',['A'])]]}
    def create(self,bridge=None,gate=None):
        self.config.write_text(json.dumps(self.cfg)); c=Controller(self.config,bridge or self.agent,gate);self.addCleanup(c.db.close);return c
    def agent(self,req,emit):
        self.calls.append(req['mode'])
        if req['mode']=='agent':
            (Path(req['cwd'])/'app'/'a.txt').write_text(str(len(self.calls)));emit({'type':'thread','id':'fixture-session'});emit({'type':'done'})
        else: emit({'type':'review','pass':True,'reason':'fixture','findings':[]})
    def test_dependency_order_commits_and_resume(self):
        c=self.create(); self.assertEqual(c.eligible(),['A']); rows=c.run();self.assertEqual([r['state'] for r in rows],['accepted','accepted']);self.assertEqual(self.calls,['agent','review','agent','review']);self.assertNotEqual(head(self.repo),self.base)
        d=self.create();self.assertEqual(d.eligible(),[]);d.run();self.assertEqual(len(self.calls),4)
    def test_failed_gate_retries_same_task_thread(self):
        count=[0]; threads=[]
        def agent(req,emit):
            if req['mode']=='agent': threads.append(req['thread'])
            self.agent(req,emit)
        def gate(*args): count[0]+=1;return (1 if count[0]==1 else 0,'','')
        c=self.create(agent,gate);r=c.run();self.assertEqual(r[0]['state'],'accepted');self.assertEqual(r[0]['attempts'],2);self.assertEqual(threads[:2],[None,'fixture-session'])
    def test_review_failure_no_commit(self):
        def agent(req,emit):
            if req['mode']=='review':
                emit({'type':'review','pass':False,'reason':'Required behavior is incomplete.','findings':[{'severity':'major','path':'app/a.txt','line':1,'evidence':'The required behavior is absent.','action':'Implement the missing behavior and rerun the bounded gates.'}]})
            else:self.agent(req,emit)
        c=self.create(agent);r=c.run();self.assertEqual(r[0]['state'],'failed');self.assertEqual(r[0]['attempts'],3);self.assertEqual(r[1]['state'],'pending');self.assertEqual(head(self.repo),self.base)
        reviews=[json.loads(e['data']) for e in c.db.execute("SELECT data FROM events WHERE task='A' AND kind='review' ORDER BY rowid")]
        self.assertEqual(len(reviews),3);self.assertFalse(reviews[-1]['pass']);self.assertEqual(reviews[-1]['reason'],'Required behavior is incomplete.')
        self.assertEqual(reviews[-1]['findings'][0]['evidence'],'The required behavior is absent.')
        self.assertEqual(reviews[-1]['findings'][0]['action'],'Implement the missing behavior and rerun the bounded gates.')
        self.assertEqual(reviews[-1]['base'],self.base);self.assertTrue(reviews[-1]['tree']);self.assertEqual(reviews[-1]['review_model'],'fixture-review')
        self.assertTrue(reviews[-1]['gate_receipts'])
    def test_rejection_without_actionable_finding_fails_closed(self):
        self.cfg['max_tasks_per_run']=1
        def agent(req,emit):
            if req['mode']=='review': emit({'type':'review','pass':False,'reason':'Rejected: findings missing.'})
            else:self.agent(req,emit)
        c=self.create(agent);rows=c.run();self.assertEqual(rows[0]['state'],'retryable');self.assertEqual(rows[0]['attempts'],1);self.assertIsNone(rows[0]['commit_sha']);self.assertEqual(head(self.repo),self.base)
        self.assertIsNone(c.db.execute("SELECT data FROM events WHERE task='A' AND kind='review'").fetchone())
        diagnostic=json.loads(c.db.execute("SELECT data FROM events WHERE task='A' AND kind='review_error'").fetchone()['data'])
        self.assertEqual(diagnostic['status'],'invalid_verdict')
        self.assertEqual(diagnostic['reported_rejection_reason'],'Rejected: findings missing.')
    def test_review_receipt_redacts_across_text_limits(self):
        marker='sk-proj-'+'z'*30
        verdict={'pass':False,'reason':'a'*1181+' '+marker,'findings':[
            {'severity':'major','path':'app/a.txt','line':1,'evidence':'b'*331+' '+marker,'action':'Repair the implementation.'}
        ]}
        receipt=review_receipt(verdict,'base','tree','patch','fixture',[])
        self.assertNotIn('sk-proj-',json.dumps(receipt))
        self.assertIn('[REDACTED_SECRET]',receipt['reason'])
        self.assertIn('[REDACTED_SECRET]',receipt['findings'][0]['evidence'])
        self.assertLessEqual(len(receipt['reason']),1200)
        self.assertLessEqual(len(receipt['findings'][0]['evidence']),350)
    def test_multiple_review_verdicts_cannot_authorize_commit(self):
        self.cfg['max_attempts']=1
        self.cfg['tasks']=self.cfg['tasks'][:1]
        def bridge(req,emit):
            self.agent(req,emit)
            if req['mode']=='review':
                emit({'type':'review','pass':True,'reason':'Unexpected second verdict','findings':[]})
        controller=self.create(bridge)
        row=controller.run()[0]
        self.assertEqual(row['state'],'failed')
        self.assertEqual(row['verification_attempts'],1)
        self.assertIsNone(row['commit_sha'])
        self.assertEqual(head(self.repo),self.base)
        data=controller.db.execute("SELECT data FROM events WHERE kind='review_error'").fetchone()['data']
        self.assertEqual(json.loads(data)['status'],'duplicate_verdict')
        self.assertIsNone(controller.db.execute("SELECT data FROM events WHERE kind='review'").fetchone())
    def test_migrating_ledger_preserves_spent_review_budget(self):
        self.cfg['max_attempts']=1
        self.cfg['tasks']=self.cfg['tasks'][:1]
        controller=self.create()
        controller.set('A',state='failed',attempts=1,base=self.base)
        controller.db.execute('ALTER TABLE tasks DROP COLUMN verification_attempts')
        reopened=self.create()
        self.assertEqual(reopened.row('A')['verification_attempts'],1)
        with self.assertRaisesRegex(Blocked,'review attempt budget exhausted'):
            reopened.retry('A')
        self.assertEqual(self.calls,[])
    def test_dirty_workspace_never_runs_agent(self):
        c=self.create();(self.repo/'app'/'a.txt').write_text('user work');self.assertRaises(Blocked,c.run);self.assertEqual(self.calls,[])
    def test_out_of_scope_blocked(self):
        def agent(req,emit):
            self.agent(req,emit);(Path(req['cwd'])/'unrelated.txt').write_text('bad')
        c=self.create(agent);r=c.run();self.assertEqual(r[0]['state'],'blocked');self.assertEqual(head(self.repo),self.base)
    def test_interrupted_before_worktree_restarts_from_clean_checkout(self):
        c=self.create();c.set('A',state='running');rows=c.run();self.assertEqual(rows[0]['state'],'accepted');self.assertEqual(self.calls[:2],['agent','review'])
    def test_interrupted_agent_resumes_same_thread_in_isolated_worktree(self):
        c=self.create();work=self.root/'state'/'worktrees'/'A';work.parent.mkdir(parents=True)
        git(self.repo,'worktree','add','--detach',str(work),self.base);(work/'app'/'a.txt').write_text('partial')
        c.set('A',state='running',attempts=1,thread='saved-thread',base=self.base,worktree=str(work))
        d=self.create();rows=d.run();self.assertEqual(rows[0]['state'],'accepted');self.assertEqual(self.calls[0],'agent')
        self.assertEqual(d.row('A')['thread'],'fixture-session')
        self.assertTrue(any(json.loads(e['data']).get('checkpoint') for e in d.db.execute("SELECT * FROM events WHERE task='A' AND kind='recovered'")))
    def test_interrupted_verification_resumes_without_reimplementing(self):
        c=self.create();work=self.root/'state'/'worktrees'/'A';work.parent.mkdir(parents=True)
        git(self.repo,'worktree','add','--detach',str(work),self.base);(work/'app'/'a.txt').write_text('verified candidate')
        c.set('A',state='verifying',attempts=1,thread='saved-thread',base=self.base,worktree=str(work),agent_done=1)
        d=self.create();rows=d.run();self.assertEqual(rows[0]['state'],'accepted');self.assertEqual(rows[1]['state'],'accepted');self.assertEqual(self.calls,['review','agent','review'])
    def test_interrupted_commit_integrates_only_reviewed_tree(self):
        c=self.create();work=self.root/'state'/'worktrees'/'A';work.parent.mkdir(parents=True)
        git(self.repo,'worktree','add','--detach',str(work),self.base);(work/'app'/'a.txt').write_text('reviewed change')
        git(work,'add','--','app/a.txt');diff=patch(work);tree=git(work,'write-tree')
        c.set('A',state='committing',attempts=1,base=self.base,worktree=str(work))
        c.event('A','review',{'pass':True,'base':self.base,'tree':tree,'patch_sha256':hashlib.sha256(diff.encode()).hexdigest()})
        d=self.create();rows=d.run();self.assertEqual(rows[0]['state'],'accepted');self.assertEqual(rows[1]['state'],'accepted')
        recovery=json.loads(d.db.execute("SELECT data FROM events WHERE task='A' AND kind='recovered_commit'").fetchone()['data'])
        self.assertEqual(rows[0]['commit_sha'],recovery['sha']);self.assertIn(recovery['sha'],git(self.repo,'rev-list','HEAD').splitlines())
    def test_review_gets_bounded_gate_output_but_ledger_keeps_only_digests(self):
        self.cfg['tasks']=self.cfg['tasks'][:1];seen=[]
        def bridge(req,emit):
            if req['mode']=='agent': self.agent(req,emit)
            else:
                seen.extend(req['evidence']['gates']);emit({'type':'review','pass':True,'reason':'Evidence sufficient','findings':[]})
        c=self.create(bridge,lambda *args:(0,'Ran 1 tests in 0.01s\nOK\n','test_slugify ... ok\n'))
        self.assertEqual(c.run()[0]['state'],'accepted')
        self.assertIn('Ran 1 tests',seen[0]['stdout_excerpt'])
        ledger=json.loads(c.db.execute("SELECT data FROM events WHERE task='A' AND kind='gate'").fetchone()['data'])
        self.assertNotIn('Ran 1 tests',json.dumps(ledger));self.assertIn('stdout_excerpt_sha256',ledger)
    def test_controller_process_termination_recovers_on_restart(self):
        self.cfg['max_tasks_per_run']=1;self.config.write_text(json.dumps(self.cfg))
        marker=self.root/'agent-started'; module_dir=Path(__file__).resolve().parents[1]
        script='''
import json, os, sys, time
from pathlib import Path
from controller import Controller
config, marker = sys.argv[1:3]
recover = os.environ.get('RECOVER') == '1'
def bridge(req, emit):
    if req['mode'] == 'agent':
        (Path(req['cwd'])/'app'/'a.txt').write_text('complete' if recover else 'partial')
        emit({'type':'thread','id':'process-session'})
        if not recover:
            Path(marker).write_text('started')
            time.sleep(60)
        emit({'type':'done'})
    else:
        emit({'type':'review','pass':True,'reason':'test fixture','findings':[]})
controller=Controller(config,bridge=bridge)
controller.run()
'''
        env=os.environ.copy();env['PYTHONPATH']=str(module_dir);env.pop('RECOVER',None)
        proc=subprocess.Popen([sys.executable,'-c',script,str(self.config),str(marker)],cwd=module_dir,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            deadline=time.monotonic()+15
            while time.monotonic()<deadline and not marker.exists() and proc.poll() is None: time.sleep(.05)
            self.assertTrue(marker.exists(),'controller did not reach the live-agent checkpoint')
            os.kill(proc.pid,signal.SIGKILL);proc.wait(timeout=5)
        finally:
            if proc.poll() is None: proc.kill();proc.wait(timeout=5)
            proc.communicate(timeout=5)
        env['RECOVER']='1'
        restarted=subprocess.run([sys.executable,'-c',script,str(self.config),str(marker)],cwd=module_dir,env=env,capture_output=True,text=True,timeout=20)
        self.assertEqual(restarted.returncode,0,restarted.stderr)
        c=self.create();self.assertEqual(c.row('A')['state'],'accepted');self.assertEqual(c.row('A')['attempts'],2)
        self.assertIsNone(c.row('A')['worktree']);self.assertEqual((self.repo/'app'/'a.txt').read_text(),'complete')
    def test_checkpoint_across_process_sessions(self):
        self.cfg['max_tasks_per_run']=1
        c=self.create(gate=lambda *args:(1,'',''));self.assertEqual(c.run()[0]['state'],'retryable')
        d=self.create();self.assertEqual(d.run()[0]['state'],'accepted');self.assertEqual(d.row('A')['attempts'],2)
    def test_checkpoint_external_edit_blocks(self):
        self.cfg['max_tasks_per_run']=1;c=self.create(gate=lambda *args:(1,'',''));c.run();(self.repo/'app'/'a.txt').write_text('human change');d=self.create();self.assertEqual(d.run()[0]['state'],'blocked')
    def test_no_changes_not_accepted(self):
        c=self.create(lambda r,e:e({'type':'done'}));self.assertEqual(c.run()[0]['state'],'failed');self.assertEqual(head(self.repo),self.base)
    def test_dependency_cycle_rejected(self):
        self.cfg['tasks'][0]['depends_on']=['B'];self.assertRaises(ValueError,self.create)
    def test_protected_test_change_blocks(self):
        self.cfg['tasks'][0]['protected_paths']=['app/a.txt'];c=self.create();self.assertEqual(c.run()[0]['state'],'blocked')
    def test_gate_changes_workspace_blocked(self):
        def gate(argv,cwd,timeout): (Path(cwd)/'app'/'a.txt').write_text('changed by gate');return 0,'',''
        c=self.create(gate=gate);self.assertEqual(c.run()[0]['state'],'blocked')
    def test_secret_patch_blocked(self):
        def agent(req,emit): self.agent(req,emit);(Path(req['cwd'])/'app'/'a.txt').write_text('sk-proj-'+'a'*32)
        c=self.create(agent);self.assertEqual(c.run()[0]['state'],'blocked');self.assertNotIn('review',self.calls)
    def test_dashboard_escapes(self):
        c=self.create();c.set('A',reason='<script>bad</script>');p=self.root/'dashboard.html';c.dashboard(p);self.assertIn('&lt;script&gt;',p.read_text());self.assertNotIn('<script>',p.read_text())
    def test_real_process_timeout(self):
        with self.assertRaises(Failed):run_process([sys.executable,'-c','import time; time.sleep(5)'],self.repo,.1)
    def test_missing_operator_gate_blocks_before_agent(self):
        self.cfg['tasks'][0]['required_files']=[str(self.root/'missing.py')];c=self.create();self.assertEqual(c.run()[0]['state'],'blocked');self.assertEqual(self.calls,[])
    def test_preflight_failure_blocks_before_agent(self):
        self.cfg['tasks'][0]['preflight']=[{'name':'private assets','argv':[sys.executable,'-c','raise SystemExit(1)'],'timeout':5}];c=self.create();self.assertEqual(c.run()[0]['state'],'blocked');self.assertEqual(self.calls,[])
    def test_existing_revision_verification_needs_no_agent_or_commit(self):
        t=self.cfg['tasks'][0]; t['mode']='verify'; t['allowed_paths']=[]
        self.cfg['tasks']= [t]; self.cfg.pop('review_model')
        c=self.create(); r=c.run()[0]; self.assertEqual(r['state'],'accepted'); self.assertEqual(r['base'],self.base); self.assertIsNone(r['commit_sha']); self.assertEqual(self.calls,[]); self.assertEqual(head(self.repo),self.base)
    def test_verification_dependency_must_match_head(self):
        for t in self.cfg['tasks']: t['mode']='verify';t['allowed_paths']=[]
        self.cfg['max_tasks_per_run']=1;c=self.create();self.assertEqual(c.run()[0]['state'],'accepted');(self.repo/'app'/'a.txt').write_text('new revision');git(self.repo,'add','.');git(self.repo,'commit','-m','new revision');self.assertEqual(c.run()[1]['state'],'blocked')
    def test_evidence_gate_failure_rejects_existing_revision(self):
        t=self.cfg['tasks'][0]; t['mode']='verify'; t['allowed_paths']=[]; self.cfg['tasks']=[t]
        c=self.create(gate=lambda *args:(1,'','')); self.assertEqual(c.run()[0]['state'],'failed'); self.assertEqual(self.calls,[])
    def test_verification_only_retries_respect_attempt_budget(self):
        task=self.cfg['tasks'][0]
        task.update(mode='verify',allowed_paths=[])
        self.cfg['tasks']=[task]
        self.cfg['max_attempts']=1
        controller=self.create(gate=lambda *args:(1,'',''))
        self.assertEqual(controller.run()[0]['attempts'],1)
        reopened=self.create()
        with self.assertRaisesRegex(Blocked,'Attempt budget exhausted'):
            reopened.retry('A')
        self.assertEqual(self.calls,[])
    def test_evidence_gate_cannot_modify_workspace(self):
        t=self.cfg['tasks'][0]; t['mode']='verify'; t['allowed_paths']=[]; self.cfg['tasks']=[t]
        def gate(*args): (self.repo/'app'/'a.txt').write_text('changed'); return 0,'',''
        c=self.create(gate=gate); self.assertEqual(c.run()[0]['state'],'blocked'); self.assertEqual(self.calls,[])
    def test_real_push_to_local_bare_remote(self):
        bare=self.root/'remote.git';git(self.root,'init','--bare',str(bare));git(self.repo,'remote','add','origin',str(bare));git(self.repo,'push','-u','origin','develop');self.cfg.update(push=True,remote_url=str(bare));c=self.create();r=c.run();self.assertEqual(r[1]['state'],'accepted');self.assertEqual(git(bare,'rev-parse','refs/heads/develop'),head(self.repo))

if __name__=='__main__': unittest.main()
