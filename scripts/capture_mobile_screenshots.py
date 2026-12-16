"""Capture real UI screens using only an explicitly selected disposable emulator."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ADB = Path(os.environ.get('LOCALAPPDATA', '')) / 'Android/Sdk/platform-tools/adb.exe'
SERIAL = 'emulator-5580'
SOURCE = Path(r'C:\Users\mkara\Desktop\Mobile-Apps\Mobile')

def adb(*args, binary=False):
    result = subprocess.run([str(ADB), '-s', SERIAL, *args], capture_output=True, timeout=90)
    if result.returncode and b'UI hierchary dumped to:' not in result.stdout + result.stderr:
        raise RuntimeError(result.stderr.decode(errors='replace') or result.stdout.decode(errors='replace'))
    return result.stdout if binary else result.stdout.decode(errors='replace').strip()

def guard():
    if not SERIAL.startswith('emulator-'):
        raise RuntimeError('Screenshots are restricted to a disposable emulator.')
    if adb('shell', 'getprop', 'ro.kernel.qemu') != '1':
        raise RuntimeError('The selected device is not an emulator.')

def dump(slug, step):
    adb('shell', 'rm', '-f', '/sdcard/portfolio-ui.xml')
    for attempt in range(3):
        try:
            adb('shell', 'uiautomator', 'dump', '/sdcard/portfolio-ui.xml')
            break
        except RuntimeError:
            if attempt == 2:
                raise
            time.sleep(.5)
    try:
        xml = adb('shell', 'cat', '/sdcard/portfolio-ui.xml')
    except RuntimeError:
        if not (ROOT / 'build/capture-helper/portfolio-dump.jar').exists():
            raise
        adb('shell', 'uiautomator', 'runtest', '/data/local/tmp/portfolio-dump.jar', '-c', 'PortfolioDump#testDump')
        xml = adb('shell', 'cat', '/data/local/tmp/portfolio-ui.xml')
    output = ROOT / 'build/screenshot-ui' / slug
    output.mkdir(parents=True, exist_ok=True)
    (output / f'{step}.xml').write_text(xml, encoding='utf-8')
    return xml

def launch(slug, package, component):
    adb('shell', 'am', 'force-stop', package)
    adb('shell', 'am', 'start', '-W', '-n', component)
    # WebViews can briefly expose the previous activity or an empty page at launch.
    for attempt in range(8):
        time.sleep(1)
        xml = dump(slug, 'initial')
        nodes = list(ET.fromstring(xml).iter('node'))
        labels = [n for n in nodes if n.get('package') == package and (n.get('text') or n.get('content-desc'))]
        if len(labels) >= 3:
            return xml
        if 'permissioncontroller' in xml:
            if any(tap_text(xml, label) for label in ('While using the app', 'Allow', 'Allow all', 'Not now')):
                continue
    raise RuntimeError(f'{slug}: app UI did not finish loading')

def capture(slug, number):
    xml = dump(slug, f'{number:02d}')
    if "System UI isn't responding" in xml:
        tap_text(xml, 'Close app')
        time.sleep(2)
        xml = dump(slug, f'{number:02d}')
    if "isn't responding" in xml or 'keeps stopping' in xml:
        raise RuntimeError(f'{slug}: refusing to publish a crash dialog')
    data = adb('exec-out', 'screencap', '-p', binary=True)
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        raise RuntimeError('The emulator did not return a PNG screenshot.')
    destination = ROOT / 'mobile-apps' / slug / 'screenshots' / f'{number:02d}.png'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    print(f'{slug}: screenshot {number} captured', flush=True)
    return xml

def raw_capture(slug, number):
    """Capture a manually inspected state, including continuously animated screens."""
    data = adb('exec-out', 'screencap', '-p', binary=True)
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        raise RuntimeError('No valid emulator screenshot returned')
    destination = ROOT / 'mobile-apps' / slug / 'screenshots' / f'{number:02d}.png'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    print(f'{slug}: manually reviewed screen {number} saved', flush=True)

def tap_text(xml, label):
    for node in ET.fromstring(xml).iter('node'):
        if label.casefold() in ((node.get('text') or '').casefold(), (node.get('content-desc') or '').casefold()):
            import re
            coords = list(map(int, re.findall(r'\d+', node.get('bounds', ''))))
            if len(coords) == 4:
                adb('shell', 'input', 'tap', str((coords[0]+coords[2])//2), str((coords[1]+coords[3])//2))
                return True
    return False

def variants(slug, xml, package, component):
    features = {
        'notepad': ['Add note'], 'calculator': ['Scientific'],
        'clock': ['Stopwatch'], 'calendar': ['Add event', 'New event'],
        'finance': ['Add transaction', 'Add'], 'fitness': ['Add exercise', 'Exercises'],
        'library': ['Add book', 'Add'], 'music': ['Add songs'],
        'videos': ['Add video', 'Add videos'], 'photos': ['Add photos'],
        'recipes': ['Add recipe', 'New recipe'], 'music-composition': ['New score'],
        'choreography': ['New choreography', 'New notebook'],
        'chess': ['Settings'], 'backgammon': ['Settings'],
        'qr': [], 'translate': ['Languages'],
    }
    if any(tap_text(xml, label) for label in features.get(slug, [])):
        time.sleep(.5)
        capture(slug, 2)
        adb('shell', 'input', 'keyevent', 'KEYCODE_BACK')
        xml = launch(slug, package, component)
        if not tap_text(xml, 'Menu'):
            raise RuntimeError(f'{slug}: could not find the menu for the third screen')
        capture(slug, 3)
    else:
        if not tap_text(xml, 'Menu'):
            raise RuntimeError(f'{slug}: could not find a second screen')
        xml = capture(slug, 2)
        if not tap_text(xml, 'About'):
            raise RuntimeError(f'{slug}: could not find the About screen')
        capture(slug, 3)

def initialize(category):
    guard()
    manifest = json.loads((ROOT / 'mobile-apps/manifest.json').read_text(encoding='utf-8'))
    catalog = {a['slug']:a for a in json.loads((SOURCE / 'catalog.json').read_text(encoding='utf-8-sig'))}
    adb('shell', 'input', 'keyevent', 'KEYCODE_WAKEUP')
    adb('shell', 'wm', 'dismiss-keyguard')
    adb('shell', 'settings', 'put', 'system', 'screen_off_timeout', '2147483647')
    adb('shell', 'settings', 'put', 'global', 'window_animation_scale', '0')
    adb('shell', 'settings', 'put', 'global', 'transition_animation_scale', '0')
    adb('shell', 'settings', 'put', 'global', 'animator_duration_scale', '0')
    adb('shell', 'cmd', 'statusbar', 'add-tile', 'com.android.systemui/.qs.tiles.BatterySaverTile')
    for item in manifest:
        target = ROOT / item['folder']
        info = json.loads((target / 'app.json').read_text(encoding='utf-8'))
        if info['category'].lower() != category.lower() or info['title'] == 'Tasks':
            continue
        slug = target.name
        if all((target / f'screenshots/{i:02d}.png').exists() for i in range(1,4)):
            continue
        if slug == 'passwords':
            print('passwords: native screen capture is protected; requires browser UI capture', flush=True)
            continue
        apk = info.get('apk')
        if not apk:
            print(f'{slug}: APK missing', flush=True)
            continue
        package = catalog[info['module']]['applicationId']
        installed = adb('install', '-r', str(ROOT / apk.lstrip('/')))
        if 'Success' not in installed:
            raise RuntimeError(installed)
        component = adb('shell', 'cmd', 'package', 'resolve-activity', '--brief', package).splitlines()[-1]
        try:
            xml = launch(slug, package, component)
        except RuntimeError as error:
            print(f'NEEDS REVIEW: {error}', flush=True)
            continue
        # Native calendar/media apps can ask for permissions on first launch.
        for _ in range(3):
            if any(tap_text(xml, label) for label in ('While using the app', 'Allow', 'Allow all', 'Not now')):
                time.sleep(.5)
                xml = dump(slug, 'initial')
            else:
                break
        xml = capture(slug, 1)
        try:
            variants(slug, xml, package, component)
        except RuntimeError as error:
            print(f'NEEDS REVIEW: {error}', flush=True)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('category')
    initialize(parser.parse_args().category)
