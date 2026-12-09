import subprocess, unittest
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]

class BridgeSecurityTests(unittest.TestCase):
    def test_codex_agent_environment_excludes_api_and_arbitrary_secrets(self):
        code='''import assert from "node:assert/strict"; import {agentEnvironment} from "./agent_environment.mjs"; const env=agentEnvironment({PATH:"/bin",HOME:"/tmp/user",CODEX_HOME:"/tmp/codex",OPENAI_API_KEY:"fixture-secret",OTHER_SECRET:"fixture-secret",LANG:"C"}); assert.deepEqual(env,{PATH:"/bin",HOME:"/tmp/user",CODEX_HOME:"/tmp/codex",LANG:"C"});'''
        result=subprocess.run(['node','--input-type=module','-e',code],cwd=HERE,capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)

if __name__=='__main__': unittest.main()
