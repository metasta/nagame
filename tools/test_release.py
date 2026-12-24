"""Release tests never call GitHub or change the working tree."""
from datetime import date
from pathlib import Path
import unittest
from unittest.mock import patch

import release


def theme(number):
    return f'<!-- nagame v{number} -->'.encode()


class ReleaseTests(unittest.TestCase):
    def test_dates(self):
        today = date(2027, 1, 1)
        self.assertEqual(release.next_number('2026.12.31', today), '2027.01.01')
        self.assertEqual(release.next_number('2027.01.01', today), '2027.01.01.1')
        self.assertEqual(release.next_number('2027.01.01.9', today), '2027.01.01.10')
        for value in ['2027.01.02', '2026.02.29', '2026.12.10-rc.1', '2027.01.01.0']:
            with self.assertRaises(ValueError):
                release.next_number(value, today)

    def test_notes_and_candidate(self):
        old, new = theme('2026.12.17'), theme('2027.01.01')
        history = '# History\n## 2027.01.01\n### 画像\n- 図注の位置を調整\n## 2026.12.17\nold'
        body = release.notes(history, '2027.01.01')
        self.assertIn('### 画像\n- 図注の位置を調整', body)
        self.assertIn('nagame-2027.01.01.zip', body)
        self.assertNotIn('old', body)
        self.assertTrue(release.candidate(old, new, history))
        self.assertFalse(release.candidate(old, old, history))
        for bad in ['', history * 2, '## 2027.01.01\n', '## 次の版\ntext\n' + history]:
            with self.assertRaises(ValueError):
                release.candidate(old, new, bad)
        with self.assertRaises(ValueError):
            release.candidate(new, old, history)

    @patch('release.HTML')
    @patch('release.HISTORY')
    @patch.dict('os.environ', GITHUB_ACTIONS='true', GITHUB_SHA='abc',
                GITHUB_REF='refs/heads/master', GITHUB_REPOSITORY='metasta/nagame')
    @patch('release.package', return_value=Path('archive.zip'))
    @patch('subprocess.run')
    @patch('subprocess.check_output')
    def test_draft_only_and_no_overwrite(self, api, command, package, history, html):
        html.read_bytes.return_value = theme('2027.01.01')
        history.read_text.return_value = '## 2027.01.01\n- test'
        tag = 'v2027.01.01'
        for response in [['other'], ['abc', tag], ['abc', '', tag]]:
            api.side_effect = response
            with self.assertRaises(ValueError):
                release.draft()
        command.assert_not_called()
        package.assert_not_called()
        api.side_effect = ['abc', '', '']
        release.draft()
        args = command.call_args.args[0]
        self.assertIn('--draft', args)
        self.assertIn(tag, args)
        self.assertEqual(args[args.index('--target') + 1], 'abc')
        self.assertIn('install.html', command.call_args.kwargs['input'])


if __name__ == '__main__':
    unittest.main()
