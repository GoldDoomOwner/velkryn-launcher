"""Makes the game folder: gets the mods from Modrinth, checks each one, and adds Velkryn Client."""
import hashlib, json, os, shutil, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
import settings
from paths import *

HOSTS = {'cdn.modrinth.com'}
AGENT = {'User-Agent': 'velkryn-launcher'}
NOT_COPIED = ('poly', 'oneconfig', 'essential', 'hotwire', 'evergreen', 'keyframe', 'smartsearch')
working = threading.Lock()


def ready():
    return MODS.is_dir()


def get(file, target):
    if urlparse(file['url']).netloc not in HOSTS or not urlparse(file['url']).scheme == 'https':
        raise ValueError('That address is not on the list: ' + file['url'])
    if target.exists() and hashlib.sha512(target.read_bytes()).hexdigest() == file['sha512']:
        return
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(file['url'], headers=AGENT), timeout=30) as answer:
                data = answer.read()
            break
        except OSError:
            if attempt == 2:
                raise RuntimeError(f'Could not download {target.name}. Check your internet and try again.')
    if hashlib.sha512(data).hexdigest() != file['sha512']:
        raise RuntimeError(f'{target.name} is not the file it should be, so nothing was installed.')
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_name(target.name + '.part')
    temp.write_bytes(data)
    temp.replace(target)


def install(progress):
    """Can be run again after it was interrupted: the mods folder only appears once all of it is there."""
    if ready() or not working.acquire(blocking=False):
        return
    try:
        files = json.loads((APP / 'pack.json').read_text())
        fresh, done = GAME / 'mods.new', 0
        with ThreadPoolExecutor(6) as pool:
            places = [fresh / os.path.basename(f['path']) if f['path'].startswith('mods/') else GAME / 'shaderpacks' / os.path.basename(f['path']) for f in files]
            for _ in pool.map(get, files, places):
                done += 1
                progress(done, len(files))
        for jar in (APP / 'client').glob('*.jar'):
            shutil.copy2(jar, fresh / jar.name)
        bring_over()
        for name in ('saves', 'resourcepacks', 'shaderpacks'):
            (GAME / name).mkdir(parents=True, exist_ok=True)
        (PRISM / 'icons').mkdir(parents=True, exist_ok=True)
        shutil.copy2(UI / 'icon.png', PRISM / 'icons/velkryn.png')
        settings.apply_instance(settings.save({}))
        fresh.rename(MODS)
    finally:
        working.release()


def bring_over():
    """Video settings, servers and mod settings from OneClient, where it is installed."""
    for name in ('options.txt', 'servers.dat'):
        if (OLD_GAME / name).exists() and not (GAME / name).exists():
            shutil.copy2(OLD_GAME / name, GAME / name)
    if (OLD_GAME / 'config').is_dir() and not (GAME / 'config').exists():
        shutil.copytree(OLD_GAME / 'config', GAME / 'config', ignore=lambda _, names: [n for n in names if n.lower().startswith(NOT_COPIED)])
