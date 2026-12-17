#!/usr/bin/env python3
"""Check theme assembly, stale-output detection, and invalid include handling."""

from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import re
import tempfile
import unittest

import build_theme
from preview import MetaSettings, font_stacks


TEMPLATE = (
    b'<head><script><!-- nagame:include appearance-init.js --></script>'
    b'<style><!-- nagame:include theme.css --></style></head><body>'
    b'<script><!-- nagame:include appearance-controls.js --></script>'
    b'<script><!-- nagame:include typesetting.js --></script></body>'
)
PARTS = {
    'appearance-init.js': b'first();\n',
    'theme.css': '/* 日本語 */\r\n{CustomCSS}\r\n'.encode('utf-8'),
    'appearance-controls.js': b'controls();\n',
    'typesetting.js': b'layout();\n',
}


class CurrentBuild(unittest.TestCase):
    def test_font_settings_match_the_tag_switch(self):
        # Saved values, not the translated menu labels, drive both CSS switches.
        theme = build_theme.render().decode('utf-8')
        settings = MetaSettings()
        settings.feed(theme)
        stacks = font_stacks(settings)
        self.assertEqual(set(stacks), {'System', 'Seiji', 'SystemGothic', 'SeijiGothic'})
        self.assertIn('data-reading-font="{select:Font}"', theme)
        self.assertIn('body[data-reading-font*="Nagame Seiji"]', theme)
        self.assertIn('body[data-reading-font$="sans-serif"]', theme)
        for name, stack in stacks.items():
            with self.subTest(name=name):
                self.assertEqual(stack.endswith('sans-serif'), name.endswith('Gothic'))
                self.assertEqual('Nagame Seiji' in stack, name.startswith('Seiji'))
        self.assertEqual(stacks['Seiji'], "'Nagame Seiji'," + stacks['System'])
        self.assertEqual(stacks['SeijiGothic'], "'Nagame Seiji Sans'," + stacks['SystemGothic'])

    def test_seiji_and_kyuji_share_the_same_font_rule(self):
        theme = build_theme.render().decode('utf-8')
        self.assertIn('{TagsAsClasses}', theme)
        rule = re.search(r'([^{}]+)\{\s*--font-reading: var\(--font-seiji-family\)', theme)
        self.assertIsNotNone(rule)
        selectors = {s.strip() for s in rule[1].split(',')}
        self.assertTrue({'.kyuji', '.seiji'} <= selectors)
        self.assertNotIn('.shinji', selectors)

    def test_distributed_html_is_current(self):
        generated = build_theme.render()
        self.assertEqual(build_theme.OUTPUT.read_bytes(), generated)
        self.assertEqual(build_theme.render(), generated)
        self.assertNotIn(b'nagame:include', generated)

    def test_user_css_is_last_in_the_head_stylesheet(self):
        head = build_theme.render().split(b'</head>', 1)[0]
        styles = re.findall(rb'<style\b[^>]*>(.*?)</style>', head, re.S | re.I)
        self.assertEqual(len(styles), 1)
        self.assertTrue(styles[0].rstrip().endswith(b'{CustomCSS}'))

    def test_output_and_check_do_not_repair_a_stale_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / 'nested/theme.html'
            args = ['--output', str(output)]
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(build_theme.main([*args, '--check']), 1)
                self.assertEqual(build_theme.main(args), 0)
                self.assertEqual(output.read_bytes(), build_theme.render())
                stamp = output.stat().st_mtime_ns
                self.assertEqual(build_theme.main([*args, '--check']), 0)
                self.assertEqual(output.stat().st_mtime_ns, stamp)
                output.write_bytes(b'stale output')
                self.assertEqual(build_theme.main([*args, '--check']), 1)
                self.assertEqual(output.read_bytes(), b'stale output')


class IncludeValidation(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / 'src'
        self.source.mkdir()
        (self.source / 'theme.html').write_bytes(TEMPLATE)
        for name, data in PARTS.items():
            (self.source / name).write_bytes(data)

    def rejected(self):
        with self.assertRaises(build_theme.BuildError):
            build_theme.render(self.source)

    def test_expansion_preserves_utf8_whitespace_and_crlf_bytes(self):
        expected = (b'<head><script>first();\n</script><style>' + PARTS['theme.css']
                    + b'</style></head><body><script>controls();\n</script>'
                    b'<script>layout();\n</script></body>')
        self.assertEqual(build_theme.render(self.source), expected)

    def test_missing_reference(self):
        (self.source / 'typesetting.js').unlink()
        self.rejected()

    def test_omitted_role_fragment(self):
        (self.source / 'theme.html').write_bytes(TEMPLATE.replace(b'<!-- nagame:include appearance-controls.js -->', b''))
        self.rejected()

    def test_unreferenced_source(self):
        (self.source / 'forgotten.css').write_bytes(b'/* omitted */')
        self.rejected()

    def test_duplicate_include(self):
        (self.source / 'theme.html').write_bytes(TEMPLATE + b'<!-- nagame:include theme.css -->')
        self.rejected()

    def test_malformed_include(self):
        (self.source / 'theme.html').write_bytes(TEMPLATE.replace(b'nagame:include theme.css', b'nagame:include'))
        self.rejected()

    def test_invalid_include_path(self):
        (self.source / 'theme.html').write_bytes(TEMPLATE.replace(b'nagame:include theme.css', b'nagame:include /absolute.css'))
        self.rejected()

    def test_parent_escape(self):
        (self.root / 'outside.css').write_bytes(b'/* outside */')
        (self.source / 'theme.html').write_bytes(TEMPLATE.replace(b'nagame:include theme.css', b'nagame:include ../outside.css'))
        self.rejected()

    def test_symlink_escape(self):
        outside = self.root / 'outside.css'
        outside.write_bytes(b'/* outside */')
        (self.source / 'theme.css').unlink()
        (self.source / 'theme.css').symlink_to(outside)
        self.rejected()

    def test_circular_include(self):
        (self.source / 'appearance-init.js').write_bytes(b'<!-- nagame:include theme.css -->')
        (self.source / 'theme.css').write_bytes(b'<!-- nagame:include appearance-init.js -->')
        self.rejected()

    def test_non_utf8_source(self):
        (self.source / 'theme.css').write_bytes(b'\xff')
        self.rejected()


if __name__ == '__main__':
    unittest.main(verbosity=2)
