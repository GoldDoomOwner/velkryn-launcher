"""Profiles: more game folders next to the main one, each with its own mods and worlds, and with Velkryn Client in it.
Each one is a Prism instance. The file MARK in it says that it is ours."""
import json, os, re, shutil, subprocess, zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import PurePosixPath
from urllib.parse import urlparse
import game, mods, settings, setup
from paths import *

# Where the .mrpack format allows files to come from.
PACK_HOSTS = setup.HOSTS | {'github.com', 'raw.githubusercontent.com', 'gitlab.com'}
MAKING = '.velkryn-making'
# Your own things that a new profile starts with. The key for block code by AI stays where it is.
CARRIED = ('options.txt', 'servers.dat', 'config/second-client.json', 'config/second-client-blocks.json', 'capes', 'skins')


def folders():
    """The main one first, then the others by name."""
    others = [f.parent for f in INSTANCES.glob('*/' + MARK) if f.parent.name != MAKING]
    return [INSTANCES / MAIN] + sorted(others, key=lambda f: about(f)['name'].lower())


def all_profiles():
    now = instance()
    return [{'id': f.name, 'name': about(f)['name'], 'text': about(f)['text'], 'mc': about(f)['mc'], 'mods': sum(not m.name.endswith(mods.OFF) for m in mods.files(f)),
             'on': f == now, 'main': f.name == MAIN, 'ready': mods_folder(f).is_dir()} for f in folders()]


def find(name):
    found = next((f for f in folders() if f.name == name), None)
    if not found:
        raise ValueError('That profile is not there any more.')
    return found


def use(name):
    if game.status() != 'off':
        raise RuntimeError('Close the game first, then switch profiles.')
    settings.save({'profile': find(name).name})
    game.started = 0.0


def remove(name):
    """To the trash, as there can be worlds in it."""
    folder = find(name)
    if name == MAIN:
        raise ValueError('The main profile stays.')
    if game.pid([folder]) or (folder == instance() and game.status() != 'off'):
        raise RuntimeError('Close the game first.')
    trash(folder)
    if settings.load()['profile'] == name:
        settings.save({'profile': MAIN})


def trash(folder):
    if WINDOWS:
        import ctypes
        from ctypes import wintypes

        class Work(ctypes.Structure):
            _fields_ = [('hwnd', wintypes.HWND), ('func', wintypes.UINT), ('source', wintypes.LPCWSTR), ('target', wintypes.LPCWSTR), ('flags', wintypes.WORD),
                        ('aborted', wintypes.BOOL), ('names', wintypes.LPVOID), ('title', wintypes.LPCWSTR)]
        # Delete, with undo, without questions, but with a warning where it would not fit in the bin.
        ctypes.windll.shell32.SHFileOperationW(ctypes.byref(Work(None, 3, str(folder) + '\0', None, 0x40 | 0x10 | 0x4 | 0x4000)))
    else:
        subprocess.run(['gio', 'trash', str(folder)], capture_output=True)
    if folder.exists():
        raise RuntimeError('That could not be moved to the trash, so it is still there.')


def safe(path):
    """A file from a modpack may only go inside of the game folder."""
    parts = PurePosixPath(path)
    if not parts.parts or parts.is_absolute() or '..' in parts.parts or re.search(r'[\\:\0]', path):
        raise ValueError(f'The modpack wants to put a file outside of its folder ({path[:80]}), so it was not added.')
    return Path(*parts.parts)


def read_pack(path):
    """What is in a .mrpack, once it is clear that Velkryn Client can run with it."""
    try:
        with zipfile.ZipFile(path) as pack:
            index = json.loads(pack.read('modrinth.index.json'))
        needs, listed = index['dependencies'], index['files']
        files = [{'path': f['path'], 'urls': f['downloads'], 'sha512': f['hashes']['sha512']} for f in listed
                 if (f.get('env') or {}).get('client') != 'unsupported']
        name = str(index.get('name') or Path(path).stem)
    except (OSError, KeyError, ValueError, TypeError, AttributeError, zipfile.BadZipFile):
        raise ValueError('That file is not a modpack (.mrpack), or it is damaged.')
    mc = needs.get('minecraft')
    key = 'forge' if is_forge(mc) else 'fabric-loader'
    if mc not in VERSIONS or key not in needs:
        loader = next((word for key, word in (('fabric-loader', 'Fabric'), ('neoforge', 'NeoForge'), ('forge', 'Forge'), ('quilt-loader', 'Quilt')) if key in needs), 'no mod loader')
        raise ValueError(f'That modpack is for Minecraft {needs.get("minecraft", "?")} with {loader}. Velkryn Client runs on {", ".join(v for v in VERSIONS if not is_forge(v))} with Fabric, and on 1.12.2 with Forge.')
    for file in files:
        safe(file['path'])
        file['urls'] = [u for u in file['urls'] if urlparse(u).scheme == 'https' and urlparse(u).netloc in PACK_HOSTS]
        if not file['urls']:
            raise ValueError(f'{os.path.basename(file["path"])} comes from a site that modpacks may not use, so the modpack was not added.')
    return {'name': name.strip()[:40] or 'Modpack', 'files': files, 'mods': sum(f['path'].startswith('mods/') for f in files),
            'mc': mc, 'fabric': max(FORGE if is_forge(mc) else FABRIC, str(needs[key]), key=lambda v: [int(n) for n in re.findall(r'\d+', v)])}


def client_in(folder, mc):
    """Puts the Velkryn Client for this version in a mods folder, in place of an older one, and Fabric API if there is none."""
    found = {}
    for jar in folder.glob('*.jar'):
        found.setdefault(mods.about(jar)['id'], []).append(jar)
    for old in found.get('second-client', []) + found.get('velkryn', []):
        old.unlink()
    shutil.copy2(client(mc), folder)
    if 'fabric-api' not in found and not is_forge(mc):
        api = next(f for f in setup.pack(mc) if f['path'].startswith('mods/fabric-api-'))
        setup.get(api, folder / os.path.basename(api['path']), known(api['path']))


def known(path):
    """The same file in another profile, so that it does not have to be downloaded again."""
    return [f / 'minecraft' / path for f in folders()]


def create(name, start, pack, progress, mc=MC):
    """start: 'small' (only Velkryn Client), 'full' (the launcher's mods) or 'pack' (a .mrpack). It only shows up once all of it is there."""
    name = ' '.join(str(name).split())[:40]
    if not name:
        raise ValueError('Give the profile a name.')
    if mc not in VERSIONS or start == 'full' and not setup.pack(mc):
        raise ValueError('That does not exist for this version of Minecraft.')
    if name.lower() in [about(f)['name'].lower() for f in folders()]:
        raise ValueError('There is a profile with that name already.')
    if not setup.working.acquire(blocking=False):
        raise RuntimeError('Something is being installed already. Wait until that is done.')
    fresh = INSTANCES / MAKING
    try:
        shutil.rmtree(fresh, ignore_errors=True)
        place = fresh / 'minecraft'
        for part in ('mods', 'saves', 'resourcepacks', 'shaderpacks', 'config'):
            (place / part).mkdir(parents=True)
        info = {'name': name, 'kind': start, 'mc': mc, 'fabric': FORGE if is_forge(mc) else FABRIC, 'text': 'Only Velkryn Client'}
        files = []
        if start == 'full':
            files, info['text'] = setup.pack(mc), "The launcher's mods"
            if (INSTANCES / MAIN / 'minecraft/config').is_dir():
                shutil.copytree(INSTANCES / MAIN / 'minecraft/config', place / 'config', dirs_exist_ok=True, ignore=shutil.ignore_patterns('velkryn-groq-key.txt'))
        elif start == 'pack':
            what = read_pack(pack)
            files, info['fabric'], info['mc'], info['text'] = what['files'], what['fabric'], what['mc'], what['name'] + ' modpack'
        elif start != 'small':
            raise ValueError('That is not a kind of profile.')
        progress(0, len(files) or 1)
        with ThreadPoolExecutor(6) as pool:
            work = [pool.submit(setup.get, f, place / safe(f['path']), known(f['path'])) for f in files]
            try:
                for done, one in enumerate(as_completed(work), 1):
                    one.result()
                    progress(done, len(files))
            except BaseException:
                pool.shutdown(cancel_futures=True)
                raise
        if start == 'pack':
            unpack(pack, place)
        client_in(place / 'mods', info['mc'])
        if is_forge(info['mc']):
            setup.java8()
        for part in CARRIED:
            # 1.12.2 writes its settings down in another way.
            if is_forge(info['mc']) and part != 'servers.dat':
                continue
            mine, target = INSTANCES / MAIN / 'minecraft' / part, place / part
            if mine.is_dir() and not target.exists():
                shutil.copytree(mine, target)
            elif mine.is_file() and not target.exists():
                shutil.copy2(mine, target)
        setup.icon()
        settings.write(fresh / MARK, json.dumps(info, indent=2))
        settings.apply_instance(settings.load(), fresh)
        base = 'Velkryn-' + (re.sub(r'[^A-Za-z0-9]+', '-', name).strip('-')[:32] or 'profile')
        folder, count = base, 1
        while (INSTANCES / folder).exists():
            folder, count = f'{base}-{count + 1}', count + 1
        fresh.rename(INSTANCES / folder)
        return folder
    finally:
        shutil.rmtree(fresh, ignore_errors=True)
        setup.working.release()


def unpack(path, place):
    """The settings and extra files that come inside of a modpack."""
    with zipfile.ZipFile(path) as pack:
        for top in ('overrides/', 'client-overrides/'):
            for entry in pack.infolist():
                if entry.filename.startswith(top) and not entry.is_dir():
                    target = place / safe(entry.filename[len(top):])
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with pack.open(entry) as source, target.open('wb') as out:
                        shutil.copyfileobj(source, out)
