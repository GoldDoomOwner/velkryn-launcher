"""The launcher window on Windows, with the web view that comes with it."""
import os, sys, threading, time, json
import webview
import game, settings
from asks import Asks
from paths import *


class Launcher(Asks):
    def __init__(self):
        self.window = None
        self.seen = 'off'

    def tell(self, event, value):
        self.window.evaluate_js(f'heard({json.dumps(event)}, {json.dumps(value)})')

    def pick_mods(self):
        return self.window.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=True, file_types=('Fabric mods (*.jar)',)) or []

    def on_window(self, how):
        {'small': self.window.minimize, 'big': self.window.maximize, 'close': self.window.destroy}[how]()

    def on_grip(self, on):
        pass

    def watch(self):
        hidden = False
        while True:
            time.sleep(1.5)
            now = game.status()
            if now != self.seen:
                self.seen = now
                if now == 'running' and settings.load()['save_memory']:
                    self.window.hide()
                    hidden = True
                elif now == 'off' and hidden:
                    self.window.show()
                    hidden = False
            try:
                self.tell('status', now)
            except Exception:
                return  # the window is closed


class Bridge:
    """The only thing the page sees of the program."""
    def __init__(self, launcher):
        self._launcher = launcher

    def ask(self, what, args):
        return self._launcher.answer_to({'what': what, 'with': args})


def main():
    launcher = Launcher()
    launcher.window = webview.create_window('Velkryn Launcher', str(UI / 'index.html'), js_api=Bridge(launcher), width=1100, height=740,
                                            min_size=(880, 600), background_color='#0b0e15')

    def begin():
        threading.Thread(target=launcher.watch, daemon=True).start()
        if out := os.environ.get('VELKRYN_TEST'):
            import selftest
            selftest.run(launcher, Path(out))
    webview.start(begin, private_mode=True)


if __name__ == '__main__':
    main()
