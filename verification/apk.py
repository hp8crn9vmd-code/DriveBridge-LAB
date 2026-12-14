"""Inspect the installed payload of the restricted debug APK without printing private data."""
import hashlib
from pathlib import Path
import re
import struct
import subprocess
import sys
import zipfile

apk, tools = map(Path, sys.argv[1:])
def run(tool, *args):
    return subprocess.check_output([tools / tool, *args], text=True)

def require(ok, reason):
    if not ok:
        raise SystemExit(reason)

def definitions(buf):
    require(buf.startswith(b'dex\n'), 'Unexpected DEX format')
    def u32(i):
        return struct.unpack_from('<I', buf, i)[0]
    strings, types, count, classes = map(u32, (60, 68, 96, 100))
    for i in range(count):
        idx = u32(classes + 32 * i)
        start = u32(strings + 4 * u32(types + 4 * idx))
        while buf[start] & 128:
            start += 1
        yield buf[start + 1:buf.index(b'\x00', start + 1)].decode('utf-8', 'replace')

sig = run('apksigner', 'verify', '--verbose', apk)
require('Verified using v2 scheme (APK Signature Scheme v2): true' in sig, 'Missing v2 signature')
run('zipalign', '-c', '-P', '16', '4', apk)
info = run('aapt2', 'dump', 'badging', apk)
for item in ["name='lab.drivebridge.desktop'", "application-label:'DriveBridge LAB'",
             "launchable-activity: name='com.headswap.desk.dex.DexSetupActivity'", "targetSdkVersion:'37'"]:
    require(item in info, 'Missing manifest field ' + item)
require(re.search(r"(?i)(minSdkVersion|sdkVersion):'33'", info), 'Minimum SDK mismatch')
classes = set()
with zipfile.ZipFile(apk) as z:
    require(z.testzip() is None, 'ZIP integrity failed')
    require(len(z.namelist()) == len(set(z.namelist())), 'Duplicate archive entry')
    for f in z.namelist():
        require(not re.search(r'(?i)(\.(pem|p12|pfx|jks|key|keystore)|carlifepro.jar)$', f), 'Sensitive file type')
        content = z.read(f)
        for match in re.finditer(b'-----BEGIN (?:EC |RSA |ENCRYPTED )?PRIVATE KEY-----', content):
            # A bare, NUL-terminated header is a parser literal, not a PEM body.
            require(f.endswith('.dex') and content[match.end():match.end()+1] == bytes(1),
                    'Unexpected private key block')
            print('NOTE standalone PEM header with no body in', f)
        if re.fullmatch(r'classes[0-9]*.dex', f):
            for descriptor in definitions(content):
                require(descriptor not in classes, 'Duplicate class definition')
                classes.add(descriptor)
for name in ['com/headswap/desk/' + item for item in (
    'dex/DexSetupActivity','dex/ShizukuDexConnector','dex/DelegatedDexConnector','dex/DesktopAudioCapture',
    'aa/AaBridgeCore','aa/AaTranscoder','BridgeService','LabActivity','lab/DesktopSink','lab/LifePort','lab/LinkPort'
)] + ['carlinkpro/PhoneEngine','carlinkpro/sdk/ProjectionSession','carlife/phone/sdk/ProjectionSession']:
    require('L' + name + ';' in classes, 'Missing class ' + name)
for name in classes:
    require(not name.startswith('Lcarlife/phone/') or name.startswith('Lcarlife/phone/sdk/'), 'Unexpected engine in restricted APK')
    require(not re.match(r'Lcom/headswap/desk/(CarLifeSession|HuAuth|Handshake|Wire;|aa/(Aap|AaConnector)|link/(StreamTransport|Tcp6Listener|MultiSocketTransport))', name),
            'Legacy implementation detected')
print('PASS APK v2 signature, alignment, CRC, API 33 minimum / API 37 target, desktop launcher')
print('PASS', len(classes), 'unique DEX definitions, CarLink engine, both SDK adapters')
print('PASS legacy class denylist, restricted CarLife engine absent, sensitive file and PEM marker checks')
print(hashlib.sha256(apk.read_bytes()).hexdigest(), apk.name)
