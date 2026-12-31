#!/usr/bin/python3
"""The Velkryn launcher window. The pages are in ui/; this answers what they ask for."""
import json, os, sys, threading
import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('WebKit2', '4.1')
from gi.repository import Gdk, Gio, GLib, Gtk, WebKit2
import game, settings
from asks import Asks
from paths import *

CSS = b'''
window { background: #0b0e15; }
decoration, decoration:backdrop { margin: 0; border: none; border-radius: 0; box-shadow: none; }
'''


class Launcher(Asks, Gtk.Application):
    def __init__(self):
        Gtk.Application.__init__(self, application_id='dev.velkryn.Launcher', flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.window = self.web = None
        self.resting = self.grip = False
        self.seen = 'off'

    def do_activate(self):
        if self.window:
            self.wake()
            self.window.present()
            return
        style = Gtk.CssProvider()
        style.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), style, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        Gtk.Settings.get_default().set_property('gtk-application-prefer-dark-theme', True)
        self.window = Gtk.ApplicationWindow(application=self, title='Velkryn Launcher', default_width=1080, default_height=700)
        self.window.set_size_request(860, 560)
        self.window.set_icon_from_file(str(UI / 'icon.png'))
        # KDE puts its own title bar on a window that only says it has none. An empty one of ours keeps that away.
        none = Gtk.Box()
        none.set_no_show_all(True)
        self.window.set_titlebar(none)
        self.window.connect('delete-event', self.closing)
        self.wake()
        self.window.show_all()
        GLib.timeout_add(1500, self.watch)

    def closing(self, *_):
        # Nothing to keep open for: Prism and the game go on without the launcher.
        self.quit()

    def wake(self):
        if self.web:
            return
        self.resting = False
        content = WebKit2.UserContentManager()
        content.register_script_message_handler('launcher')
        content.connect('script-message-received::launcher', self.asked)
        # In memory only: the launcher keeps no browsing data.
        self.web = WebKit2.WebView(user_content_manager=content)
        self.web.set_background_color(Gdk.RGBA(0.043, 0.055, 0.082, 1))
        self.web.connect('button-press-event', self.pressed)
        self.web.connect('decide-policy', self.policy)
        self.web.connect('context-menu', lambda *_: True)
        self.web.load_uri((UI / 'index.html').as_uri())
        self.window.add(self.web)
        self.web.show()

    def rest(self):
        """Gives the page's memory back to the game."""
        self.resting = True
        self.window.hide()
        self.window.remove(self.web)
        self.web.destroy()
        self.web = None

    def pressed(self, web, event):
        """Moves the window by its top bar and resizes it by its edges, as it has no border."""
        if event.button != 1:
            return False
        wide, high, edge = web.get_allocated_width(), web.get_allocated_height(), 6
        side = (event.x > wide - edge) - (event.x < edge)
        end = (event.y > high - edge) - (event.y < edge)
        if (side or end) and not self.window.is_maximized():
            edges = {(-1, -1): 'NORTH_WEST', (0, -1): 'NORTH', (1, -1): 'NORTH_EAST', (-1, 0): 'WEST', (1, 0): 'EAST',
                     (-1, 1): 'SOUTH_WEST', (0, 1): 'SOUTH', (1, 1): 'SOUTH_EAST'}
            self.window.begin_resize_drag(getattr(Gdk.WindowEdge, edges[side, end]), 1, int(event.x_root), int(event.y_root), event.time)
            return True
        if not self.grip:
            return False
        if event.type == Gdk.EventType._2BUTTON_PRESS:
            self.on_window('big')
        elif event.type == Gdk.EventType.BUTTON_PRESS:
            self.window.begin_move_drag(1, int(event.x_root), int(event.y_root), event.time)
        return True

    def policy(self, _, decision, kind):
        if kind == WebKit2.PolicyDecisionType.NAVIGATION_ACTION and not decision.get_navigation_action().get_request().get_uri().startswith(UI.as_uri()):
            decision.ignore()
            return True
        return False

    def watch(self):
        now = game.status()
        if now != self.seen:
            before, self.seen = self.seen, now
            if now == 'running' and before in ('loading', 'preparing') and settings.load()['save_memory'] and self.web:
                self.rest()
            elif now == 'off' and self.resting:
                self.wake()
                self.window.present()
        self.tell('status', now)
        return True

    def tell(self, event, value):
        def now():
            if self.web:
                self.web.evaluate_javascript(f'heard({json.dumps(event)}, {json.dumps(value)})', -1, None, None, None, None)
        GLib.idle_add(now)

    def asked(self, _, message):
        ask = json.loads(message.get_js_value().to_json(0))

        def work():
            GLib.idle_add(self.answer, ask['id'], self.answer_to(ask))
        threading.Thread(target=work, daemon=True).start()

    def answer(self, number, answer):
        if self.web:
            self.web.evaluate_javascript(f'answered({number}, {json.dumps(answer)})', -1, None, None, None, None)

    def on_grip(self, on):
        self.grip = on

    def on_window(self, how):
        big = self.window.is_maximized()
        GLib.idle_add({'small': self.window.iconify, 'big': self.window.unmaximize if big else self.window.maximize, 'close': self.quit}[how])

    def pick(self, title, kind, ending, many):
        done, picked = threading.Event(), []

        def ask():
            chooser = Gtk.FileChooserNative(title=title, transient_for=self.window, action=Gtk.FileChooserAction.OPEN, select_multiple=many)
            only = Gtk.FileFilter()
            only.set_name(f'{kind} ({ending})')
            only.add_pattern('*' + ending)
            chooser.add_filter(only)
            if chooser.run() == Gtk.ResponseType.ACCEPT:
                picked.extend(chooser.get_filenames())
            chooser.destroy()
            done.set()
        GLib.idle_add(ask)
        done.wait()
        return picked


if __name__ == '__main__':
    GLib.set_prgname('dev.velkryn.Launcher')
    sys.exit(Launcher().run())
