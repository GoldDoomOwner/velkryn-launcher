"""The launcher window on Windows, with the web view that comes with it."""
import ctypes, os, sys, threading, time, json
from ctypes import wintypes
import webview
import game, settings
from asks import Asks
from paths import *

# What Windows calls the parts of a window.
EDGES = {'move': 2, 'left': 10, 'right': 11, 'top': 12, 'topleft': 13, 'topright': 14, 'bottom': 15, 'bottomleft': 16, 'bottomright': 17}


class Launcher(Asks):
    def __init__(self):
        self.window = None
        self.seen = 'off'

    def tell(self, event, value):
        self.window.evaluate_js(f'heard({json.dumps(event)}, {json.dumps(value)})')

    def pick(self, title, kind, ending, many):
        return self.window.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=many, file_types=(f'{kind} (*{ending})',)) or []

    def big(self):
        """A window without a border would cover the taskbar when it is maximized, so it is told how much room there is."""
        from System import Action
        from System.Drawing import Rectangle
        from System.Windows.Forms import FormWindowState, Screen
        form = self.window.native

        def switch():
            if form.WindowState == FormWindowState.Maximized:
                form.WindowState = FormWindowState.Normal
                return
            screen = Screen.FromControl(form)
            room = screen.WorkingArea
            form.MaximizedBounds = Rectangle(room.X - screen.Bounds.X, room.Y - screen.Bounds.Y, room.Width, room.Height)
            form.WindowState = FormWindowState.Maximized
        form.Invoke(Action(switch))

    def on_window(self, how):
        {'small': self.window.minimize, 'big': self.big, 'close': self.window.destroy}[how]()

    def on_grip(self, on):
        pass

    def on_drag(self, edge):
        """Hands the pressed mouse button to Windows, as if it had hit a normal title bar or border."""
        if edge in EDGES:
            form = self.window.native

            def hand_over():
                user32 = ctypes.windll.user32
                user32.ReleaseCapture()
                user32.SendMessageW(wintypes.HWND(form.Handle.ToInt64()), 0xA1, EDGES[edge], 0)
            from System import Action
            form.BeginInvoke(Action(hand_over))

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
                                            min_size=(880, 600), background_color='#0b0e15', frameless=True, easy_drag=False)

    def begin():
        threading.Thread(target=launcher.watch, daemon=True).start()
        if out := os.environ.get('VELKRYN_TEST'):
            import selftest
            selftest.run(launcher, Path(out))
    webview.start(begin, private_mode=True)


if __name__ == '__main__':
    main()
