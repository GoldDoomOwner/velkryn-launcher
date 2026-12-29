"""What the pages can ask for. The windows for Linux and Windows both build on this."""
import os, shutil, subprocess
import game, mods, settings, setup, update
from paths import *

FOLDERS = {'game': GAME, 'mods': MODS, 'shots': GAME / 'screenshots', 'packs': GAME / 'resourcepacks', 'shaders': GAME / 'shaderpacks', 'saves': GAME / 'saves'}


class Asks:
    def answer_to(self, ask):
        """Only functions that start with on_ can be asked for."""
        try:
            return {'ok': getattr(self, 'on_' + ask['what'])(**ask['with'])}
        except Exception as error:
            return {'error': str(error) or type(error).__name__}

    def tell(self, event, value):
        raise NotImplementedError

    def pick_mods(self):
        raise NotImplementedError

    def on_state(self):
        return {'settings': settings.load(), 'account': game.account(), 'status': game.status(), 'prism': bool(game.prism_program()), 'windows': WINDOWS,
                'ready': setup.ready(), 'gamemode': bool(shutil.which('gamemoded')), 'power': bool(shutil.which('powerprofilesctl')), 'ram': settings.total_memory(),
                'most': settings.most_memory(), 'mods': sum(not f.name.endswith(mods.OFF) for f in mods.files()), 'mc': MC, 'fabric': FABRIC, 'version': update.mine()}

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
        FOLDERS[which].mkdir(parents=True, exist_ok=True)
        if WINDOWS:
            os.startfile(FOLDERS[which])
        else:
            subprocess.Popen(['xdg-open', str(FOLDERS[which])], start_new_session=True)

    def on_add(self):
        picked = self.pick_mods()
        for path in picked:
            target = MODS / os.path.basename(path)
            if not target.name.endswith('.jar'):
                raise ValueError('Mods are .jar files.')
            if target.exists():
                raise ValueError(f'{target.name} is there already.')
            shutil.copy2(path, target)
        return len(picked)
