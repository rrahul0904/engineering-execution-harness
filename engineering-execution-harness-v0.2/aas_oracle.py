"""External acceptance oracle: checks an actual Studio export, not model assertions."""
import re
PROMPT='Can you create a Teradata to Snowflake migration architecture diagram? Snowflake is AWS US East 1. Teradata is on-premises. SQL Server and Oracle are loading the data to Teradata now and post migration it will be Snowflake.'
EXPECTED_EDGES={(s,t,state,kind) for s,t,state,kind in [('sqlserver','teradata','current','data_flow'),('oracle','teradata','current','data_flow'),('sqlserver','snowflake','target','data_flow'),('oracle','snowflake','target','data_flow'),('teradata','snowflake','transition','migration')]}
ALIASES={'sqlserver':{'sqlserver','microsoftsqlserver','mssql'},'oracle':{'oracle','oracledatabase','oracledb'},'teradata':{'teradata','teradatavantage'},'snowflake':{'snowflake','snowflakedatacloud'}}
def norm(s): return re.sub(r'[^a-z0-9]','',str(s).lower())
def identity(s):
    return next((k for k,v in ALIASES.items() if norm(s) in v),None)
def require(condition,message):
    if not condition: raise ValueError(message)
def verify_graph(graph):
    nodes=graph['nodes']; edges=graph['edges']; by_id={n['id']:n for n in nodes}; by_name={}; refs={}
    require(len(by_id)==len(nodes),'Duplicate graph node IDs')
    for n in nodes:
        if n['type']=='boundary': continue
        m=n['data'].get('agentSemantic',{}); e=m.get('entity',{}); name=identity(e.get('technology',''))
        require(name and name not in by_name,'Unexpected or duplicated semantic component')
        require(identity(n['data'].get('tech'))==name,'Rendered technology differs from semantic identity')
        require(m.get('technologyIdentity')=='resolved','Named technology was not resolved')
        by_name[name]=(n,e); refs[n['id']]=name
    require(set(by_name)==set(ALIASES),'Missing required technologies')
    for name,(n,e) in by_name.items():
        roles={r['state']:r['role'] for r in e['roles']}; d=e['deployment']
        if name in ('sqlserver','oracle'):
            require(roles=={'current':'source','target':'source'},'Source roles incorrect: '+name)
            require(d['kind']=='unknown' and not d['cloud'] and not d['region'] and not n.get('parentId'),'Invented source deployment: '+name)
        else:
            state='current' if name=='teradata' else 'target'
            require(set(roles)=={state} and roles[state] in ('target','storage'),'Warehouse role incorrect: '+name)
            parent=by_id.get(n.get('parentId'),{}); pd=parent.get('data',{}).get('agentSemanticDeployment',{})
            require(parent.get('type')=='boundary' and pd==d,'Missing or wrong rendered deployment boundary: '+name)
            if name=='teradata': require(d=={'kind':'on_premises','cloud':'','region':''},'Teradata must be on-premises')
            else: require(d['kind']=='cloud' and norm(d['cloud']) in ('aws','amazonwebservices') and norm(d['region'])=='useast1','Snowflake cloud/region incorrect')
    require(len(nodes)==6,'Unexpected or missing deployment containers')
    found=set()
    for edge in edges:
        r=edge.get('data',{}).get('agentSemantic',{}).get('relationship',{})
        source,target=refs.get(edge['source']),refs.get(edge['target'])
        require(source and target,'Non-component data-flow endpoint')
        require(r.get('source')==by_name[source][1]['id'] and r.get('target')==by_name[target][1]['id'],'Rendered edge contradicts semantic direction')
        found.add((source,target,r.get('state'),r.get('kind')))
    require(found==EXPECTED_EDGES and len(edges)==len(EXPECTED_EDGES),'Missing, extra or reversed data-flow or migration edges')
    unknowns=by_name['snowflake'][0]['data']['agentSemantic'].get('unknowns',[])
    require(any('migration' in u.lower() for u in unknowns),'Migration method not marked unknown')
    require(any(any(word in u.lower() for word in ('ingest','load','etl')) for u in unknowns),'Ingestion method not marked unknown')
    return {'components':len(by_name),'boundaries':2,'relationships':len(edges),'semantic_correctness':True}
