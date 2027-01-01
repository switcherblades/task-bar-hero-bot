"""Scalable window onto a virtual screen for the game, so the bot never touches the real mouse (Linux only).

Closing this window leaves the virtual screen and the game running; start it again to reconnect.
"""
import os
import subprocess
import time
import tkinter as tk

from PIL import Image, ImageGrab, ImageTk
from Xlib import X, error
from Xlib.display import Display
from Xlib.ext import xtest

import config

SCREEN = config.VIRTUAL_SCREEN
SIZE = (970, 892)  # the game window has a fixed size
BATTLE = (290, 710, 680, 892)  # the only part that moves all the time
FRAME_MS = 50  # between redraws of the battle
FULL_EVERY = 4  # the whole window on every 4th: at 50 ms that took most of a CPU core and made the desktop stutter


def start_screen():
    """Starts the virtual screen unless it is already running."""
    if os.path.exists(f'/tmp/.X11-unix/X{SCREEN[1:]}'):
        return
    subprocess.Popen(['Xvfb', SCREEN, '-screen', '0', '%dx%dx24' % SIZE, '-noreset'], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try:
            Display(SCREEN).close()
            return
        except error.DisplayError:
            time.sleep(0.1)
    raise RuntimeError(f'Virtual screen {SCREEN} did not start')


class GameView:
    """Shows the virtual screen scaled to the window and forwards mouse input to it."""

    def __init__(self):
        self.screen = Display(SCREEN)
        self.root = tk.Tk()
        self.root.title('Task Bar Hero (virtual screen)')
        self.root.geometry('%dx%d' % SIZE)
        self.canvas = tk.Canvas(self.root, bg='black', highlightthickness=0)
        self.canvas.pack(expand=True, fill='both')
        self.box = (0, 0, *SIZE)
        self.parts = {(0, 0, *SIZE): self.canvas.create_image(0, 0, anchor='nw'), BATTLE: self.canvas.create_image(0, 0, anchor='nw')}
        self.images = {}
        self.frame = 0
        self.canvas.bind('<Motion>', self.move)
        self.canvas.bind('<B1-Motion>', self.move)
        for button in (1, 2, 3, 4, 5):
            self.canvas.bind(f'<ButtonPress-{button}>', lambda e: self.button(e, X.ButtonPress))
            self.canvas.bind(f'<ButtonRelease-{button}>', lambda e: self.button(e, X.ButtonRelease))
        self.draw()
        self.align()

    def move(self, event):
        left, top, width, height = self.box
        x = min(max((event.x - left) * SIZE[0] // width, 0), SIZE[0] - 1)
        y = min(max((event.y - top) * SIZE[1] // height, 0), SIZE[1] - 1)
        xtest.fake_input(self.screen, X.MotionNotify, x=x, y=y)
        self.screen.flush()

    def button(self, event, kind):
        self.move(event)
        xtest.fake_input(self.screen, kind, event.num)
        self.screen.flush()

    def align(self):
        """Keeps the game in the corner: it opens slightly off the virtual screen."""
        try:
            for window in self.screen.screen().root.query_tree().children:
                if window.get_wm_name() == config.GAME_TITLE:
                    size = window.get_geometry()
                    if (size.x, size.y) != (0, 0):
                        window.configure(x=0, y=0)
        except error.XError:
            pass  # a window closed while it was being checked
        self.root.after(1000, self.align)

    def draw(self):
        window = self.canvas.winfo_width(), self.canvas.winfo_height()
        scale = min(window[0] / SIZE[0], window[1] / SIZE[1])
        width, height = max(int(SIZE[0] * scale), 1), max(int(SIZE[1] * scale), 1)
        box = ((window[0] - width) // 2, (window[1] - height) // 2, width, height)
        if box != self.box or self.frame % FULL_EVERY == 0:
            self.box = box
            self.show((0, 0, *SIZE))
        self.show(BATTLE)
        self.frame += 1
        self.root.after(FRAME_MS, self.draw)

    def show(self, part):
        """Redraws one part of the game at its place in the window."""
        left, top, width, height = self.box
        x1, x2 = (x * width // SIZE[0] for x in part[::2])
        y1, y2 = (y * height // SIZE[1] for y in part[1::2])
        size = max(x2 - x1, 1), max(y2 - y1, 1)
        frame = ImageGrab.grab(part, xdisplay=SCREEN)
        if frame.size != size:
            frame = frame.resize(size, Image.BILINEAR)
        self.images[part] = ImageTk.PhotoImage(frame)
        self.canvas.itemconfig(self.parts[part], image=self.images[part])
        self.canvas.coords(self.parts[part], left + x1, top + y1)


if __name__ == '__main__':
    start_screen()
    GameView().root.mainloop()
