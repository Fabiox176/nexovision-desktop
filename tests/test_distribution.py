"""Release checks without network access or a real Windows profile."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

import download
from package_portable import APP_FILES, ROOT, assemble, copy_app


class DistributionTests(unittest.TestCase):
    def test_manifest(self):
        rows = (ROOT / 'checksums.txt').read_text().splitlines()
        names = set()
        for row in rows:
            digest, url = row.split()
            self.assertRegex(digest, r'^[0-9a-f]{64}$')
            source = urlsplit(url)
            self.assertEqual(source.scheme, 'https')
            self.assertIn(source.netloc, {'www.python.org', 'files.pythonhosted.org', 'download.videolan.org', 'github.com'})
            self.assertFalse(source.query or source.fragment)
            names.add(Path(source.path).name)
        self.assertEqual((len(rows), len(names)), (33, 33))

    def test_tampered_archive_rejected_before_extraction(self):
        with TemporaryDirectory() as folder:
            dest = Path(folder)
            (dest / 'python-3.12.10-embed-amd64.zip').write_bytes(b'bad')
            with self.assertRaises(ValueError):
                assemble(dest, dest / 'deps')
            self.assertFalse((dest / 'deps').exists())

    def test_cache_has_no_network_fallback_on_mismatch(self):
        with TemporaryDirectory() as folder, patch('download.urlopen') as get:
            dest = Path(folder)
            data = b'sample'
            (dest/'checksums.txt').write_text(hashlib.sha256(data).hexdigest() + '  https://example.invalid/test')
            (dest/'test').write_bytes(data)
            with patch.object(download, 'ROOT', dest):
                download.collect(dest)
                (dest/'test').write_bytes(b'damaged')
                with self.assertRaises(ValueError):
                    download.collect(dest)
            get.assert_not_called()

    def test_public_payload(self):
        with TemporaryDirectory() as folder:
            dest = Path(folder)
            copy_app(ROOT, dest)
            self.assertEqual(len(APP_FILES), len(set(APP_FILES)))
            for name in ('LICENSE', 'THIRD_PARTY.md', 'SECURITY.md', 'checksums.txt'):
                self.assertEqual((dest/name).read_bytes(), (ROOT/name).read_bytes())
            self.assertIn('Copyright (c) 2026 Fabio Romero', (dest/'LICENSE').read_text())
            for name in APP_FILES:
                self.assertNotIn(Path(name).suffix.lower(), {'.zip','.whl','.pyd','.dll','.exe','.mp4','.json'})
