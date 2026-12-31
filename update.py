"""Automatic updates, from the releases on GitHub. Every file is checked against the hash GitHub gives for it."""
import hashlib, io, json, os, re, shutil, sys, urllib.request, zipfile
from urllib.parse import urlparse
import game, mods, profiles, settings, setup
from paths import *

FROM = 'https://api.github.com/repos/GoldDoomOwner/velkryn-launcher/releases/latest'
FILE = 'Velkryn.Launcher.exe' if WINDOWS else 'velkryn-launcher-linux.zip'
LIMIT = 100 * 2**20
DONE = DATA / 'updated.json'


def numbers(version):
    return tuple(int(part) for part in re.findall(r'\d+', version)[:3])


def mine():
    return (APP / 'version.txt').read_text().strip()


def installed():
    """Only a launcher that was installed replaces itself, not one that is run from its source."""
    return bool(getattr(sys, 'frozen', False)) if WINDOWS else APP == (DATA / 'app').resolve()


def fetch(address, kind='application/octet-stream'):
    if urlparse(address).scheme != 'https':
        raise ValueError('Updates only come over https.')
    asked = urllib.request.Request(address, headers={'User-Agent': 'velkryn-launcher', 'Accept': kind})
    with urllib.request.urlopen(asked, timeout=30) as answer:
        data = answer.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError('The update is too big to be right.')
    return data


def check():
    """The new version, once it is in place for the next start. None when there is nothing new."""
    if not installed() or not settings.load()['updates']:
        return None
    latest = json.loads(fetch(FROM, 'application/vnd.github+json'))
    if numbers(latest['tag_name']) <= numbers(mine()):
        return None
    file = next(asset for asset in latest['assets'] if asset['name'] == FILE)
    data = fetch(file['browser_download_url'])
    if file.get('digest') != 'sha256:' + hashlib.sha256(data).hexdigest():
        raise ValueError('The update is not the file it should be.')
    place_exe(data) if WINDOWS else place_files(data)
    return latest['tag_name'].lstrip('v')


def place_exe(data):
    """A running program can't be overwritten on Windows, but it can be renamed."""
    now = Path(sys.executable)
    fresh, old = now.with_suffix('.new'), now.with_suffix('.old')
    fresh.write_bytes(data)
    old.unlink(missing_ok=True)
    now.rename(old)
    try:
        fresh.rename(now)
    except OSError:
        old.rename(now)
        raise


def place_files(data):
    """Unpacked in full first, then put over the old files. Files of your own in there, such as pictures, stay."""
    fresh = DATA / 'app.new'
    shutil.rmtree(fresh, ignore_errors=True)
    with zipfile.ZipFile(io.BytesIO(data)) as pack:
        pack.extractall(fresh)
    if not (fresh / 'app.py').is_file() or not (fresh / 'version.txt').is_file():
        raise ValueError('The update is missing parts.')
    # The version goes last: if this is interrupted, the next start does it again.
    for path in sorted(fresh.rglob('*'), key=lambda p: p.name == 'version.txt'):
        if path.is_file():
            target = APP / path.relative_to(fresh)
            target.parent.mkdir(parents=True, exist_ok=True)
            path.replace(target)
    shutil.rmtree(fresh)


def finish():
    """After an update: puts the new Velkryn Client and changed mods in the game. Switched off mods stay off."""
    if WINDOWS and installed():
        try:
            Path(sys.executable).with_suffix('.old').unlink(missing_ok=True)
        except OSError:
            pass
    there = [f for f in profiles.folders() if mods_folder(f).is_dir()]
    if not there or game.pid(there):
        return
    before = json.loads(DONE.read_text()) if DONE.exists() else None
    if before and before['version'] == mine():
        return
    packs = {mc: {os.path.basename(f['path']): f for f in setup.pack(mc) if f['path'].startswith('mods/')} for mc in VERSIONS}
    # Up to 1.4.0 there was only one list.
    old = before and (before.get('packs') or {MC: before['mods']})
    for profile in there:
        renew(profile, packs, old)
    settings.write(DONE, json.dumps({'version': mine(), 'packs': {mc: sorted(pack) for mc, pack in packs.items()}}))


def renew(profile, packs, before):
    folder, mc = mods_folder(profile), about(profile)['mc']
    jar, pack = client(mc), packs[mc]
    old = [f for f in mods.files(profile) if mods.about(f)['id'] in CLIENTS]
    off = bool(old) and all(f.name.endswith(mods.OFF) for f in old)
    fresh = folder / (jar.name + '.part')
    shutil.copy2(jar, fresh)
    for f in old:
        f.unlink()
    fresh.replace(folder / (jar.name + mods.OFF * off))
    # The mods of a modpack are its own business.
    if before and mc in before and about(profile)['kind'] == 'full':
        for name in pack.keys() - set(before[mc]):
            setup.get(pack[name], folder / name)
        for name in set(before[mc]) - pack.keys():
            for f in (folder / name, folder / (name + mods.OFF)):
                f.unlink(missing_ok=True)


def restart():
    game.subprocess.Popen([sys.executable] if WINDOWS else [sys.executable, str(APP / 'app.py')], start_new_session=True,
                          env={k: v for k, v in os.environ.items() if not k.startswith(('_PYI', '_MEI'))} | ({'PYINSTALLER_RESET_ENVIRONMENT': '1'} if WINDOWS else {}))
