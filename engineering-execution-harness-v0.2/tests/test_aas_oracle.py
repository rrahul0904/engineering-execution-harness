import copy, unittest, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from aas_oracle import verify_graph, EXPECTED_EDGES

def fixture():
    nodes=[];edges=[];names=['sqlserver','oracle','teradata','snowflake']; unknowns=['migration method unknown','ingestion method unknown']
    for name in names:
        source=name in names[:2]; d={'kind':'unknown' if source else 'on_premises' if name=='teradata' else 'cloud','cloud':'AWS' if name=='snowflake' else '', 'region':'us-east-1' if name=='snowflake' else ''}
        roles=[{'state':s,'role':'source'} for s in ['current','target']] if source else [{'state':'current' if name=='teradata' else 'target','role':'storage'}]
        n={'id':name,'type':'tech','data':{'tech':name,'agentSemantic':{'technologyIdentity':'resolved','entity':{'id':name,'technology':name,'roles':roles,'deployment':d},'unknowns':unknowns}}}
        if not source:
            n['parentId']='b-'+name;nodes.append({'id':'b-'+name,'type':'boundary','data':{'agentSemanticDeployment':d}})
        nodes.append(n)
    for i,(s,t,state,kind) in enumerate(sorted(EXPECTED_EDGES)):edges.append({'id':str(i),'source':s,'target':t,'data':{'agentSemantic':{'relationship':{'source':s,'target':t,'state':state,'kind':kind}}}})
    return {'nodes':nodes,'edges':edges}
class OracleTests(unittest.TestCase):
    def test_good_fixture(self): self.assertTrue(verify_graph(fixture())['semantic_correctness'])
    def test_missing_edge(self):
        g=fixture();g['edges'].pop();self.assertRaises(ValueError,verify_graph,g)
    def test_wrong_arrow(self):
        g=fixture();g['edges'][0]['source'],g['edges'][0]['target']=g['edges'][0]['target'],g['edges'][0]['source'];self.assertRaises(ValueError,verify_graph,g)
    def test_wrong_region(self):
        g=fixture();g['nodes'][-1]['data']['agentSemantic']['entity']['deployment']['region']='us-west-2';self.assertRaises(ValueError,verify_graph,g)
    def test_wrong_technology(self):
        g=fixture();g['nodes'][0]['data']['tech']='AWS';self.assertRaises(ValueError,verify_graph,g)
    def test_invented_service(self):
        g=fixture();n=copy.deepcopy(g['nodes'][0]);n['id']='invented';n['data']['agentSemantic']['entity']['technology']='Airflow';g['nodes'].append(n);self.assertRaises(ValueError,verify_graph,g)
    def test_unknowns_omitted(self):
        g=fixture();g['nodes'][-1]['data']['agentSemantic']['unknowns']=[];self.assertRaises(ValueError,verify_graph,g)
    def test_fixture_without_semantic_receipt(self):
        g=fixture();g['nodes'][0]['data'].pop('agentSemantic');self.assertRaises(ValueError,verify_graph,g)
