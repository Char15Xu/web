import importlib.util
import tempfile
import unittest
import subprocess
from unittest.mock import patch
from pathlib import Path

spec = importlib.util.spec_from_file_location('publisher', Path(__file__).parents[1] / 'scripts/publish.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class PublishTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.source = Path(self.temp.name) / 'website'
        self.output = Path(self.temp.name) / 'site'
        self.source.mkdir()
        (self.source / '.website-publishing.json').write_text('{"purpose":"charles-website-only"}')
        self.output.mkdir()
        (self.output / 'index.html').write_text('before' + p.START + p.END + 'legacy')

    def note(self, name='Hello', publish=True, slug='hello', body='Text'):
        path = self.source / (name + '.md')
        path.write_text(f'---\ntitle: {name}\nslug: {slug}\ndate: 2026-10-31\npublish: {str(publish).lower()}\nstatus: draft\ntags:\n  - Learning\n---\n\n' + body)
        return path

    def test_confirmed_publish_pushes_to_local_test_remote(self):
        self.note()
        remote = Path(self.temp.name) / 'remote.git'
        subprocess.run(['git', 'init', '--bare', str(remote)], check=True, capture_output=True)
        def run(*args):
            return subprocess.run(['git', '-C', str(self.output), *args], check=True, capture_output=True, text=True).stdout
        run('init', '-b', 'main')
        run('config', 'user.email', 'test@example.invalid')
        run('config', 'user.name', 'Publishing Test')
        (self.output / 'templates/writing').mkdir(parents=True)
        (self.output / 'templates/writing/index.html').write_text('<title>Writing Title</title>')
        (self.output / '.gitignore').write_text('.publish-local.json\n')
        run('add', '.')
        run('commit', '-m', 'Initial test site')
        run('remote', 'add', 'origin', str(remote))
        run('push', '-u', 'origin', 'main')
        with patch.object(p, 'ROOT', self.output), patch('sys.argv', ['publish.py', 'publish', '--source', str(self.source)]), patch('builtins.input', return_value='publish'):
            p.main()
        self.assertIn('/writings/hello/', (self.output / 'index.html').read_text())
        self.assertEqual(run('rev-parse', 'HEAD'), run('rev-parse', 'origin/main'))
        self.assertFalse(run('status', '--porcelain').strip())

    def test_drafts_never_enter_release(self):
        self.note(publish=False)
        self.assertEqual(p.build(self.source, self.output)[0], [])
        self.assertFalse((self.output / 'writings/hello').exists())
        self.assertEqual(len(p.build(self.source, self.output, drafts=True)[0]), 1)

    def test_media_and_code_preserved(self):
        (self.source / 'photo.png').write_bytes(b'image')
        self.note(body='![[photo.png]]\n\n```\n![[private.png]]\n```')
        p.build(self.source, self.output)
        text = (self.output / 'writings/hello/index.md').read_text()
        self.assertIn('./media/', text)
        self.assertIn('![[private.png]]', text)
        self.assertEqual(len(list((self.output / 'writings/hello/media').iterdir())), 1)
        homepage = (self.output / 'index.html').read_text()
        self.assertTrue(homepage.endswith('legacy'))
        self.assertIn('class="writing-tags"', homepage)
        self.assertIn('class="writing-description"', homepage)

    def test_private_note_links_stop_release(self):
        self.note(body='[[Secret]]')
        self.note('Secret', False, 'secret')
        with self.assertRaises(ValueError):
            p.build(self.source, self.output)
        self.assertFalse((self.output / 'writings').exists())

    def test_outside_attachment_blocked(self):
        (self.source.parent / 'private.png').write_bytes(b'private')
        self.note(body='![](../private.png)')
        with self.assertRaises(ValueError):
            p.build(self.source, self.output)

    def test_vault_root_cannot_be_a_source(self):
        with self.assertRaises(ValueError):
            p.build(self.source.parent, self.output)

    def test_external_symlinks_cannot_publish(self):
        external = self.source.parent / 'private.md'
        external.write_text('private')
        (self.source / 'linked.md').symlink_to(external)
        with self.assertRaises(ValueError):
            p.build(self.source, self.output)

    def test_unmarked_folder_is_rejected(self):
        (self.source / '.website-publishing.json').unlink()
        with self.assertRaises(ValueError):
            p.build(self.source, self.output)

    def test_duplicate_slug_blocked(self):
        self.note()
        self.note('Another')
        with self.assertRaises(ValueError):
            p.build(self.source, self.output)

    def test_unpublishing_only_removes_managed_pages(self):
        note = self.note()
        p.build(self.source, self.output)
        legacy = self.output / 'writings/legacy'
        legacy.mkdir()
        note.unlink()
        _, removed = p.build(self.source, self.output)
        self.assertEqual(removed, ['hello'])
        self.assertTrue(legacy.exists())
        self.assertFalse((self.output / 'writings/hello').exists())


if __name__ == '__main__':
    unittest.main()
