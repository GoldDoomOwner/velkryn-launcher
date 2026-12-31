"""What the pages can ask for. The windows for Linux and Windows both build on this."""
import os, shutil, subprocess
import game, mods, profiles, settings, setup, update
from paths import *

FOLDERS = {'game': '', 'mods': 'mods', 'shots': 'screenshots', 'packs': 'resourcepacks', 'shaders': 'shaderpacks', 'saves': 'saves'}


class Asks:
    modpack = None  # the .mrpack that was picked last

    def answer_to(self, ask):
        """Only functions that start with on_ can be asked for."""
        try:
            return {'ok': getattr(self, 'on_' + ask['what'])(**ask['with'])}
        except Exception as error:
            return {'error': str(error) or type(error).__name__}

    def tell(self, event, value):
        raise NotImplementedError

    def pick(self, title, kind, ending, many):
        """Lets you choose files. Gives back their paths."""
        raise NotImplementedError

    def on_state(self):
        return {'settings': settings.load(), 'account': game.account(), 'status': game.status(), 'prism': bool(game.prism_program()), 'windows': WINDOWS,
                'ready': setup.ready(), 'gamemode': bool(shutil.which('gamemoded')), 'power': bool(shutil.which('powerprofilesctl')), 'ram': settings.total_memory(),
                'most': settings.most_memory(), 'mods': sum(not f.name.endswith(mods.OFF) for f in mods.files()), 'mc': about(instance())['mc'], 'loader': 'Forge' if is_forge(about(instance())['mc']) else 'Fabric', 'versions': [[v, bool(setup.pack(v))] for v in VERSIONS], 'profile': about(instance())['name'], 'version': update.mine()}

    def on_update(self):
        update.finish()
        return update.check()

    def on_restart(self):
        update.restart()
        self.on_window('close')

    def on_install(self):
        setup.install(lambda done, of: self.tell('progress', [done, of]))

    def on_play(self, world=None, server=None):
        if world and world not in [w['folder'] for w in game.worlds() if w['from'] == 'velkryn']:
            raise ValueError('That world is not there any more.')
        if server and server not in [s['ip'] for s in game.servers()]:
            raise ValueError('That server is not in your list.')
        game.play(world, server)

    def on_stop(self):
        game.stop()

    def on_prism(self):
        game.open_prism()

    def on_getprism(self):
        import webbrowser
        webbrowser.open('https://prismlauncher.org/download/')

    def on_account(self):
        return game.account()

    def on_profiles(self):
        return profiles.all_profiles()

    def on_use(self, profile):
        profiles.use(profile)

    def on_remove(self, profile):
        profiles.remove(profile)

    def on_pickpack(self):
        picked = self.pick('Choose a modpack', 'Modpacks', '.mrpack', False)
        if not picked:
            return None
        pack = profiles.read_pack(picked[0])
        self.modpack = picked[0]
        return {'name': pack['name'], 'mods': pack['mods'], 'mc': pack['mc']}

    def on_create(self, name, start, mc=MC):
        if start == 'pack' and not self.modpack:
            raise ValueError('Choose a modpack first.')
        return profiles.create(name, start, self.modpack, lambda done, of: self.tell('making', [done, of]), mc)

    def on_mods(self):
        return mods.all_mods()

    def on_switch(self, file, on):
        if game.pid():
            raise RuntimeError('Close the game first, mods only change when it is off.')
        return mods.switch(file, bool(on))

    def on_save(self, **changes):
        return settings.save(changes)

    def on_worlds(self):
        return game.worlds()

    def on_copy(self, folder):
        game.copy_world(folder)

    def on_servers(self):
        return game.servers()

    def on_log(self):
        return game.log()

    def on_folder(self, which):
        folder = game_folder() / FOLDERS[which]
        folder.mkdir(parents=True, exist_ok=True)
        if WINDOWS:
            os.startfile(folder)
        else:
            subprocess.Popen(['xdg-open', str(folder)], start_new_session=True)

    def on_add(self):
        picked = self.pick('Add mods', 'Mods', '.jar', True)
        for path in picked:
            target = mods_folder() / os.path.basename(path)
            if not target.name.endswith('.jar'):
                raise ValueError('Mods are .jar files.')
            if target.exists():
                raise ValueError(f'{target.name} is there already.')
            shutil.copy2(path, target)
        return len(picked)
