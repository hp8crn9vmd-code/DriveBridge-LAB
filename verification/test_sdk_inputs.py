"""Regression tests for the read-only SDK preflight; synthetic ZIPs only."""
import contextlib
import hashlib
import importlib.util
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

spec = importlib.util.spec_from_file_location('sdk_preflight', Path(__file__).with_name('check-sdk-inputs.py'))
preflight = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preflight)


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.paths = {}
        self.pins = {}
        for key, (name, _) in preflight.PINS.items():
            path = Path(self.temp.name) / name
            with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_STORED) as archive:
                archive.writestr('fixture.txt', b'fixture-data')
            self.paths[key] = path
            self.pin(key)

    def pin(self, key):
        path = self.paths[key]
        self.pins[key] = (path.name, hashlib.sha256(path.read_bytes()).hexdigest())

    def run_preflight(self, *keys, full=False):
        argv = ['check-sdk-inputs.py'] + (['--full'] if full else [])
        for key in keys:
            argv.extend(['--' + key, str(self.paths[key])])
        out = io.StringIO()
        with patch.object(sys, 'argv', argv), patch.object(preflight, 'PINS', self.pins), contextlib.redirect_stdout(out):
            code = preflight.main()
        return code, out.getvalue()

    def test_all_inputs_pass_and_remain_unchanged(self):
        before = {key: path.read_bytes() for key, path in self.paths.items()}
        code, output = self.run_preflight(*self.paths)
        self.assertEqual(code, 0)
        self.assertEqual(output.count('PASS '), 4)
        self.assertEqual(before, {key: path.read_bytes() for key, path in self.paths.items()})

    def test_full_mode_accepts_only_two_complete_aar_files(self):
        code, output = self.run_preflight('carlink', 'combined', full=True)
        self.assertEqual(code, 0)
        self.assertEqual(output.count('PASS '), 2)

    def test_full_mode_requires_both_complete_aar_files(self):
        for key in ('carlink', 'combined'):
            with self.subTest(key=key):
                code, output = self.run_preflight(key, full=True)
                self.assertEqual(code, 1)
                self.assertIn('MISSING ', output)

    def test_full_mode_rejects_split_inputs(self):
        for key in ('adapter', 'engine'):
            with self.subTest(key=key), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as exc:
                    self.run_preflight('carlink', 'combined', key, full=True)
                self.assertEqual(exc.exception.code, 2)

    def test_full_mode_rejects_modified_complete_aar(self):
        self.paths['combined'].write_bytes(b'changed')
        code, output = self.run_preflight('carlink', 'combined', full=True)
        self.assertEqual(code, 1)
        self.assertIn('SHA-256 mismatch', output)

    def test_optional_combined_may_be_omitted(self):
        self.assertEqual(self.run_preflight('carlink', 'adapter', 'engine')[0], 0)

    def test_missing_each_required_input(self):
        required = ('carlink', 'adapter', 'engine')
        for missing in required:
            with self.subTest(missing=missing):
                code, output = self.run_preflight(*(key for key in required if key != missing))
                self.assertEqual(code, 1)
                self.assertIn('MISSING ' + self.paths[missing].name, output)

    def test_hash_mismatch(self):
        self.paths['adapter'].write_bytes(b'changed')
        code, output = self.run_preflight(*self.paths)
        self.assertEqual(code, 1)
        self.assertIn('SHA-256 mismatch', output)

    def test_non_zip_with_matching_pin(self):
        self.paths['engine'].write_bytes(b'not a zip')
        self.pin('engine')
        code, output = self.run_preflight(*self.paths)
        self.assertEqual(code, 1)
        self.assertIn('FAIL carlifepro.jar', output)

    def test_corrupt_crc_with_matching_pin(self):
        path = self.paths['carlink']
        path.write_bytes(path.read_bytes().replace(b'fixture-data', b'fixture-bad!'))
        self.pin('carlink')
        code, output = self.run_preflight(*self.paths)
        self.assertEqual(code, 1)
        self.assertIn('CRC', output)

    def test_missing_file(self):
        self.paths['adapter'].unlink()
        code, output = self.run_preflight(*self.paths)
        self.assertEqual(code, 1)
        self.assertIn('FAIL carlifepro-adapter.aar', output)

    def test_invalid_optional_combined_fails(self):
        self.paths['combined'].write_bytes(b'changed')
        code, output = self.run_preflight(*self.paths)
        self.assertEqual(code, 1)
        self.assertIn('FAIL carlifepro.aar', output)


if __name__ == '__main__':
    unittest.main(verbosity=2)
