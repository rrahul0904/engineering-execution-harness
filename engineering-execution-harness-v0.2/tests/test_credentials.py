import os, stat, subprocess, tempfile, unittest
from pathlib import Path
import controller as controller_module
from controller import Blocked, gate_environment, redact_excerpt

class CredentialLoadingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.previous_here=controller_module.HERE
        self.previous_key=os.environ.pop('OPENAI_API_KEY',None)
        self.addCleanup(self.restore)
        self.repo=Path(self.tmp.name)/'harness'; self.repo.mkdir()
        (self.repo/'.gitignore').write_text('.env.local\n')
        subprocess.run(['git','-C',str(self.repo),'init','-q','-b','develop'],check=True)
        self.runner=self.repo/'controller'; self.runner.mkdir()
        controller_module.HERE=self.runner
        self.envfile=self.repo/'.env.local'
    def restore(self):
        controller_module.HERE=self.previous_here
        os.environ.pop('OPENAI_API_KEY',None)
        if self.previous_key is not None: os.environ['OPENAI_API_KEY']=self.previous_key
    def test_loads_only_ignored_owner_only_env_file(self):
        self.envfile.write_text("OPENAI_API_KEY='fixture-secret-value'\n")
        self.envfile.chmod(0o600)
        self.assertTrue(controller_module.load_reviewer_key())
        self.assertEqual(os.environ['OPENAI_API_KEY'],'fixture-secret-value')
        self.assertEqual(stat.S_IMODE(self.envfile.stat().st_mode),0o600)
    def test_rejects_group_or_world_readable_env_file(self):
        self.envfile.write_text('OPENAI_API_KEY=fixture-secret-value\n')
        self.envfile.chmod(0o644)
        with self.assertRaises(Blocked): controller_module.load_reviewer_key()
    def test_missing_key_returns_false(self):
        self.envfile.write_text('OTHER_SETTING=value\n')
        self.envfile.chmod(0o600)
        self.assertFalse(controller_module.load_reviewer_key())
    def test_gate_environment_excludes_credentials_and_unknown_variables(self):
        env=gate_environment({'PATH':'/usr/bin','HOME':'/tmp/user','OPENAI_API_KEY':'fixture-secret','AWS_SECRET_ACCESS_KEY':'fixture-secret','PYTHONPATH':'/tmp/src'})
        self.assertEqual(env,{'PATH':'/usr/bin','HOME':'/tmp/user'})
    def test_reviewer_gate_output_redacts_known_secret_formats(self):
        value='Authorization: Bearer abcdefghijklmnop sk-proj-'+'a'*24
        safe=redact_excerpt(value)
        self.assertNotIn('abcdefghijklmnop',safe)
        self.assertNotIn('sk-proj-',safe)
        self.assertIn('[REDACTED_SECRET]',safe)

if __name__=='__main__': unittest.main()
