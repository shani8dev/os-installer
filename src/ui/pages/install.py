# SPDX-License-Identifier: GPL-3.0-or-later

from threading import Condition, Lock, Thread
from time import monotonic

from gi.repository import GLib, Gtk

from .buttons import TerminalButton
from .config import config
from .logger import PROGRESS_PATH, progress_text, read_progress
from .slideshow_provider import slideshow_provider


@Gtk.Template(resource_path='/org/shani/os-installer/ui/pages/install.ui')
class InstallPage(Gtk.Box):
    __gtype_name__ = __qualname__

    stack = Gtk.Template.Child()
    carousel = Gtk.Template.Child()
    progress_bar = Gtk.Template.Child()
    step_label = Gtk.Template.Child()

    step_names = {
        'prepare': _("Preparing the system…"),
        'install': _("Installing…"),
        'configure': _("Configuring the system…"),
    }

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # The scripts write how far along they are to OSI_PROGRESS_FILE (a
        # whole percentage); while there is a number the bar shows it, and
        # without one - a step that does not report - it pulses.
        self.percent = None
        self._percent_started = None
        config.subscribe('installation_running', self._update_progress,
                         delayed=True)
        self._update_progress(config.get('installation_running'))
        self._alive = True
        self.connect('destroy', self._stop_pulse)
        GLib.timeout_add(120, self._pulse)

        config.subscribe('installation_step', self._update_step)

    def _update_step(self, step):
        self.step_label.set_label(self.step_names.get(step, ''))

        if self._setup_slideshow():
            self.stack.set_visible_child_name('slideshow')
        else:
            self.stack.set_visible_child_name('spinner')

    def _update_progress(self, running):
        # A real percentage is always shown. An indeterminate bar only beside a
        # slideshow: with the spinner it said "working" twice.
        known = self.percent is not None
        self.progress_bar.set_visible(
            bool(running) and (known or self.stack.get_visible_child_name() == 'slideshow'))
        self.progress_bar.set_show_text(known)

    def _stop_pulse(self, *_):
        self._alive = False

    def _pulse(self):
        if not self._alive:
            return False
        if config.get('installation_running'):
            percent = read_progress(PROGRESS_PATH)
            if percent != self.percent:
                if self.percent is None and percent is not None:
                    self._percent_started = (monotonic(), percent)
                self.percent = percent
                self._update_progress(True)
            if percent is None:
                self.progress_bar.pulse()
            else:
                self.progress_bar.set_fraction(percent / 100)
                self.progress_bar.set_text(progress_text(percent, self._percent_started))
        return True

    def _setup_slideshow(self):
        slideshow = slideshow_provider.get_slideshow()

        if not slideshow:
            return False

        self.durations = []
        self.slideshow_position = 0

        for slide in slideshow:
            picture = Gtk.Picture.new_for_paintable(slide.image)
            picture.add_css_class('card')
            picture.set_valign(Gtk.Align.CENTER)
            self.carousel.append(picture)
            self.durations.append(slide.duration)

        if self.carousel.get_n_pages() == 0:
            return False

        self.lock = Lock()
        self.cv = Condition(self.lock)

        self.stop_slideshow = False
        self.reset_timeout = False
        # Add extra time when manually navigating to a page
        self.extra_timeout = 0
        self.current_pos = 0

        self.thread = Thread(target=self._run_slideshow, daemon=True)
        self.thread.start()
        config.subscribe('displayed-page', self._stop_slideshow, delayed=True)

        return True

    def _run_slideshow(self):
        num_slides = self.carousel.get_n_pages()
        with self.cv:
            while True:
                timeout = self.durations[self.current_pos] + self.extra_timeout
                self.extra_timeout = 0
                self.cv.wait(timeout=timeout)

                if self.stop_slideshow:
                    break
                elif self.reset_timeout:
                    self.reset_timeout = False
                    continue

                self.current_pos = (self.current_pos + 1) % num_slides
                GLib.idle_add(self._ui_change_slide, self.current_pos)

    def _stop_slideshow(self, value):
        _, page = value
        # Relevant page change comes from scripting where page is None
        if page is None:
            self.stop_slideshow = True
            with self.cv:
                self.cv.notify_all()
            self.thread.join()

    def _ui_change_slide(self, position):
        slide = self.carousel.get_nth_page(position)
        self.carousel.scroll_to(slide, True)
        return False

    ### callbacks ###

    @Gtk.Template.Callback('page_changed')
    def _page_changed(self, page, position):
        if position == self.current_pos:
            return

        with self.cv:
            self.current_pos = max(0, int(self.carousel.get_position()))
            self.reset_timeout = True
            self.extra_timeout = 5
            self.cv.notify_all()

