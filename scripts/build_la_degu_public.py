"""Rebuild La Degu for GitHub using manually saved ADMIN_LOGIN/ONE_TIME_PASSWORD.

No passwords are generated, changed, printed or copied into the website/APK.
No device is installed or updated by this command.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', type=Path, default=Path.home() / 'Desktop/La-Degustation')
parser.add_argument('--sdk', type=Path, default=Path(os.environ['LOCALAPPDATA']) / 'Android/Sdk')
args = parser.parse_args()
tools = args.sdk / 'build-tools/36.0.0'
env = dict(os.environ)
env.setdefault('JAVA_HOME', str(Path.home() / '.jdks/jbr-21.0.11'))

def run(command, capture=False):
    result = subprocess.run([str(x) for x in command], cwd=ROOT, env=env, text=True, capture_output=capture)
    if result.returncode:
        raise RuntimeError('Public build failed; the existing website APK was not replaced.')
    return result.stdout if capture else None

run([sys.executable, ROOT / 'scripts/prepare_la_degu_public.py', args.source])
output = ROOT / 'build/private/la-degu'
run([tools / 'zipalign.exe', '-f', '-P', '16', '4', output / 'la-degu-unsigned.apk', output / 'la-degu-aligned.apk'])
run([tools / 'apksigner.bat', 'sign', '--ks', Path.home() / '.android/debug.keystore', '--ks-pass', 'pass:android', '--out', output / 'la-degu.apk', output / 'la-degu-aligned.apk'])
certificate = run([tools / 'apksigner.bat', 'verify', '--print-certs', output / 'la-degu.apk'], capture=True)
original_certificate = run([tools / 'apksigner.bat', 'verify', '--print-certs', args.source / 'app/build/outputs/apk/debug/app-debug.apk'], capture=True)
pattern = r'Signer #1 certificate SHA-256 digest: (\w+)'
if re.search(pattern, certificate)[1] != re.search(pattern, original_certificate)[1]:
    raise RuntimeError('APK signing identity differs from the original application.')
badging = run([tools / 'aapt.exe', 'dump', 'badging', output / 'la-degu.apk'], capture=True)
package = re.search(r"package: name='([^']+)'.*?versionCode='([^']+)'.*?versionName='([^']+)'", badging)
if not package or package[1] != 'com.carpeincedo.mobile.chefroster':
    raise RuntimeError('Unexpected public APK identity.')
target = ROOT / 'mobile-apps/la-degu/la-degu.apk'
temporary = target.with_suffix('.apk.tmp')
shutil.copyfile(output / 'la-degu.apk', temporary)
try:
    temporary.replace(target)
except PermissionError:
    # Windows may deny replacement while a scanner holds the existing file.
    shutil.copyfile(temporary, target)
    temporary.unlink()
metadata_path = ROOT / 'scripts/mobile_app_metadata.json'
metadata = json.loads(metadata_path.read_text(encoding='utf-8'))
metadata['la-degu'].update({
    'version': package[3], 'versionCode': package[2], 'applicationId': package[1],
    'apk': '/mobile-apps/la-degu/la-degu.apk', 'apkBuild': 'debug',
    'apkSha256': hashlib.sha256(target.read_bytes()).hexdigest(),
    'apkSizeBytes': target.stat().st_size, 'apkSignatureVerified': True,
    'apkManagedBuild': 'la-degu-public', 'firstLaunchPassword': True,
    'activationMode': 'offline-password-per-apk',
    'updated': datetime.now().strftime('%B %d, %Y'),
    'updatedAt': datetime.now().astimezone().isoformat(),
    'apkSigningCertificateSha256': re.search(pattern, certificate)[1],
})
metadata_path.write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
run([sys.executable, ROOT / 'scripts/package_mobile_apps.py'])
run([sys.executable, ROOT / 'scripts/build_mobile_pages.py'])
print(f'Ready for your normal Git LFS push: La Degu {package[3]}, with administrator and recipient first-login access.')
