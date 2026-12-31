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
MC, FABRIC = '1.21.11', '0.20.1'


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


def about(profile):
    """What was noted down about a profile when it was made."""
    note = {'name': 'Main', 'kind': 'full', 'fabric': FABRIC, 'text': "The launcher's mods"}
    try:
        return note | json.loads((profile / MARK).read_text())
    except (OSError, ValueError, TypeError):
        return note
