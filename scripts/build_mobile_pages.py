"""Build static mobile app pages; optionally import artwork from an Android checkout."""
from pathlib import Path
import html
import shutil
import sys
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'media/mobile-apps'
ASSETS.mkdir(parents=True, exist_ok=True)
# Display name, Android module, availability.
CATEGORIES = {
    'Tools': [('Tasks','taskmate',1),('Calendar','calendarmate',1),('Notepad','notemate',1),('Calculator','calcmate',1),('Clock','clockmate',1),('Finance','financemate',1),('Steganography','steganomate',1),('Passwords','passwordmate',1),('QR','qrmate',1),('Secretary','secretary',0),('Chat','chatmate',0),('La Degu','la-degu',1)],
    'Hobbies': [('Cinema','cinema',1),('Music','musicmate',1),('Videos','videomate',1),('Photos','photomate',1),('Library','librarymate',1),('Fitness','fitnessmate',0),('Recipes','recipemate',1),('Music Composition','scoremate',0),('Chef Coach','chefcoach',0),('Cook Mate','cookandgather',0),('Choreography','choreo',0)],
    'Travel': [('Weather','weathermate',1),('Flight Radar','flightmate',1),('Translate','translatemate',1),('Map','mapmate',1),('Flights','flightsearch',0),('VPN','vpnmate',0)],
    'Games': [('Tic Tac Toe','tictactoemate',1),('Sudoku','sudokumate',1),('Hangman','hangmanmate',1),('Dice Roller','dicemate',1),('Maze','mazemate',1),('Snake','snakemate',1),('Chess','chessmate',1),('Backgammon','backgammonmate',1),('Casino','casino',0),('Trivia','triviamate',0),('Vault Quest','vaultquestmate',0)],
}

def import_logo(source, module):
    res = source / ('bookmate' if module == 'librarymate' else module) / 'src/main/res'
    pngs = sorted((res / 'drawable-nodpi').glob('*.png'))
    preferred = [p for p in pngs if 'logo' in p.name or p.name in ('finance.png','flight_icon.png','calcmate_launcher_art.png')]
    if preferred:
        shutil.copyfile(preferred[0], ASSETS / f'{module}.png')
        return
    vector = res / 'drawable/launcher_logo.xml'
    if not vector.exists():
        vector = res / 'drawable/casino_icon.xml'
    tree = ET.parse(vector).getroot()
    ns = '{http://schemas.android.com/apk/res/android}'
    def attr(node, key, default=''):
        return node.get(ns + key, default)
    def convert(node):
        if node.tag == 'group':
            transform = f'translate({attr(node,"translateX","0")} {attr(node,"translateY","0")}) scale({attr(node,"scaleX","1")} {attr(node,"scaleY","1")})'
            return f'<g transform="{transform}">' + ''.join(convert(c) for c in node) + '</g>'
        if node.tag != 'path':
            raise ValueError(f'Unsupported vector element: {node.tag}')
        attrs = {'d':attr(node,'pathData'), 'fill':attr(node,'fillColor','none')}
        for android, svg in [('strokeColor','stroke'),('strokeWidth','stroke-width'),('strokeLineCap','stroke-linecap'),('strokeLineJoin','stroke-linejoin')]:
            if attr(node,android): attrs[svg] = attr(node,android)
        for key in ('fill','stroke'):
            if attrs.get(key) == '#00000000': attrs[key] = 'none'
        return '<path ' + ' '.join(f'{k}="{html.escape(v)}"' for k,v in attrs.items()) + '/>'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {attr(tree,"viewportWidth")} {attr(tree,"viewportHeight")}">' + ''.join(convert(c) for c in tree) + '</svg>'
    (ASSETS / f'{module}.svg').write_text(svg, encoding='utf-8')

if len(sys.argv) > 1:
    for apps in CATEGORIES.values():
        for _, module, _ in apps: import_logo(Path(sys.argv[1]), module)

def icon(name, paths):
    (ASSETS / f'{name}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="24" fill="#e6f3ff"/><g fill="none" stroke="#0081eb" stroke-width="4" stroke-linecap="round" stroke-linejoin="round">{paths}</g></svg>', encoding='utf-8')

icon('mobile-apps', '<rect x="30" y="12" width="40" height="76" rx="8"/><path d="M43 21h14M46 78h8"/><rect x="39" y="34" width="7" height="7" rx="1"/><rect x="54" y="34" width="7" height="7" rx="1"/><rect x="39" y="49" width="7" height="7" rx="1"/><rect x="54" y="49" width="7" height="7" rx="1"/>')
icon('tools', '<path d="M34 32V22h32v10M18 45h64M43 45v11h14V45"/><rect x="18" y="32" width="64" height="46" rx="7"/>')
icon('hobbies', '<path d="M28 66V29l48-9v38M28 40l48-9"/><ellipse cx="20" cy="69" rx="8" ry="6"/><ellipse cx="68" cy="61" rx="8" ry="6"/>')
icon('travel', '<circle cx="50" cy="50" r="32"/><ellipse cx="50" cy="50" rx="15" ry="32"/><path d="M18 50h64M23 33h54M23 67h54"/>')
icon('games', '<path d="M32 34h36c10 0 20 34 13 40-7 6-16-9-22-9H41c-6 0-15 15-22 9-7-6 3-40 13-40Z M28 48h16M36 40v16M63 47h1M72 55h1"/>')

def image(name, alt):
    ext = 'png' if (ASSETS / f'{name}.png').exists() else 'svg'
    packaged = ROOT / 'mobile-apps' / alt.lower().replace(' ', '-') / f'logo.{ext}'
    url = '/' + packaged.relative_to(ROOT).as_posix() if packaged.exists() else f'/media/mobile-apps/{name}.{ext}'
    return f'<img class="app-logo" src="{url}" alt="{html.escape(alt)} logo" width="100" height="100">'

def app_url(category, name):
    return f'/mobile-app-categories/{category.lower()}/{name.lower().replace(" ", "-")}/'

portfolio = (ROOT / 'index.html').read_text(encoding='utf-8')
header = portfolio[portfolio.index('<header>'):portfolio.index('</header>') + 9].replace('href="#', 'href="/#').replace('src="./', 'src="/').replace(' aria-current="page"', '')
footer = portfolio[portfolio.index('<footer>'):portfolio.index('</footer>') + 9]
category_cards, dialogs = [], []
for category, apps in CATEGORIES.items():
    slug = category.lower()
    category_cards.append(f'<article class="projects-card">{image(slug, category)}<h2 class="title">{category}</h2><p class="description">{", ".join(a[0] for a in apps)}</p><div class="project-buttons"><button type="button" class="btn" data-category="{slug}" aria-haspopup="dialog" aria-controls="{slug}-dialog">Apps</button></div></article>')
    cards = []
    for name, module, ready in apps:
        label = 'Open'
        tooltip = 'Downloads will be added soon.' if ready else f'{name} is under development.'
        kind = 'download'
        url = app_url(category, name)
        cards.append(f'<article class="app-card" aria-label="{name}"><a class="app-detail-link" href="{url}" aria-label="View {name}">{image(module,name)}<h2 class="app-name">{name}</h2></a><a class="btn {kind}" href="{url}" aria-label="{name}: {label}">{label}</a></article>')
    dialogs.append(f'<dialog class="apps-dialog" id="{slug}-dialog" aria-label="{category} apps"><div class="dialog-content"><button type="button" class="dialog-close" aria-label="Close {category} apps">&times;</button><div class="modal-apps">{"".join(cards)}</div></div></dialog>')
    directory = ROOT / 'mobile-app-categories' / slug
    (directory / 'index.html').write_text(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=/mobile-app-categories/#{slug}"><title>MK | {category}</title></head><body><a href="/mobile-app-categories/#{slug}">Open {category} apps</a></body></html>', encoding='utf-8')
page = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Explore mobile apps by Michalis Karatsioris.">
<title>MK | Mobile Apps</title><link rel="icon" href="/media/favicon.ico">
<link rel="stylesheet" href="/css/index.css"><link rel="stylesheet" href="/css/mobile-apps.css"></head>
<body class="mobile-app-pages">{header}
<main><section class="container projects-section"><div class="projects-title"><h1 class="title">Mobile Apps</h1></div>
<div class="projects-cards category-cards">{''.join(category_cards)}</div></section></main>
{''.join(dialogs)}{footer}<script src="/js/index.js"></script><script src="/js/mobile-apps.js"></script><script src="https://kit.fontawesome.com/a595256187.js" crossorigin="anonymous"></script></body></html>'''
(ROOT / 'mobile-app-categories/index.html').write_text(page, encoding='utf-8')

metadata = json.loads((ROOT / 'scripts/mobile_app_metadata.json').read_text(encoding='utf-8'))
descriptions = {
    'La Degu': 'A minimal workspace for restaurant routines: view personal schedules, access kitchen station checklists, and create and browse personal recipes. Use Settings for Zooming, Downloading offline translation, and Google Calendar syncing.',
    'Tasks': 'Organize your day with named task lists, notes and priorities. Swipe task rows to scroll and use the grip on the left to drag tasks into order. Search, filter, mark tasks complete, and keep a local backup.',
    'Calendar': 'Plan events with Schedule, Day, Week, Month, Year and Decade views. Choose dates from an enlarged full-month popup that shows all six week rows together and adapts to rotation. When deleting a repeating event, choose this occurrence, this and following events, or the whole series; past occurrences are preserved when deleting future events. Local exclusions survive saving and reopening. Connected writable calendars use Android recurrence exceptions and series limits. Public holidays, reminders and duplicate detection remain available.',
    'Notepad': 'Write notes with centered Save and Cancel icons above the title line. Double-tap a note to edit, or long-press its text for normal selection and copying. The note body has no clear-text button. Saving preserves its folder.',
    'Calculator': 'Work through everyday calculations with a dedicated calculator.',
    'Clock': 'Open directly to Alarms. Tap anywhere on an alarm card to edit it; save or cancel using the top-corner controls. Labels are optional. World Clock entries use individual cards. Multiple alarm times, ringtones, Stopwatch, Timer and Pomodoro remain available offline.',
    'Finance': 'Organize your personal finances and keep track of income and expenses.',
    'Steganography': 'Explore hiding and retrieving messages within images.',
    'Passwords': 'Keep your passwords together in a local encrypted vault.',
    'QR': 'Scan and create QR codes from your phone.',
    'Secretary': 'Record speech, edit transcripts and generate on-device extractive summaries. Keep drafts and saved speeches on this device, search titles and transcripts, and share a speech through Android or copy its text.',
    'Chat': 'Exchange messages with paired devices over Bluetooth, or open your phone’s messaging app.',
    'Cinema': 'Discover films with movie information and artwork from TMDB. Choose one or two movie cards per row.',
    'Music': 'Organize playlists in nested folders with drag-and-drop. Browse a cached Internal Storage tree and import whole folders using grouped database writes. Add songs keeps navigation flush with the bottom edge while the song list scrolls above it. Android media-session controls support compatible connected smartwatches and headsets. Mix using the two- or five-deck DJ views.',
    'Videos': 'Discover indexed videos and FLV files in shared and removable storage after Android file-access permission. Long-press a card to select multiple videos using accent-colored circles, with borderless red trash and white cancel controls. Removing saved references preserves originals; device deletion uses Android consent. Playback codec support depends on the device.',
    'Photos': 'Browse accessible device photos, organize saved references in folders and open photos in a carousel. Long-press a card to select multiple photos using accent-colored circles; use the red trash icon to delete or the white X to cancel selection. Removing saved references preserves originals, while device deletion uses Android consent.',
    'Library': 'Browse local PDFs with the file menu inside each card. Edit names, authors, notes and folders; deleting a library reference moves it to Bin and preserves the original device file. Folders opens the folder grid, with a bottom-right + and individual folder menus.',
    'Fitness': 'Organize your fitness activities and workout routines.',
    'Recipes': 'Browse compact recipes with centered titles, colored station tags and centered horizontal menu dots. Add and edit recipes using a centered title, light green save tick and red delete icon; tap outside to cancel. Ingredient quantities have no clear button. Manage ingredient categories and tap table cells to edit. Private Event reproduces the provided ingredient-cost and pricing tables with remembered pinch zoom, rotation adjustment, local saving and PDF export.',
    'Music Composition': 'Work with musical scores, imported PDF references and markup.',
    'Chef Coach': 'Explore cooking lessons and keep track of your lesson progress.',
    'Cook Mate': 'Plan cooking gatherings and manage invitations and guest responses.',
    'Choreography': 'Organize choreography notebooks and imported musical scores.',
    'Weather': "Check current weather, a live clock in the selected city's time zone, and seven-day forecasts worldwide. Reopen instantly to your last saved forecast with the current local time. Use the city button to revisit your newest-first city search history.",
    'Flight Radar': 'Explore flight tracking from your phone.',
    'Translate': 'Translate text between languages.',
    'Map': 'Explore locations and find your way with a mobile map.',
    'Flights': 'Save flight searches and open live flight results from providers in your browser.',
    'VPN': 'Connect to your own configured VPN server with a WireGuard tunnel.',
    'Tic Tac Toe': 'Play the classic three-in-a-row game against the computer or another player on the same device.',
    'Sudoku': 'Challenge your logic with number-placement puzzles.',
    'Hangman': 'Guess the hidden word, or let another player choose a secret word for you.',
    'Dice Roller': 'Roll virtual dice for games and everyday random choices.',
    'Maze': 'Find your way through a maze and work toward the exit.',
    'Snake': 'Guide the snake around the board in this classic arcade game.',
    'Chess': 'Play chess against the computer or another player on the same device.',
    'Backgammon': 'Play Portes, Plakoto and Fevga on a naturally proportioned wooden board with animated dice and 180-degree rotation. After playing, answer Finished? with Yes or Not yet beneath the board. Keep the turn and undo moves until you confirm, before the next human or CPU rolls.',
    'Casino': 'Play Blackjack, Poker and Roulette with practice chips on your device.',
    'Trivia': 'Test your knowledge with trivia questions.',
    'Vault Quest': 'Explore a puzzle adventure from your phone.',
}
download_catalog = {}
for category, apps in CATEGORIES.items():
    for name, module, ready in apps:
        data = metadata.get('bookmate' if module == 'librarymate' else module, {})
        slug = name.lower().replace(' ', '-')
        download_catalog[slug] = data.get('apk') if ready else None
        version = html.escape(data.get('version') or '—')
        downloads = '0'
        apk_file = ROOT / data['apk'].lstrip('/') if data.get('apk') else None
        size = f'{apk_file.stat().st_size / 1_000_000:.2f} MB' if apk_file and apk_file.is_file() else None
        stat_lines = [f'<div><dt>Version</dt><dd>{version}</dd></div>'] if ready else []
        if size:
            stat_lines.append(f'<div><dt>Size</dt><dd>{size}</dd></div>')
        if ready:
            stat_lines.append(f'<div><dt>Downloads</dt><dd data-download-count="{slug}" aria-live="polite">{downloads}</dd></div>')
        stats = '<dl class="app-stats">' + ''.join(stat_lines) + '</dl>' if stat_lines else ''
        updated = html.escape(data.get('updated') or 'Not released yet')
        shots = []
        for i in range(3 if data.get('screenshotsEnabled', True) else 0):
            available = data.get('screenshots', [])
            if i < len(available):
                shots.append(f'<figure class="screenshot"><img src="{available[i]}" alt="{name} screenshot {i+1}" loading="lazy" width="360" height="720"></figure>')
            else:
                shots.append(f'<figure class="screenshot screenshot-placeholder" aria-label="{name} screenshot {i+1} not available"><span>Screenshot {i+1}</span><span>Coming soon</span></figure>')
        screenshot_section = ('<section class="app-screenshots" aria-label="' + html.escape(name) + ' screenshots">' + ''.join(shots) + '</section>') if data.get('screenshotsEnabled', True) else ''
        url = app_url(category, name)
        download_label = 'Download' if ready else 'Under development'
        download_disabled = '' if ready else ' disabled'
        action_icon = '<svg class="button-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/></svg>' if ready else '<svg class="button-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h10M7 21h10M8 3v4l8 10v4M16 3v4L8 17v4"/></svg>'
        share_icon = '<svg class="button-icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m9 10 6-4m-6 8 6 4"/></svg>'
        if ready:
            apk = data.get('apk')
            if not apk or not (ROOT / apk.lstrip('/')).is_file():
                raise ValueError(f'{name}: missing APK for Download button')
            else:
                download_control = f'<a class="btn download-button" href="/api/app-downloads?app={slug}&amp;download=1" download>{action_icon}<span>Download</span></a>'
        else:
            download_control = f'<button class="btn download-button" type="button" disabled>{action_icon}<span>Under development</span></button>'
        about = html.escape(descriptions[name])
        detail = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{about}"><title>MK | {name}</title>
<link rel="canonical" href="https://www.michaliskaratsioris.com{url}"><link rel="icon" href="/media/favicon.ico">
<link rel="stylesheet" href="/css/index.css"><link rel="stylesheet" href="/css/mobile-apps.css"><link rel="stylesheet" href="/css/app-details.css"></head>
<body class="mobile-app-pages">{header}<main class="app-detail container">
<a class="app-back" href="/mobile-app-categories/#{category.lower()}" aria-label="Back to {category} apps"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 4-6 6 6 6M3 10h11a7 7 0 0 1 7 7v3"/></svg></a>
<section class="detail-hero" aria-labelledby="app-title"><div class="detail-information"><h1 id="app-title">{name}</h1>
{stats}
<div class="detail-actions">{download_control}<button class="btn share-button" type="button" data-share>{share_icon}<span>Share</span></button></div><p class="share-feedback" role="status" aria-live="polite"></p></div>{image(module,name)}</section>
{screenshot_section}
<section class="app-about" aria-labelledby="about-title"><h2 id="about-title">About</h2><p>{about}</p><div class="updated-on"><h3>Updated on</h3><p>{updated}</p></div></section>
</main>{footer}<script src="/js/index.js"></script><script src="/js/app-details.js"></script><script src="https://kit.fontawesome.com/a595256187.js" crossorigin="anonymous"></script></body></html>'''
        destination = ROOT / url.strip('/')
        destination.mkdir(parents=True, exist_ok=True)
        (destination / 'index.html').write_text(detail, encoding='utf-8')

catalog_path = ROOT / 'netlify/lib/download-catalog.json'
catalog_path.parent.mkdir(parents=True, exist_ok=True)
catalog_path.write_text(json.dumps(download_catalog, indent=2) + '\n', encoding='utf-8')
