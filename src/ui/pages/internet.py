# SPDX-License-Identifier: GPL-3.0-or-later

from threading import Lock

from gi.repository import Adw, GLib, Gtk

from .buttons import ContinueButton
from .config import config
from .system_calls import start_system_timesync
from .translations import translate_widgets
from . import wifi_provider


@Gtk.Template(resource_path='/org/shani/os-installer/ui/pages/internet.ui')
class InternetPage(Gtk.Stack):
    __gtype_name__ = __qualname__
    image = 'network-wireless-disabled-symbolic'

    no_connection_label = Gtk.Template.Child()
    settings_button = Gtk.Template.Child()
    skip_button = Gtk.Template.Child()
    wifi_list = Gtk.Template.Child()
    wifi_status = Gtk.Template.Child()
    yes_connection_label = Gtk.Template.Child()

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        translate_widgets(self.no_connection_label, self.settings_button,
                          self.skip_button, self.yes_connection_label)

        # offered, not required: the install needs no internet, so say so
        internet = config.get('internet')
        self.skip_button.set_visible(not internet['connection_required'])

        self.update_lock = Lock()
        self.has_advanced = False

        # the networks themselves, when NetworkManager runs; its settings
        # button only when there is no list to show
        wifi_provider.request_scan()
        self._fill_wifi()
        GLib.timeout_add_seconds(5, self._fill_wifi)

        config.subscribe('internet_connection', self._connection_state_changed)

    ### Wi-Fi ###

    def _fill_wifi(self):
        if self.has_advanced:
            return False
        # left (Continue Without Internet) or not shown yet: nothing to redraw,
        # but keep the timer - the page can be gone back to
        if not self.get_mapped():
            return True
        networks = wifi_provider.networks()
        while row := self.wifi_list.get_row_at_index(0):
            self.wifi_list.remove(row)
        for network in networks[:8]:
            row = Adw.ActionRow(title=GLib.markup_escape_text(network.ssid), activatable=True)
            row.set_subtitle(_('Secured') if network.secured else _('Open'))
            bars = 'excellent' if network.strength > 75 else 'good' if network.strength > 50 \
                else 'ok' if network.strength > 25 else 'weak'
            row.add_prefix(Gtk.Image.new_from_icon_name(f'network-wireless-signal-{bars}-symbolic'))
            row.network = network
            self.wifi_list.append(row)
        self.wifi_list.set_visible(bool(networks))
        self.settings_button.set_visible(not networks)
        return True

    @Gtk.Template.Callback('wifi_row_activated')
    def _wifi_row_activated(self, list_box, row):
        network = row.network
        if not network.secured:
            self._join(network, None)
            return
        dialog = Adw.AlertDialog(heading=network.ssid,
                                 body=_('Enter the password for this network'))
        entry = Gtk.PasswordEntry(show_peek_icon=True, activates_default=True)
        entry.update_property([Gtk.AccessibleProperty.LABEL], [_('Wi-Fi password')])
        dialog.set_extra_child(entry)
        dialog.add_response('cancel', _('Cancel'))
        dialog.add_response('connect', _('Connect'))
        dialog.set_response_appearance('connect', Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response('connect')
        dialog.connect('response', lambda d, r: r == 'connect' and self._join(network, entry.get_text()))
        dialog.present(self)

    def _join(self, network, password):
        self._status(_('Connecting to {}…').format(network.ssid))
        wifi_provider.connect(network, password, lambda error: self._status(
            _('Could not connect: {}').format(error) if error else ''))

    def _status(self, text):
        self.wifi_status.set_label(text)
        self.wifi_status.set_visible(bool(text))

    ### callbacks ###

    def _connection_state_changed(self, connected):
        with self.update_lock:
            if connected:
                GLib.idle_add(self._ui_change_stack, 'connected')
                config.set('internet_page_image',
                           'network-wireless-symbolic')
                start_system_timesync()
                if not self.has_advanced:
                    self.has_advanced = True
                    GLib.idle_add(config.set_next_page, self)
            else:
                GLib.idle_add(self._ui_change_stack, 'not-connected')
                config.set('internet_page_image',
                           'network-wireless-disabled-symbolic')

    def _ui_change_stack(self, name):
        self.set_visible_child_name(name)
        return False
