import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from controller import redact_excerpt


class ReviewRedactionTests(unittest.TestCase):
    def test_token_crossing_limit_is_redacted_before_truncation(self):
        token = 'sk-proj-' + 'x' * 36
        value = 'safe:' + token + ' trailing output'
        limit = 24

        excerpt = redact_excerpt(value, limit)

        self.assertLessEqual(len(excerpt), limit)
        self.assertIn('[REDACTED_SECRET]', excerpt)
        self.assertNotIn('sk-proj-', excerpt)
        self.assertNotIn(token, excerpt)

    def test_incomplete_private_key_from_runtime_fragments_is_redacted_to_eof(self):
        fragments = (
            'diagnostic prefix\n-----BEGIN RSA PRI',
            'VATE KEY-----\nsynthetic-private-key-material',
            '\nremaining output after unterminated key',
        )
        value = ''.join(fragments)

        excerpt = redact_excerpt(value, 256)

        self.assertLessEqual(len(excerpt), 256)
        self.assertTrue(excerpt.startswith('diagnostic prefix\n'))
        self.assertEqual(excerpt.count('[REDACTED_SECRET]'), 1)
        self.assertNotIn('BEGIN RSA PRIVATE KEY', excerpt)
        self.assertNotIn('synthetic-private-key-material', excerpt)
        self.assertNotIn('remaining output after unterminated key', excerpt)

    def test_existing_token_and_bearer_formats_remain_redacted(self):
        values = (
            'sk-' + 's' * 24,
            'ghp_' + 'g' * 24,
            'github_pat_' + 'p' * 24,
            'Authorization: Bearer fixture-bearer-token',
        )

        for value in values:
            with self.subTest(value=value.split()[0]):
                excerpt = redact_excerpt('output: ' + value)
                self.assertIn('[REDACTED_SECRET]', excerpt)
                self.assertNotIn(value.split()[-1], excerpt)


if __name__ == '__main__':
    unittest.main()
