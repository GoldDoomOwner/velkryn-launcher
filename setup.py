"""Makes the game folder: gets the mods from Modrinth, checks each one, and adds Velkryn Client."""
import hashlib, io, json, os, shutil, tarfile, threading, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
import platform
import settings
from paths import *

HOSTS = {'cdn.modrinth.com'}
AGENT = {'User-Agent': 'velkryn-launcher'}
NOT_COPIED = ('poly', 'oneconfig', 'essential', 'hotwire', 'evergreen', 'keyframe', 'smartsearch')
working = threading.Lock()


def ready():
    return mods_folder().is_dir()


def pack(mc=MC):
    """The launcher's mods for a version. There are none for 1.12.2."""
    file = APP / 'packs' / f'{mc}.json'
    return json.loads(file.read_text()) if file.exists() else []


def right(path, file):
    return path.is_file() and hashlib.sha512(path.read_bytes()).hexdigest() == file['sha512']


def get(file, target, known=()):
    """Downloads a file, unless it is there already or is one of the known ones. Modpacks have more than one address for a file and check those themselves."""
    if 'url' in file and (urlparse(file['url']).netloc not in HOSTS or urlparse(file['url']).scheme != 'https'):
        raise ValueError('That address is not on the list: ' + file['url'])
    if right(target, file):
        return
    urls = file.get('urls') or [file['url']]
    target.parent.mkdir(parents=True, exist_ok=True)
    if same := next((k for k in known if right(k, file)), None):
        shutil.copy2(same, target)
        return
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(urls[attempt % len(urls)], headers=AGENT), timeout=30) as answer:
                data = answer.read()
            break
        except OSError:
            if attempt == 2:
                raise RuntimeError(f'Could not download {target.name}. Check your internet and try again.')
    if hashlib.sha512(data).hexdigest() != file['sha512']:
        raise RuntimeError(f'{target.name} is not the file it should be, so nothing was installed.')
    temp = target.with_name(target.name + '.part')
    temp.write_bytes(data)
    temp.replace(target)


def install(progress):
    """Can be run again after it was interrupted: the mods folder only appears once all of it is there."""
    if ready() or not working.acquire(blocking=False):
        return
    try:
        files, place = pack(), game_folder()
        fresh, done = place / 'mods.new', 0
        with ThreadPoolExecutor(6) as pool:
            places = [fresh / os.path.basename(f['path']) if f['path'].startswith('mods/') else place / 'shaderpacks' / os.path.basename(f['path']) for f in files]
            for _ in pool.map(get, files, places):
                done += 1
                progress(done, len(files))
        shutil.copy2(client(MC), fresh)
        bring_over()
        for name in ('saves', 'resourcepacks', 'shaderpacks'):
            (place / name).mkdir(parents=True, exist_ok=True)
        icon()
        settings.apply_instance(settings.save({}))
        fresh.rename(mods_folder())
    finally:
        working.release()


# 1.12.2 only runs on Java 8, which most PCs don't have any more.
JAVA8 = {'url': 'https://github.com/adoptium/temurin8-binaries/releases/download/jdk8u514-b01/OpenJDK8U-jre_x64_' + ('windows_hotspot_8u514b01.zip' if WINDOWS else 'linux_hotspot_8u514b01.tar.gz'),
         'sha256': '24c1162da5716dc261a57544a9a97ab302f5b3bd425ebea68769a39a29af3efe' if WINDOWS else 'b3e38dc60261a548fe83d297bf6faf7880f1b84f7d48e5741f3c6f3c3021cd4d'}


def java8():
    """Gets Java 8 from Adoptium, once. On other processors Prism has to find one itself."""
    if settings.java(8) or platform.machine().lower() not in ('x86_64', 'amd64'):
        return
    try:
        with urllib.request.urlopen(urllib.request.Request(JAVA8['url'], headers=AGENT), timeout=30) as answer:
            data = answer.read()
    except OSError:
        raise RuntimeError('Could not download Java 8. Check your internet and try again.')
    if hashlib.sha256(data).hexdigest() != JAVA8['sha256']:
        raise RuntimeError('The download of Java 8 is not the file it should be, so nothing was installed.')
    fresh = DATA / 'java8.new'
    shutil.rmtree(fresh, ignore_errors=True)
    if WINDOWS:
        zipfile.ZipFile(io.BytesIO(data)).extractall(fresh)
    else:
        tarfile.open(fileobj=io.BytesIO(data)).extractall(fresh, filter='data')
    JAVA.mkdir(parents=True, exist_ok=True)
    next(fresh.iterdir()).rename(JAVA / 'jre-8')
    shutil.rmtree(fresh, ignore_errors=True)


def icon():
    (PRISM / 'icons').mkdir(parents=True, exist_ok=True)
    shutil.copy2(UI / 'icon.png', PRISM / 'icons/velkryn.png')


def bring_over():
    """Video settings, servers and mod settings from OneClient, where it is installed."""
    place = game_folder()
    for name in ('options.txt', 'servers.dat'):
        if (OLD_GAME / name).exists() and not (place / name).exists():
            shutil.copy2(OLD_GAME / name, place / name)
    if (OLD_GAME / 'config').is_dir() and not (place / 'config').exists():
        shutil.copytree(OLD_GAME / 'config', place / 'config', ignore=lambda _, names: [n for n in names if n.lower().startswith(NOT_COPIED)])
