"""Where everything lives, on Linux and on Windows."""
import json, os, sys
from pathlib import Path

WINDOWS = os.name == 'nt'
HOME = Path.home()
_base = Path(os.environ.get('LOCALAPPDATA', HOME / 'AppData/Local')) if WINDOWS else HOME / '.local/share'
DATA = Path(os.environ.get('VELKRYN_HOME', _base / 'VelkrynLauncher'))


def _prism():
    """The normal Prism folder, so that one sign-in counts for both, and where Prism keeps its instances."""
    folder = Path(os.environ.get('VELKRYN_PRISM') or (Path(os.environ.get('APPDATA', HOME)) if WINDOWS else Path(os.environ.get('XDG_DATA_HOME', HOME / '.local/share'))) / 'PrismLauncher')
    instances = 'instances'
    try:
        for line in (folder / 'prismlauncher.cfg').read_text(encoding='utf-8').splitlines():
            if line.startswith('InstanceDir='):
                instances = line.split('=', 1)[1].strip() or instances
    except OSError:
        pass
    return folder, folder / instances


PRISM, INSTANCES = _prism()
MAIN, MARK = 'Velkryn', 'velkryn-profile.json'
JAVA = DATA / 'java'
SETTINGS = DATA / 'launcher.json'
# Only read from, to bring over worlds, servers and settings.
OLD_GAME = HOME / '.local/share/Polyfrost/OneClient/.minecraft'
# PyInstaller unpacks the files of the Windows program to a folder of its own.
APP = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
UI = APP / 'ui'
MC, FABRIC, FORGE = '1.21.11', '0.20.1', '14.23.5.2864'
# Every Minecraft version there is a Velkryn Client for, newest first: which one of the clients it takes, and the number its options.txt starts with.
VERSIONS = {'26.4.1': ('26.4', 5141), '26.4': ('26.4', 5141), '26.3': ('26.3', 5023), '26.2': ('26.2', 4903), '26.1.2': ('26.1', 4790), '26.1.1': ('26.1', 4790), '26.1': ('26.1', 4790),
            '1.21.11': ('1.21.11', 4671), '1.12.2': ('1.12.2', 1343)}
CLIENTS = ('second-client', 'velkryn')


def instance():
    """The profile that is switched on. Goes back to the main one when it is gone."""
    try:
        name = json.loads(SETTINGS.read_text()).get('profile', MAIN)
        if (INSTANCES / name / MARK).is_file() and Path(name).name == name:
            return INSTANCES / name
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return INSTANCES / MAIN


def game_folder():
    return instance() / 'minecraft'


def mods_folder(profile=None):
    return (profile or instance()) / 'minecraft/mods'


def is_forge(mc):
    return mc == '1.12.2'


def client(mc):
    """The Velkryn Client for a version of Minecraft."""
    return APP / 'client' / f'Velkryn Client {VERSIONS[mc][0]}.jar'


def about(profile):
    """What was noted down about a profile when it was made."""
    note = {'name': 'Main', 'kind': 'full', 'mc': MC, 'fabric': FABRIC, 'text': "The launcher's mods"}
    try:
        return note | json.loads((profile / MARK).read_text())
    except (OSError, ValueError, TypeError):
        return note
