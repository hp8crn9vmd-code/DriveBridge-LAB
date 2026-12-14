#!/usr/bin/env python3
"""Read-only preflight for pinned DriveBridge LAB binary SDK inputs."""
import argparse
import hashlib
from pathlib import Path
import zipfile

PINS = {
    'carlink': ('carlinkpro.aar', 'a7506d4a9e2ac29796eee73f765de22d502dce8ca3291b86be9828095b119a88'),
    'adapter': ('carlifepro-adapter.aar', '6862908434307c61fb0a98b62d49a4b43802fd6bcd1f964666e3cea95b6554c5'),
    'engine': ('carlifepro.jar', 'dd904e87c3800a229667f147af5bda1cfb191946c053ee5e73c723f4f6ede24f'),
    'combined': ('carlifepro.aar', '5f18833a489205c3bb7f321f34ae5449c27018add52a83c45a4408edd7ae3b47'),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full', action='store_true', help='Verify the two complete AARs only')
    for key, (name, _) in PINS.items():
        parser.add_argument('--' + key, type=Path, help=name)
    args = parser.parse_args()
    if args.full and (args.adapter is not None or args.engine is not None):
        parser.error('--full accepts only the two complete AARs, not split inputs')
    required = {'carlink', 'combined'} if args.full else {'carlink', 'adapter', 'engine'}
    failed = False
    for key, (name, expected) in PINS.items():
        path = getattr(args, key)
        if path is None and key not in required:
            continue
        if path is None:
            print(f'MISSING {name}')
            failed = True
            continue
        try:
            with path.open('rb') as stream:
                actual = hashlib.file_digest(stream, 'sha256').hexdigest()
            if actual != expected:
                raise ValueError('SHA-256 mismatch')
            with zipfile.ZipFile(path) as archive:
                if archive.testzip() is not None:
                    raise ValueError('ZIP CRC mismatch')
            print(f'PASS {name} SHA-256={actual}')
        except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as exc:
            print(f'FAIL {name}: {exc}')
            failed = True
    print('Binary preflight only; no runtime or credential authorization implied.')
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
