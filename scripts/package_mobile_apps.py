"""Copy public website assets and available app APKs into per-app folders.

No source code, signing keys, local configuration or test APKs are copied.
Run after changing screenshots, APKs or app metadata, then build_mobile_pages.py.
"""
import hashlib
import ast
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
tree = ast.parse((ROOT / 'scripts/build_mobile_pages.py').read_text(encoding='utf-8'))
catalog = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'CATEGORIES' for t in node.targets))
source = Path(sys.argv[1]) if len(sys.argv) > 1 else None
metadata_path = ROOT / 'scripts/mobile_app_metadata.json'
metadata = json.loads(metadata_path.read_text(encoding='utf-8'))
manifest = []
verification_file = ROOT / 'build/mobile-package-verification.json'
verified = {a['title']:a for a in json.loads(verification_file.read_text(encoding='utf-8'))} if verification_file.exists() else {}
def sha256(file):
    digest = hashlib.sha256()
    with file.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()

for category, apps in catalog.items():
    for name, module, ready in apps:
        slug = name.lower().replace(' ', '-')
        target = ROOT / 'mobile-apps' / slug
        target.mkdir(parents=True, exist_ok=True)
        key = 'bookmate' if module == 'librarymate' else module
        data = metadata.setdefault(key, {})
        logo = next((ROOT / 'media/mobile-apps').glob(f'{module}.*'))
        shutil.copyfile(logo, target / ('logo' + logo.suffix))
        data['logo'] = f'/mobile-apps/{slug}/logo{logo.suffix}'
        screenshots = []
        for i, url in enumerate(data.get('screenshots', []) if data.get('screenshotsEnabled', True) else [], 1):
            old = ROOT / url.lstrip('/')
            destination = target / 'screenshots' / f'{i:02d}{old.suffix}'
            destination.parent.mkdir(parents=True, exist_ok=True)
            if old.resolve() != destination.resolve():
                shutil.copyfile(old, destination)
            screenshots.append('/' + destination.relative_to(ROOT).as_posix())
        data['screenshots'] = screenshots
        captured = sorted(p for p in (target / 'screenshots').glob('[0-9][0-9].*') if p.suffix in ('.png', '.jpg', '.webp'))[:3] if data.get('screenshotsEnabled', True) else []
        if captured:
            data['screenshots'] = ['/' + p.relative_to(ROOT).as_posix() for p in captured]
            screenshots = data['screenshots']
        apk = None
        if source and not data.get('apkManagedBuild'):
            # Tasks is available as a signed release; other apps use their debug build.
            candidates = []
            releases = source / 'releases' / key
            if data.get('apkSource'):
                pinned = source / data['apkSource']
                if not pinned.is_file() or sha256(pinned) != data['apkSourceSha256']:
                    raise ValueError(f'{name}: pinned APK is missing or its checksum changed: {pinned}')
                candidates = [pinned]
            elif releases.exists():
                candidates = sorted(releases.rglob('*.apk'), key=lambda p:p.stat().st_mtime, reverse=True)
            if not candidates:
                candidates = sorted((source / key / 'build/outputs/apk').rglob('*.apk'), key=lambda p:p.stat().st_mtime, reverse=True)
            candidates = [p for p in candidates if 'androidTest' not in str(p) and 'test' not in p.name.lower() and 'unsigned' not in p.name]
            if candidates:
                apk = target / f'{slug}.apk'
                source_hash = sha256(candidates[0])
                if not apk.exists() or sha256(apk) != source_hash:
                    temporary = target / f'{slug}.apk.tmp'
                    shutil.copyfile(candidates[0], temporary)
                    temporary.replace(apk)
                data['apk'] = '/' + apk.relative_to(ROOT).as_posix()
                data['apkBuild'] = data.get('apkSourceBuild') or ('release' if 'releases' in candidates[0].parts or 'release' in candidates[0].parts else 'debug')
                data['apkSha256'] = sha256(apk)
        (target / 'app.json').write_text(json.dumps({'title':name,'category':category,'module':key,**data},indent=2)+'\n',encoding='utf-8')
        evidence = verified.get(name, {})
        if data.get('apkSha256') and evidence.get('sha256') == data['apkSha256']:
            data['applicationId'] = evidence['package']
            data['apkSignatureVerified'] = True
            data['version'] = evidence['version']
            (target / 'app.json').write_text(json.dumps({'title':name,'category':category,'module':key,**data},indent=2)+'\n',encoding='utf-8')
        manifest.append({'title':name,'folder':f'mobile-apps/{slug}','apk':data.get('apk'),'screenshots':len(screenshots)})
metadata_path.write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
(ROOT / 'mobile-apps/manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print(f'Packaged {len(manifest)} apps; {sum(bool(a["apk"]) for a in manifest)} APKs; {sum(a["screenshots"] for a in manifest)} screenshots.')
