"""Release tests never call GitHub or change the working tree."""
from datetime import date
import unittest

import release


class ReleaseTests(unittest.TestCase):
    def test_dates(self):
        today = date(2027, 1, 1)
        self.assertEqual(release.next_number('2026.12.31', today), '2027.01.01')
        self.assertEqual(release.next_number('2027.01.01', today), '2027.01.01.1')
        self.assertEqual(release.next_number('2027.01.01.9', today), '2027.01.01.10')
        for value in ['2027.01.02', '2026.02.29', '2026.12.10-rc.1', '2027.01.01.0']:
            with self.assertRaises(ValueError):
                release.next_number(value, today)

    def test_notes(self):
        history = '# History\n## 2027.01.01\n### 画像\n- 図注の位置を調整\n## 2026.12.17\nold'
        body = release.notes(history, '2027.01.01')
        self.assertIn('### 画像\n- 図注の位置を調整', body)
        self.assertIn('nagame-2027.01.01.zip', body)
        self.assertNotIn('old', body)
        for bad in ['', history * 2, '## 2027.01.01\n', '## 次の版\ntext\n' + history]:
            with self.assertRaises(ValueError):
                release.notes(bad, '2027.01.01')


if __name__ == '__main__':
    unittest.main()
