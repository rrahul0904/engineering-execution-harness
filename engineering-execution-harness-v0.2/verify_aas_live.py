#!/usr/bin/env python3
"""Operator-run, real browser acceptance. No fixtures, mocks, or auto-consent.
Run against a native local AAS server built/launched by the operator from the desired HEAD.
A receipt identifies checkout HEAD, not cryptographic attestation of the served bundle.
"""
import argparse, datetime, hashlib, json, os, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.parse import urlsplit
from aas_oracle import PROMPT, verify_graph, require

def git(repo,*args): return subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()
def approval(message,phrase):
    if not sys.stdin.isatty(): raise RuntimeError('Interactive operator approval required; no unattended live requests')
    if input(message+'\nType '+phrase+' to proceed: ').strip()!=phrase: raise RuntimeError('Operator declined')
def run(args):
    from playwright.sync_api import sync_playwright
    repo=Path(args.workspace).expanduser().resolve(); sha=git(repo,'rev-parse','HEAD')
    require(not git(repo,'status','--porcelain'),'Checkout must be clean')
    u=urlsplit(args.url); require(u.scheme=='http' and u.hostname in ('127.0.0.1','localhost') and not u.username and not u.password and not u.query and not u.fragment,'Loopback native AAS server required')
    out=Path(args.evidence).expanduser().resolve(); require(repo not in out.parents and repo!=out,'Evidence must be external to target repo'); out.mkdir(parents=True,exist_ok=False,mode=0o700)
    receipt={'schema':1,'checkout_sha':sha,'prompt_sha256':hashlib.sha256(PROMPT.encode()).hexdigest(),'status':'FAILED','checks':[],'tool_trace':[],'served_build_attestation':False,'time':datetime.datetime.now(datetime.timezone.utc).isoformat()}
    def checked(name): receipt['checks'].append(name); print('PASS',name,flush=True)
    try:
        approval('Verify the native server at '+args.url+' was launched from clean checkout '+sha+'. Synthetic test prompt only. A real provider call may cost money.','VERIFY')
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=False,**({'executable_path':args.chromium} if args.chromium else {})); ctx=browser.new_context(accept_downloads=True,viewport={'width':1700,'height':1050}); pg=ctx.new_page(); pg.set_default_timeout(15000); errors=[]; dialogs=[]; responses=[]; failures=[]
            pg.on('pageerror',lambda e:errors.append(type(e).__name__))
            def observe(r):
                if urlsplit(r.url).path=='/api/agent/step' and r.request.method=='POST':
                    try:
                        payload=r.json(); action=payload.get('action',{}); request=r.request.post_data_json
                        require(r.ok and request['consent']['approved'] is True,'Agent request failed or missing consent')
                        responses.append({'tool':action.get('tool'),'status':r.status,'run_id':request['consent']['runId']})
                    except Exception: failures.append('Agent transport failure')
            pg.on('response',observe)
            pg.goto(args.url,wait_until='load'); pg.get_by_role('button',name='Home',exact=True).click(); pg.get_by_role('button',name='New project',exact=True).first.click(); pg.get_by_placeholder('Enter a name').fill('M10 synthetic live verification'); pg.get_by_role('button',name='Save',exact=True).click(); pg.locator('.canvas-heading h1').wait_for(); pg.get_by_text('Saved locally',exact=True).wait_for(); require(pg.locator('.react-flow__node').count()==0,'Expected a clean blank project'); checked('blank native Studio canvas')
            pg.get_by_role('button',name='Agent Studio',exact=True).click(); pg.get_by_label('Agent provider').select_option('openai'); pg.get_by_role('button',name='Save agent configuration').click(); pg.get_by_text('Agent configuration saved',exact=True).wait_for(); pg.get_by_role('button',name='Check provider configuration').click(); pg.get_by_text('Configured ·',exact=False).wait_for(); checked('OpenAI selected and server configured')
            pg.get_by_role('button',name='Studio',exact=True).click(); pg.get_by_placeholder('Ask AI to design or revise…').fill(PROMPT)
            def on_dialog(d):
                dialogs.append(d.message)
                if d.type!='confirm' or not d.message.startswith('Send this request, applicable context and requested active-diagram tool results to OpenAI for M10 synthetic live verification'):
                    d.dismiss(); failures.append('Unexpected consent dialog'); return
                try: approval(d.message,'SEND SYNTHETIC PROMPT')
                except Exception: d.dismiss(); failures.append('Consent declined'); return
                d.accept()
            pg.on('dialog',on_dialog)
            pg.get_by_role('button',name='Send architecture request').click(timeout=180000)
            pg.get_by_text('Review proposed changes',exact=True).wait_for(timeout=args.timeout*1000)
            require(len(dialogs)==1 and not failures and len(responses)>0,'Missing or failed real provider calls'); require(len({r['run_id'] for r in responses})==1,'Unexpected multiple run identifiers'); tools=[r['tool'] for r in responses]; require('extract_requirements' in tools and 'propose_architecture' in tools and 'finish' in tools,'Structured generation and completion trace missing'); receipt['tool_trace']=[{'tool':r['tool'],'status':r['status']} for r in responses]; checked('live provider transport and structured tool trace')
            require(pg.locator('.react-flow__node').count()==0,'Proposal applied before approval'); checked('proposal remains unapplied before consent')
            approval('Review the proposal in the browser. Apply all proposed changes to this synthetic project?','APPLY PROPOSAL'); pg.get_by_role('button',name='Accept selected',exact=True).click(); pg.get_by_text('Review proposed changes',exact=True).wait_for(state='hidden'); pg.get_by_text('Saved locally',exact=True).wait_for()
            def exported():
                pg.get_by_role('button',name='Export',exact=False).first.click()
                with pg.expect_download() as dl: pg.get_by_role('button',name='Export JSON',exact=True).click()
                with tempfile.TemporaryDirectory() as td:
                    path=Path(td)/'project.json'; dl.value.save_as(str(path)); data=json.loads(path.read_text())
                project=data['project']; require(len(project['diagrams'])==1,'Unexpected extra diagrams in isolated project'); return project['diagrams'][0]['graph']
            graph=exported(); receipt['oracle']=verify_graph(graph); checked('independent graph oracle: four identities, five directed edges, two boundaries, explicit unknowns')
            pg.get_by_role('button',name='Fit view',exact=True).click(); pg.screenshot(path=str(out/'native-generated.png')); require(pg.locator('.react-flow__node-tech').count()==4 and pg.locator('.react-flow__edge').count()==5,'Rendered node/edge counts differ'); checked('native editable graph rendered')
            pg.reload(wait_until='load'); pg.get_by_text('Saved locally',exact=True).wait_for(); reloaded=exported(); verify_graph(reloaded); require({n['id'] for n in graph['nodes']}=={n['id'] for n in reloaded['nodes']},'Reload changed node IDs'); require({e['id'] for e in graph['edges']}=={e['id'] for e in reloaded['edges']},'Reload changed relationship IDs'); checked('original graph survives native reload')
            pg.get_by_role('button',name='Fit view',exact=True).click(); node=next(n for n in reloaded['nodes'] if n['type']=='tech' and 'snowflake' in n['data']['tech'].lower()); pg.locator('.react-flow__node-tech').filter(has_text=node['data']['label']).first.click(); pg.get_by_label('Display name',exact=True).fill('Snowflake — editability check'); pg.get_by_text('Saved locally',exact=True).wait_for(); edited=exported(); require(any(n['id']==node['id'] and n['data']['label']=='Snowflake — editability check' for n in edited['nodes']),'Native edit not reflected in exported graph'); verify_graph(edited); pg.reload(wait_until='load'); pg.get_by_text('Saved locally',exact=True).wait_for(); final=exported(); verify_graph(final); require(any(n['id']==node['id'] and n['data']['label']=='Snowflake — editability check' for n in final['nodes']),'Edit did not persist'); checked('native edit and edited graph survive reload'); require(not errors,'Uncaught browser errors'); ctx.close(); browser.close()
        require(git(repo,'rev-parse','HEAD')==sha and not git(repo,'status','--porcelain'),'Checkout changed during verification'); receipt['status']='PASSED'
    except Exception as e:
        receipt['error_type']=type(e).__name__; raise
    finally:
        (out/'receipt.json').write_text(json.dumps(receipt,indent=2)); print('Receipt:',out/'receipt.json')

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--workspace',required=True); ap.add_argument('--url',default='http://127.0.0.1:4173'); ap.add_argument('--evidence',required=True); ap.add_argument('--timeout',type=int,default=300); ap.add_argument('--chromium'); run(ap.parse_args())
if __name__=='__main__': main()
