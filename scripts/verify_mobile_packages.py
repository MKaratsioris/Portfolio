"""Verify app package identity, version and Android APK signatures."""
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
TOOLS = Path(os.environ['LOCALAPPDATA']) / 'Android/Sdk/build-tools/36.0.0'
env = dict(os.environ, JAVA_HOME=str(Path.home() / '.jdks/jbr-21.0.11'))
results = []
for entry in json.loads((ROOT / 'mobile-apps/manifest.json').read_text(encoding='utf-8')):
    if not entry.get('apk'):
        continue
    info_path = ROOT / entry['folder'] / 'app.json'
    info = json.loads(info_path.read_text(encoding='utf-8'))
    apk = ROOT / info['apk'].lstrip('/')
    badging = subprocess.run([str(TOOLS / 'aapt.exe'), 'dump', 'badging', str(apk)], capture_output=True, text=True, check=True).stdout
    package = re.search(r"package: name='([^']+)'.*?versionName='([^']+)'", badging)
    if not package:
        raise RuntimeError(f'Cannot inspect {apk}')
    signature = subprocess.run([str(TOOLS / 'apksigner.bat'), 'verify', str(apk)], env=env, capture_output=True, text=True)
    if signature.returncode:
        raise RuntimeError(f'APK signature failed: {apk}: {signature.stderr}')
    info['applicationId'], info['version'] = package.groups()
    info['apkSignatureVerified'] = True
    info_path.write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
    results.append({'title':info['title'],'package':info['applicationId'],'version':info['version'],'signatureVerified':True,'sha256':info['apkSha256'],'bytes':apk.stat().st_size})
    print(f'{info["title"]}: identity and signature verified', flush=True)
destination = ROOT / 'build/mobile-package-verification.json'
destination.write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
print(f'Verified {len(results)} APKs.',flush=True)
