import hashlib, unittest, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from check_aas_receipt import check,CHECKS
from aas_oracle import PROMPT
def receipt():return {'schema':1,'status':'PASSED','checkout_sha':'abc','prompt_sha256':hashlib.sha256(PROMPT.encode()).hexdigest(),'checks':list(CHECKS),'oracle':{'components':4,'boundaries':2,'relationships':5,'semantic_correctness':True},'tool_trace':[{'tool':t,'status':200} for t in ('extract_requirements','propose_architecture','finish')],'served_build_attestation':False}
class ReceiptTests(unittest.TestCase):
    def test_matching_receipt(self): self.assertTrue(check(receipt(),'abc'))
    def test_stale_receipt(self): self.assertRaises(ValueError,check,receipt(),'newsha')
    def test_missing_check(self):
        r=receipt();r['checks'].pop();self.assertRaises(ValueError,check,r,'abc')
    def test_failed_live_run(self):
        r=receipt();r['status']='FAILED';self.assertRaises(ValueError,check,r,'abc')
    def test_missing_live_trace(self):
        r=receipt();r['tool_trace']=[];self.assertRaises(ValueError,check,r,'abc')
