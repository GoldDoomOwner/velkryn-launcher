"""Starts the game through Prism, and finds out how it is doing."""
import base64, gzip, json, os, shutil, signal, struct, subprocess, time
if os.name == 'nt':
    import psutil
from pathlib import Path
import settings
from paths import *

started = 0.0
prism = None


def log_file():
    return game_folder() / 'logs/latest.log'


def pid(profiles=None):
    """The game itself, told from other Minecrafts by the folder it runs in."""
    places = [p / 'minecraft' for p in profiles or [instance()]]
    if WINDOWS:
        for program in psutil.process_iter(['name']):
            try:
                if (program.info['name'] or '').lower() in ('java.exe', 'javaw.exe') and Path(program.cwd()) in places:
                    return program.pid
            except (psutil.Error, OSError):
                pass
        return None
    for entry in Path('/proc').iterdir():
        if entry.name.isdigit():
            try:
                if Path(os.readlink(entry / 'cwd')) in places and 'java' in os.path.basename(os.readlink(entry / 'exe')):
                    return int(entry.name)
            except OSError:
                pass
    return None


def log(lines=400):
    try:
        with log_file().open('rb') as file:
            file.seek(max(0, os.fstat(file.fileno()).st_size - 200_000))
            return file.read().decode('utf-8', 'replace').splitlines()[-lines:]
    except OSError:
        return []


def fresh_log():
    try:
        return log_file().stat().st_mtime >= started
    except OSError:
        return False


def status():
    """off, preparing (Prism is working), loading (Java is up), running, or failed."""
    global started
    if pid():
        ready = fresh_log() and any('Sound engine started' in line for line in log(4000))
        return 'running' if ready or not started else 'loading'
    if prism and prism.poll() is None:
        return 'preparing' if not (fresh_log() and time.time() - started > 20) else 'off'
    return 'off'


def account():
    """Only the name and the face are taken from Prism's account file; the sign-in itself stays Prism's business."""
    try:
        accounts = json.loads((PRISM / 'accounts.json').read_text())['accounts']
        if not accounts:
            return None
        one = next((a for a in accounts if a.get('active')), accounts[0])
        profile = one.get('profile') or {}
        return {'name': profile.get('name') or 'Signed in', 'skin': face(profile.get('skin') or {})}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def face(skin):
    data = skin.get('data') or ''
    try:
        return 'data:image/png;base64,' + data if base64.b64decode(data).startswith(b'\x89PNG') else ''
    except ValueError:
        return ''


def prism_program():
    places = [PRISM.parent / 'PrismLauncher/prismlauncher.exe', Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs/PrismLauncher/prismlauncher.exe',
              Path(os.environ.get('ProgramFiles', '')) / 'PrismLauncher/prismlauncher.exe'] if WINDOWS else []
    return shutil.which('prismlauncher') or next((str(p) for p in places if p.is_file()), None)


def command(*more):
    # A folder of its own is only used in tests.
    return [prism_program(), *(['-d', str(PRISM)] if os.environ.get('VELKRYN_PRISM') else []), *more]


def open_prism():
    if not prism_program():
        raise RuntimeError('Prism Launcher is not installed.')
    settings.apply_instance(settings.load())
    subprocess.Popen(command(), start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def play(world=None, server=None):
    global started, prism
    if status() != 'off':
        return
    if not prism_program():
        raise RuntimeError('Prism Launcher is not installed.')
    now = settings.load()
    settings.apply_instance(now)
    settings.apply_options(now)
    line = command('--launch', instance().name)
    # 1.12.2 can't go straight into a world.
    if world and not is_forge(about(instance())['mc']):
        line += ['--world', world]
    elif server:
        line += ['--server', server]
    started = time.time()
    prism = subprocess.Popen(line, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def stop():
    if game := pid():
        os.kill(game, signal.SIGTERM)


class Nbt:
    def __init__(self, data):
        self.data, self.at = data, 0

    def take(self, kind):
        size = struct.calcsize('>' + kind)
        value = struct.unpack_from('>' + kind, self.data, self.at)[0]
        self.at += size
        return value

    def text(self):
        size = self.take('H')
        self.at += size
        return self.data[self.at - size:self.at].decode('utf-8', 'replace')

    def value(self, tag):
        if tag in (1, 2, 3, 4, 5, 6):
            return self.take('bhiqfd'[tag - 1])
        if tag == 8:
            return self.text()
        if tag in (7, 11, 12):
            return [self.take({7: 'b', 11: 'i', 12: 'q'}[tag]) for _ in range(self.take('i'))]
        if tag == 9:
            inner = self.take('b')
            return [self.value(inner) for _ in range(self.take('i'))]
        if tag == 10:
            out = {}
            while inner := self.take('b'):
                name = self.text()
                out[name] = self.value(inner)
            return out
        raise ValueError(f'tag {tag}')

    def root(self):
        tag = self.take('b')
        self.text()
        return self.value(tag)


def servers():
    try:
        found = Nbt((game_folder() / 'servers.dat').read_bytes()).root().get('servers', [])
        return [{'name': s.get('name', ''), 'ip': s['ip'], 'icon': 'data:image/png;base64,' + s['icon'] if s.get('icon') else ''}
                for s in found if s.get('ip') and not s.get('hidden')]
    except (OSError, ValueError, struct.error, KeyError):
        return []


def worlds():
    out = []
    for source, folder in (('velkryn', game_folder() / 'saves'), ('oneclient', OLD_GAME / 'saves')):
        for path in folder.iterdir() if folder.is_dir() else ():
            level = path / 'level.dat'
            if not level.exists():
                continue
            try:
                data = Nbt(gzip.decompress(level.read_bytes())).root()['Data']
            except (OSError, ValueError, KeyError, struct.error, EOFError):
                data = {}
            icon = path / 'icon.png'
            out.append({'folder': path.name, 'name': data.get('LevelName') or path.name, 'from': source,
                        'played': data.get('LastPlayed', 0), 'mode': ['Survival', 'Creative', 'Adventure', 'Spectator'][data.get('GameType', 0) % 4],
                        'icon': 'data:image/png;base64,' + base64.b64encode(icon.read_bytes()).decode() if icon.exists() else ''})
    mine = {w['folder'] for w in out if w['from'] == 'velkryn'}
    return sorted((w for w in out if w['from'] == 'velkryn' or w['folder'] not in mine), key=lambda w: (w['from'] != 'velkryn', -w['played']))


def copy_world(folder):
    if folder not in [w['folder'] for w in worlds() if w['from'] == 'oneclient']:
        raise ValueError('That world is not there any more.')
    temp = game_folder() / 'saves' / f'.copying-{folder}'
    shutil.rmtree(temp, ignore_errors=True)
    shutil.copytree(OLD_GAME / 'saves' / folder, temp, ignore=shutil.ignore_patterns('session.lock'))
    temp.rename(temp.with_name(folder))
