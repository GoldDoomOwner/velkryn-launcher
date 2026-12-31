"""The launcher's own settings, and writing them into the Prism instance and the game's options."""
import json, os, re, shutil
from paths import *

def total_memory():
    if WINDOWS:
        import psutil
        return psutil.virtual_memory().total // 2**20
    return os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') // 2**20


def most_memory():
    return max(2048, min(8192, total_memory() * 55 // 100 // 256 * 256))


DEFAULTS = {'profile': MAIN, 'memory': max(2048, min(4096, round(total_memory() / 3 / 256) * 256)), 'preset': 'max', 'distance': 12, 'power': True, 'gamemode': True, 'save_memory': True, 'updates': True, 'rust': False, 'accent': '#4c6fff'}
# What each preset sets in Minecraft's options.txt. "keep" changes nothing.
FAST = {'enableVsync': 'false', 'maxFps': '260', 'renderClouds': '"false"', 'cutoutLeaves': 'false', 'improvedTransparency': 'false',
        'biomeBlendRadius': '0', 'entityShadows': 'false', 'entityDistanceScaling': '0.75', 'particles': '1',
        'weatherRadius': '3', 'chunkSectionFadeInTime': '0.0', 'menuBackgroundBlurriness': '5', 'graphicsPreset': '"custom"'}
PRESETS = {
    'max': dict(FAST, mipmapLevels='2', particles='2', entityDistanceScaling='0.5'),
    'balanced': dict(FAST, mipmapLevels='4', biomeBlendRadius='1', renderClouds='"fast"', entityDistanceScaling='1.0'),
    'keep': {}}
FLAGS = ['-XX:+UseStringDeduplication', '-XX:+PerfDisableSharedMem',
         '-XX:MaxGCPauseMillis=25', '-XX:G1HeapRegionSize=4M', '-XX:+DisableExplicitGC']


def load():
    try:
        return DEFAULTS | json.loads(SETTINGS.read_text())
    except (OSError, ValueError):
        return dict(DEFAULTS)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.new')
    temp.write_text(text, encoding='utf-8')
    temp.replace(path)


def save(changes):
    now = load()
    for key, value in changes.items():
        if key in DEFAULTS and type(value) is type(DEFAULTS[key]):
            now[key] = value
    now['memory'] = max(1536, min(most_memory(), now['memory']))
    now['distance'] = max(2, min(32, now['distance']))
    if now['preset'] not in PRESETS:
        now['preset'] = 'max'
    if not re.fullmatch('#[0-9a-f]{6}', now['accent']):
        now['accent'] = DEFAULTS['accent']
    write(SETTINGS, json.dumps(now, indent=2))
    return now


# 1.12.2 has other settings.
OLD = {'max': {'enableVsync': 'false', 'maxFps': '260', 'fancyGraphics': 'false', 'ao': '0', 'renderClouds': 'false', 'particles': '2', 'entityShadows': 'false', 'mipmapLevels': '2'},
       'balanced': {'enableVsync': 'false', 'maxFps': '260', 'fancyGraphics': 'false', 'ao': '1', 'renderClouds': 'fast', 'particles': '1', 'entityShadows': 'false', 'mipmapLevels': '4'}, 'keep': {}}


def java(version=25):
    """The launcher's own Java, if it has that one. Without it Prism gets the Java the game asks for."""
    return next((str(found) for found in sorted(JAVA.glob(f'*-{version}*/bin/java' + '.exe' * WINDOWS))), None)


def apply_options(now):
    mc = about(instance())['mc']
    values = dict((OLD if is_forge(mc) else PRESETS)[now['preset']])
    if values:
        values.update({'renderDistance': str(now['distance'])} | ({} if is_forge(mc) else {'simulationDistance': str(max(5, min(now['distance'], 8)))}))
    path = game_folder() / 'options.txt'
    # The version tells the game which Minecraft these settings are from, or it would take them for old ones to translate.
    lines = path.read_text(encoding='utf-8', errors='replace').splitlines() if path.exists() else [f'version:{VERSIONS[mc][1]}']
    out = []
    for line in lines:
        key = line.split(':', 1)[0]
        out.append(f'{key}:{values.pop(key)}' if key in values else line)
    write(path, '\n'.join(out + [f'{key}:{value}' for key, value in values.items()]) + '\n')


def screen_program():
    """1.12.2 asks the program xrandr for the size of the screen, and crashes on a Linux without it. This one answers in its place."""
    wide, high = 1920, 1080
    try:
        import gi
        gi.require_version('Gdk', '4.0')
        from gi.repository import Gdk
        size = Gdk.Display.get_default().get_monitors().get_item(0).get_geometry()
        wide, high = size.width, size.height
    except Exception:
        pass
    file = DATA / 'tools/xrandr'
    write(file, f"""#!/bin/sh
echo "Screen 0: minimum 16 x 16, current {wide} x {high}, maximum 32767 x 32767"
echo "SCREEN-1 connected primary {wide}x{high}+0+0 (normal left inverted right x axis y axis) 0mm x 0mm"
echo "   {wide}x{high}      60.00*+"
""")
    # Prism puts this one in front of the game, so that the game finds the other.
    start = file.with_name('with-xrandr')
    write(start, '#!/bin/sh\nPATH="$(dirname "$0"):$PATH" exec "$@"\n')
    for each in (file, start):
        each.chmod(0o755)
    return start


def apply_instance(now, folder=None):
    folder = folder or instance()
    note = about(folder)
    forge = is_forge(note['mc'])
    own = java(8 if forge else 25)
    # Smaller objects need Java 25; an older one would not start with that flag.
    flags = ' '.join(['-XX:+UseG1GC'] + ['-XX:+UseCompactObjectHeaders'] * bool(own and not forge) + FLAGS + ['-Dvelkryn.rust=true'] * (now['rust'] and not forge))
    wrapper = 'powerprofilesctl launch -p performance --' if now['power'] and shutil.which('powerprofilesctl') else ''
    if forge and not WINDOWS and not shutil.which('xrandr'):
        wrapper = f'{screen_program()} {wrapper}'.strip()
    old = (folder / 'instance.cfg').read_text(encoding='utf-8', errors='replace') if (folder / 'instance.cfg').exists() else ''
    values = dict(line.split('=', 1) for line in old.splitlines() if '=' in line)
    values.update({'ConfigVersion': '1.3', 'InstanceType': 'OneSix', 'name': 'Velkryn' if folder.name == MAIN else 'Velkryn: ' + re.sub(r'[\\"]', '', note['name']), 'iconKey': 'velkryn',
                   'OverrideMemory': 'true', 'MinMemAlloc': str(min(1024, now['memory'])), 'MaxMemAlloc': str(now['memory']),
                   'OverrideJavaLocation': str(bool(own)).lower(), 'JavaPath': Path(own).as_posix() if own else '', 'AutomaticJava': str(not own).lower(), 'IgnoreJavaCompatibility': str(not forge or bool(own)).lower(),
                   'OverrideJavaArgs': 'true', 'JvmArgs': flags,
                   'OverridePerformance': 'true', 'EnableFeralGamemode': str(now['gamemode'] and bool(shutil.which('gamemoded'))).lower(),
                   'OverrideConsole': 'true', 'ShowConsole': 'false', 'AutoCloseConsole': 'true', 'ShowConsoleOnError': 'false',
                   # Full power for as long as the game itself runs; the old setting comes back by itself.
                   'OverrideCommands': 'true', 'WrapperCommand': wrapper})
    write(folder / 'instance.cfg', '[General]\n' + '\n'.join(f'{k}={v}' for k, v in values.items()) + '\n')
    pack = {'formatVersion': 1, 'components': [{'uid': 'net.minecraft', 'version': note['mc'], 'important': True},
                                               {'uid': 'net.minecraftforge' if forge else 'net.fabricmc.fabric-loader', 'version': note['fabric']}]}
    if not (folder / 'mmc-pack.json').exists():
        write(folder / 'mmc-pack.json', json.dumps(pack, indent=4))
