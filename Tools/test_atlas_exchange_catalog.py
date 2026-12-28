#!/usr/bin/env python3
"""Linux/HPS offline versioned catalogue; never rearm an active guest."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'Software/tools'))
import atlas_exchange as exchange
from atlasfs import parse_image, read_regular, FormatError

@unittest.skipUnless(sys.platform.startswith('linux'), 'HPS Linux catalogue')
class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.src = self.root / 'shared'
        self.catalog = self.root / 'private-catalog'
        self.src.mkdir()
        self.catalog.mkdir(mode=0o700)
        (self.src / 'Letter.txt').write_bytes(b'old\n')

    def publish(self):
        return exchange.publish_snapshot(self.src, self.catalog)

    def test_version_and_original_pinned_file(self):
        first = self.publish()
        old = self.catalog / first['filename']
        old_bytes = old.read_bytes()
        self.assertEqual(first['sha256'], hashlib.sha256(old_bytes).hexdigest())
        self.assertEqual(old.name, first['sha256'] + '.atlasfs')
        self.assertEqual(first['created'], True)
        self.assertEqual(old.stat().st_mode & 0o777, 0o444)
        self.assertEqual(self.publish()['created'], False)
        with old.open('rb') as active:
            (self.src / 'Letter.txt').write_bytes(b'new\n')
            second = self.publish()
            self.assertNotEqual(first['sha256'], second['sha256'])
            self.assertEqual(active.read(), old_bytes)
        self.assertEqual(old.read_bytes(), old_bytes)
        new = self.catalog / second['filename']
        self.assertEqual(parse_image(new.read_bytes()).entries[0].data, b'new\n')
        self.assertEqual(sorted(p.name for p in self.catalog.iterdir()), sorted([old.name,new.name]))

    def test_corrupt_existing_never_replaced(self):
        first = self.publish()
        target = self.catalog / first['filename']
        target.chmod(0o600)
        target.write_bytes(b'CORRUPT')
        with self.assertRaises(exchange.ExchangeError):
            self.publish()
        self.assertEqual(target.read_bytes(), b'CORRUPT')
        self.assertEqual(list(self.catalog.iterdir()), [target])

    def test_symlink_at_publication_name(self):
        result = self.publish()
        target = self.catalog / result['filename']
        target.unlink()
        secret = self.root / 'secret'
        secret.write_bytes(b'KEEP')
        target.symlink_to(secret)
        with self.assertRaises(exchange.ExchangeError):
            self.publish()
        self.assertTrue(target.is_symlink())
        self.assertEqual(secret.read_bytes(), b'KEEP')

    def test_source_link_or_hardlink_rejected(self):
        secret = self.root / 'secret'
        secret.write_bytes(b'outside')
        link = self.src / 'LINK'
        link.symlink_to(secret)
        with self.assertRaises(exchange.ExchangeError): self.publish()
        link.unlink()
        os.link(secret,link)
        with self.assertRaises(exchange.ExchangeError): self.publish()
        self.assertEqual(list(self.catalog.iterdir()), [])

    def test_unsafe_catalogs(self):
        nested = self.src / 'nested'
        nested.mkdir(mode=0o700)
        with self.assertRaises(exchange.ExchangeError):
            exchange.publish_snapshot(self.src, nested)
        alias = self.root / 'alias'
        alias.symlink_to(self.catalog, target_is_directory=True)
        with self.assertRaises(exchange.ExchangeError):
            exchange.publish_snapshot(self.src, alias)
        self.catalog.chmod(0o777)
        with self.assertRaises(exchange.ExchangeError): self.publish()

    def test_failed_atomic_link_cleans_staging(self):
        with patch.object(exchange.os, 'link', side_effect=OSError('injected link failure')):
            with self.assertRaises(OSError): self.publish()
        self.assertEqual(list(self.catalog.iterdir()), [])
        self.assertTrue(self.publish()['created'])

    def test_changed_source_fails_before_publish(self):
        original = exchange.read_regular
        def change_after_read(path, limit, **kwargs):
            data = original(path, limit, **kwargs)
            (self.src / 'Letter.txt').write_bytes(b'changed')
            return data
        with patch.object(exchange, 'read_regular', side_effect=change_after_read):
            with self.assertRaises(exchange.ExchangeError): self.publish()
        self.assertEqual(list(self.catalog.iterdir()), [])

    def test_pinned_file_signature_must_match_inventory(self):
        path = self.src / 'Letter.txt'
        sig = exchange.signature(path)
        path.rename(self.src / 'original')
        path.write_bytes(b'bad!\n')
        with self.assertRaises(FormatError):
            read_regular(path, expected_signature=sig)

    def test_concurrent_identical_publishers_share_one_inode(self):
        (self.src/'BIG.BIN').write_bytes(bytes(range(256))*16384)
        command=[sys.executable,str(ROOT/'Software/tools/atlas_exchange.py'),
                 'publish',str(self.src),str(self.catalog)]
        processes=[subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                   for _ in range(2)]
        try:
            results=[]
            for proc in processes:
                out,err=proc.communicate(timeout=30)
                self.assertEqual(proc.returncode,0,err)
                results.append(json.loads(out))
            self.assertEqual(sorted(r['created'] for r in results),[False,True])
            self.assertEqual(results[0]['sha256'],results[1]['sha256'])
            entries=list(self.catalog.iterdir())
            self.assertEqual(len(entries),1)
            self.assertEqual(hashlib.sha256(entries[0].read_bytes()).hexdigest(),results[0]['sha256'])
        finally:
            for proc in processes:
                if proc.poll() is None:proc.kill();proc.wait()

    def test_cli_publishes_without_activation(self):
        result = subprocess.run([sys.executable, str(ROOT/'Software/tools/atlas_exchange.py'),
                                 'publish', str(self.src), str(self.catalog)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report['activation'], 'explicit-new-run-only')
        self.assertEqual((self.src/'Letter.txt').read_bytes(), b'old\n')
        self.assertEqual(len(list(self.catalog.iterdir())), 1)

if __name__ == '__main__': unittest.main()
