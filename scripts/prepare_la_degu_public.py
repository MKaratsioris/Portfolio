"""Prepare a sanitized, first-launch protected APK; never copy device data.

Run with the La-Degustation project directory. Sign and verify the resulting APK
before copying to the website. This does not install apps on personal devices.
"""
import hashlib
import copy
import json
from pathlib import Path
import re
import secrets
import io
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
source = Path(sys.argv[1])
apk = source / 'app/build/outputs/apk/debug/app-debug.apk'
out = ROOT / 'build/private/la-degu'
out.mkdir(parents=True, exist_ok=True)
password_file = ROOT / '.secrets/la-degu-password.txt'
password_lines = [line for line in password_file.read_text(encoding='utf-8-sig').splitlines() if line]
password_values = [line.partition('=')[2] for line in password_lines if line.partition('=')[0].strip() == 'ADMIN_LOGIN' and line.partition('=')[2]]
if len(password_values) != 1:
    raise ValueError('Set ADMIN_LOGIN in the ignored local password file before building.')
password = password_values[0]
user_values = [line.partition('=')[2] for line in password_lines if line.partition('=')[0].strip() == 'ONE_TIME_PASSWORD' and line.partition('=')[2]]
if len(user_values) != 1:
    raise ValueError('Set ONE_TIME_PASSWORD in the ignored local password file before building.')
user_password = user_values[0]
if password == user_password:
    raise ValueError('ADMIN_LOGIN and ONE_TIME_PASSWORD must have different values.')
verifier_file = ROOT / '.secrets/la-degu-verifier.json'
previous_config = json.loads(verifier_file.read_text()) if verifier_file.exists() else None
admin_config = previous_config.get('admin', previous_config) if previous_config else None
if not admin_config or hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), bytes.fromhex(admin_config['salt']), admin_config['iterations']).hex() != admin_config['hash']:
    salt = secrets.token_bytes(16)
    admin_config = {'salt': salt.hex(), 'iterations': 600000, 'hash': hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 600000).hex()}
user_config = previous_config.get('user') if previous_config else None
if not user_config or hashlib.pbkdf2_hmac('sha256', user_password.encode('utf-8'), bytes.fromhex(user_config['salt']), user_config['iterations']).hex() != user_config['hash']:
    salt = secrets.token_bytes(16)
    user_config = {'salt': salt.hex(), 'iterations': 600000, 'hash': hashlib.pbkdf2_hmac('sha256', user_password.encode('utf-8'), salt, 600000).hex()}
access_config = {'admin': admin_config, 'user': user_config}
# Named recipe access uses its own verifier; no plaintext credential is published.
michalis_file = ROOT / '.secrets/la-degu-passwords.txt'
if not michalis_file.exists():
    michalis_file = password_file
michalis_values = [line.partition('=')[2] for line in michalis_file.read_text(encoding='utf-8-sig').splitlines() if line.partition('=')[0].strip() == 'MICHALIS_LOGIN' and line.partition('=')[2]]
if len(michalis_values) != 1:
    raise ValueError('Set exactly one MICHALIS_LOGIN in the existing local password file.')
michalis_password = michalis_values[0]
if michalis_password in (password, user_password):
    raise ValueError('MICHALIS_LOGIN must be distinct from administrator and recipient credentials.')
michalis_config = previous_config.get('michalis') if previous_config else None
if not michalis_config or hashlib.pbkdf2_hmac('sha256', michalis_password.encode('utf-8'), bytes.fromhex(michalis_config['salt']), michalis_config['iterations']).hex() != michalis_config['hash']:
    salt = secrets.token_bytes(16)
    michalis_config = {'salt': salt.hex(), 'iterations': 600000, 'hash': hashlib.pbkdf2_hmac('sha256', michalis_password.encode('utf-8'), salt, 600000).hex()}
access_config['michalis'] = michalis_config
public_sources = source / 'app/src/public/assets'
bootstrap = (public_sources / 'public-data.js').read_text(encoding='utf-8')
gate = (public_sources / 'first-launch.js').read_text(encoding='utf-8')

def public_fields(value):
    if isinstance(value, dict):
        return {key: public_fields(item) for key, item in value.items() if key != 'source'}
    if isinstance(value, list):
        return [public_fields(item) for item in value]
    return value

source_apk_bytes = apk.read_bytes()
with zipfile.ZipFile(io.BytesIO(source_apk_bytes)) as original:
    private = json.loads(original.read('assets/restaurant-data.json'))
    public = {key: public_fields(private[key]) for key in ('version', 'menu', 'recipes', 'drinks', 'menuPages')}
    public['recipes'] = []
    public['defaultRoster'] = json.loads((public_sources / 'default-roster.json').read_text(encoding='utf-8'))
    public['version'] += '-public'
    # Keep only menu/catalogue content. No historical month, staff or account data.
    public_json = json.dumps(public, ensure_ascii=False, separators=(',', ':'))
    index = original.read('assets/index.html').decode('utf-8')
    index, count = re.subn(r'(<script\b[^>]*\bid=[\"\x27]restaurant-data[\"\x27][^>]*>).*?(</script>)', lambda match: match[1] + public_json.replace('</', '<\\/') + match[2], index, flags=re.S)
    if count != 1:
        raise ValueError('Expected exactly one embedded restaurant-data element')
    # Keep every requested URL on the native WebView's existing allowlist.
    # Bootstrap is prepended to engine.js; app.js unlocks before loading practice.js.
    index, count = re.subn(r'<body\b', '<body data-first-launch-locked="true"', index, count=1)
    if count != 1:
        raise ValueError('Expected a body element')
    engine = original.read('assets/engine.js').decode('utf-8')
    # Function starts are line-aligned; replacement removes all private bootstrap
    # code (including literal staff names and preinstalled credential hashes).
    functions = ('applyRestaurantSeed', 'prepareRestaurantUpdate', 'preparePeople', 'ensureRestaurantAccount', 'seedPreviewContent', 'resetStaffExamples', 'replaceMenuCollections')
    for name in functions:
        pattern = rf'^function {name}\([^\n]*?\{{.*?^\}}'
        replacement = f'function {name}(...args){{return globalThis.LaDeguPublic.{name}(...args);}}'
        engine, count = re.subn(pattern, replacement, engine, flags=re.S | re.M)
        if count != 1:
            raise ValueError(f'Cannot safely replace private bootstrap: {name}')
    engine, count = re.subn(r'\["posts","secret-santa-2026-12-24","card-photos/secret-santa.jpg"\],', '', engine)
    if count != 1:
        raise ValueError('Expected exactly one private event photo reference')
    app = original.read('assets/app.js').decode('utf-8')
    app = app.replace("KEY='la-degu-v2'", "KEY='la-degu-public-v1'").replace("localStorage.getItem('ci-chef-roster-v1')", 'null')
    app, count = re.subn(r"\$\('#header-signout'\)\.hidden=Boolean\(account\);", "$('#header-signout').hidden=false;", app)
    if count != 1:
        raise ValueError('Expected exactly one header access control')
    app, count = app.replace("$('#header-signout').setAttribute('aria-label',L(account?'Sign out':'Sign in'));", "$('#header-signout').setAttribute('aria-label',['admin','michalis'].includes(LaDeguFirstLaunch.currentRole)?'Sign out':'Switch account');"), app.count("$('#header-signout').setAttribute('aria-label',L(account?'Sign out':'Sign in'));")
    if count != 1:
        raise ValueError('Expected exactly one header access label')
    original_action = "$('#header-signout').onclick=()=>account?signOutAccount():signInAccount();"
    if app.count(original_action) != 1:
        raise ValueError('Expected exactly one header access action')
    app = app.replace(original_action, "$('#header-signout').onclick=()=>LaDeguFirstLaunch.adminAction();")
    features = original.read('assets/features.js').decode('utf-8')
    features, count = re.subn(r'^function openDeviceWorkspace\([^\n]*?\{.*?^\}', lambda match: (public_sources / 'workspace.js').read_text(encoding='utf-8'), features, flags=re.S | re.M)
    if count != 1:
        raise ValueError('Expected exactly one private workspace bootstrap')
    replacements = {
        'assets/restaurant-data.json': public_json.encode(),
        'assets/index.html': index.encode(),
        'assets/engine.js': (bootstrap + '\n' + engine).encode(),
        'assets/practice.js': app.encode(),
        'assets/app.js': (gate + '\nglobalThis.LaDeguFirstLaunch.boot(' + json.dumps(access_config) + ');\n').encode(),
        'assets/app.css': original.read('assets/app.css') + b'\n' + (public_sources / 'first-launch.css').read_bytes(),
        'assets/features.js': features.encode(),
        'assets/icon.png': (source / 'app/src/main/res/drawable-nodpi/mate_logo.png').read_bytes(),
    }
    # Verify individual private values do not survive in any published asset.
    forbidden = set()
    for key in ('october', 'november', 'december'):
        month = private[key]
        forbidden.update(str(month[field]) for field in ('filename', 'sha256') if month.get(field))
        for person in month['staff']:
            forbidden.update(str(person[field]) for field in ('id', 'name', 'salt', 'hash') if person.get(field))
    # The user explicitly requested these active names in every download.
    forbidden.difference_update(member['name'] for member in public['defaultRoster']['members'])
    entries = {}
    for item in original.infolist():
        if item.filename == 'assets/card-photos/secret-santa.jpg':
            continue
        if re.match(r'^META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|RSA|DSA|EC))$', item.filename, re.I):
            continue
        data = replacements.pop(item.filename, original.read(item.filename))
        if item.filename.startswith('assets/') and Path(item.filename).suffix in ('.js', '.json', '.html', '.css', '.svg'):
            text = data.decode('utf-8')
            for value in forbidden:
                if value in text or json.dumps(value)[1:-1] in text:
                    raise ValueError(f'Private staff value still present in {item.filename}')
        entries[item.filename] = data
    entries.update(replacements)
    if 'assets/practice.js' in original.namelist():
        raise ValueError('The source already uses practice.js; choose a different allowed gate payload URL.')
    if any(value.encode('utf-8') in data for value in (password, user_password, michalis_password) for data in entries.values()):
        raise ValueError('The plaintext password matches package content; it must not appear in the APK.')
    with zipfile.ZipFile(out / 'la-degu-unsigned.apk', 'w', compression=zipfile.ZIP_DEFLATED) as target:
        for name, data in entries.items():
            target.writestr(copy.copy(original.getinfo(name)) if name in original.NameToInfo else name, data)
    # Private test input stays under ignored build/, outside the website package.
    (out / 'public-engine.js').write_text(engine, encoding='utf-8')
    (out / 'public-app.js').write_text(app, encoding='utf-8')
    (out / 'public-menu.json').write_text(public_json, encoding='utf-8')
    (out / 'first-launch-source.cjs').write_text(gate, encoding='utf-8')
    (out / 'first-launch-verifier.json').write_text(json.dumps(access_config), encoding='utf-8')
    verifier_file.write_text(json.dumps(access_config), encoding='utf-8')
    report = {'sourceApkSha256': hashlib.sha256(source_apk_bytes).hexdigest(), 'menuPages': len(public['menuPages']), 'historicalMonthsIncluded': 0, 'staffIncluded': len(public['defaultRoster']['members']), 'defaultRosterIncluded': True, 'sourceFilesIncluded': False, 'privateValueChecks': len(forbidden), 'nativeDexUnchanged': all(original.read(name) == data for name, data in entries.items() if name.endswith('.dex')), 'firstLaunchPassword': True}
    (out / 'privacy-report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))
