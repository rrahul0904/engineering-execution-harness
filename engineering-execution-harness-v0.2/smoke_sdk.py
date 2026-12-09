#!/usr/bin/env python3
"""Opt-in live smoke test for the installed SDK and independent review bridge."""
import argparse, json, os, tempfile, subprocess
from pathlib import Path
from controller import HERE, run_process, Failed

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--review-model',required=True);ap.add_argument('--agent-model');ap.add_argument('--execute',action='store_true');a=ap.parse_args()
    if not a.execute: print('Dry run. Use --execute to authorize three synthetic live requests.');return
    if not os.getenv('OPENAI_API_KEY'): raise SystemExit('Reviewer needs locally configured OPENAI_API_KEY')
    def call(req):
        events=[]; rc,_,_=run_process(['node',str(HERE/'bridge.mjs')],HERE,120,json.dumps(req),events.append)
        if rc: raise Failed('SDK/API call failed; check local dependencies, auth and model access')
        return events
    with tempfile.TemporaryDirectory() as tmp:
        repo=Path(tmp);subprocess.run(['git','init',str(repo)],check=True,capture_output=True)
        events=call({'mode':'agent','cwd':str(repo),'prompt':'This is a synthetic SDK smoke test. Do not edit any files, invoke commands, or access network. Reply SDK_SMOKE_OK.','model':a.agent_model,'timeout':120})
        threads=[e['id'] for e in events if e.get('type')=='thread'];assert threads and any(e.get('type')=='done' for e in events),'No completed SDK turn'
        events=call({'mode':'agent','cwd':str(repo),'thread':threads[-1],'prompt':'Continue the same smoke test. Do not change anything. Reply RESUME_SMOKE_OK.','model':a.agent_model,'timeout':120})
        assert any(e.get('type')=='done' for e in events),'Resume did not complete';assert not subprocess.check_output(['git','-C',str(repo),'status','--porcelain']),'Smoke test modified workspace';print('PASS: SDK start and resume')
    # Deliberately incomplete patch: correct independent reviewer must reject it.
    events=call({'mode':'review','model':a.review_model,'evidence':{'task':{'acceptance':['Add actual runnable implementation and tests']},'patch':'','gates':[]},'timeout_ms':120000})
    assert any(e.get('type')=='review' and e.get('pass') is False for e in events),'Reviewer did not reject missing evidence';print('PASS: reviewer rejected incomplete work')
if __name__=='__main__': main()
