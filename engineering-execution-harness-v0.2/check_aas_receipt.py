#!/usr/bin/env python3
"""Validate operator-owned evidence against the current clean Git revision.
A receipt is local trusted evidence, not cryptographic attestation of the served build.
"""
import argparse, hashlib, json, subprocess
from pathlib import Path
from aas_oracle import PROMPT, require
CHECKS={'blank native Studio canvas','OpenAI selected and server configured','live provider transport and structured tool trace','proposal remains unapplied before consent','independent graph oracle: four identities, five directed edges, two boundaries, explicit unknowns','native editable graph rendered','original graph survives native reload','native edit and edited graph survive reload'}
def check(receipt,sha):
    require(receipt['schema']==1 and receipt['status']=='PASSED','Live verifier did not pass')
    require(receipt['checkout_sha']==sha,'Stale receipt: checkout revision changed')
    require(receipt['prompt_sha256']==hashlib.sha256(PROMPT.encode()).hexdigest(),'Wrong regression prompt')
    require(set(receipt['checks'])==CHECKS,'Incomplete live acceptance evidence')
    require(receipt['oracle']=={'components':4,'boundaries':2,'relationships':5,'semantic_correctness':True},'Incomplete semantic evidence')
    trace=receipt['tool_trace']; require({'extract_requirements','propose_architecture','finish'}<={r['tool'] for r in trace} and all(200<=r['status']<300 for r in trace),'Incomplete provider trace')
    require(receipt.get('served_build_attestation') is False,'Unexpected attestation format')
    return True

def main():
    p=argparse.ArgumentParser();p.add_argument('receipt');p.add_argument('--workspace',default='.');a=p.parse_args();repo=Path(a.workspace).resolve();path=Path(a.receipt).expanduser().resolve();require(repo not in path.parents,'Receipt must be outside engineering repository');sha=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip();require(not subprocess.check_output(['git','-C',str(repo),'status','--porcelain'],text=True).strip(),'Workspace is dirty');check(json.loads(path.read_text()),sha);print('PASS: operator-owned migration regression receipt matches checkout '+sha+'; served build identity is operator-attested, not independently proven')
if __name__=='__main__': main()
