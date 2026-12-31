"""Reads the mods folder. A mod is switched off by adding .disabled to its name, as Prism does."""
import base64, json, re, zipfile
from paths import CLIENTS, mods_folder

OFF = '.disabled'
LIBRARIES = {'fabric-api', 'fabric-language-kotlin', 'architectury', 'cloth-config', 'yet_another_config_lib_v3',
             'midnightlib', 'collective', 'walksylib', 'ukulib', 'tcdcommons', 'libjf', 'fzzy_config', 'searchables',
             'resourcefulconfig', 'forgeconfigapiport', 'zconfig', 'unilib', 'creativecore'}
SPEED = {'sodium', 'lithium', 'c2me', 'immediatelyfast', 'ferritecore', 'modernfix', 'entityculling', 'scalablelux',
         'vmp', 'gnetum', 'ixeris', 'zfastnoise', 'particle_core', 'cull-fewer-leaves', 'fastershadowmapper',
         'asynclogger', 'structure_layout_optimizer', 'servercore', 'quick-pack', 'slipstream', 'sspb', 'sodium-extra',
         'obe', 'fastquit', 'fastserverpings'}
_cache = {}


def about(path):
    key = (path.name.removesuffix(OFF), path.stat().st_mtime_ns)
    if key in _cache:
        return _cache[key]
    info = {'id': path.stem, 'name': path.name.removesuffix(OFF).removesuffix('.jar'), 'text': '', 'version': '', 'icon': '', 'needs': []}
    try:
        with zipfile.ZipFile(path) as jar:
            if 'fabric.mod.json' in jar.namelist():
                meta = json.loads(jar.read('fabric.mod.json').decode('utf-8-sig', 'replace'), strict=False)
            else:
                # Forge for 1.12.2: a list, or an object with a list in it.
                old = json.loads(jar.read('mcmod.info').decode('utf-8-sig', 'replace'), strict=False)
                old = (old.get('modList') or old.get('modlist') if isinstance(old, dict) else old)[0]
                meta = dict(old, id=old['modid'], depends={}, icon=str(old.get('logoFile') or '').lstrip('/'))
            info.update(id=meta['id'], name=str(meta.get('name') or meta['id']), version=str(meta.get('version', '')),
                        text=re.sub(r'§.', '', str(meta.get('description') or '')).strip().split('\n')[0],
                        needs=list(meta.get('depends') or {}))
            icon = meta.get('icon')
            if isinstance(icon, dict):
                icon = icon[min(icon, key=lambda size: abs(int(size) - 64) if size.isdigit() else 999)]
            if icon and icon.lower().endswith('.png') and jar.getinfo(icon).file_size < 200_000:
                info['icon'] = 'data:image/png;base64,' + base64.b64encode(jar.read(icon)).decode()
    except (OSError, KeyError, ValueError, TypeError, AttributeError, zipfile.BadZipFile):
        pass
    info['kind'] = 'library' if info['id'] in LIBRARIES else 'speed' if info['id'] in SPEED else 'feature'
    _cache[key] = info
    return info


def files(profile=None):
    folder = mods_folder(profile)
    return [f for f in folder.glob('*') if f.name.endswith(('.jar', '.jar' + OFF))] if folder.is_dir() else []


def all_mods():
    found = [dict(about(f), file=f.name.removesuffix(OFF), on=not f.name.endswith(OFF)) for f in files()]
    return sorted(found, key=lambda mod: (mod['id'] not in CLIENTS, mod['name'].lower()))


def switch(file, on):
    """Returns the names of switched on mods that would miss this one; then nothing is changed."""
    if '/' in file or not file.endswith('.jar'):
        raise ValueError('not a mod file')
    here, there = mods_folder() / (file + (OFF if on else '')), mods_folder() / (file + ('' if on else OFF))
    if not here.exists():
        return []
    if not on:
        mine = about(here)['id']
        users = [mod['name'] for mod in all_mods() if mod['on'] and mine in mod['needs']]
        if users:
            return users
    here.rename(there)
    return []
