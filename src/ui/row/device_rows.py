# SPDX-License-Identifier: GPL-3.0-or-later

from gi.repository import Adw, GObject, Gtk

from .config import config
from .device_info import DeviceInfo
from .state_machine import state_machine
from .translations import translate_widgets



def _set_subtitle(row, device):
    ''' The device path - and, on a disk whose own health check (SMART)
    reports it failing, that too. Set here, not bound in the template: the
    binding overwrote the warning. Still choosable - it may be all there is -
    but never unawares. '''
    subtitle = device.device_path
    if getattr(device, 'failing', False):
        # Translators: Shown on a disk whose health check reports it failing.
        subtitle += ' · ' + _("This disk reports that it is failing: what is installed on it may not last")
        row.add_css_class('warning')
    row.set_subtitle(subtitle)

@Gtk.Template(resource_path='/org/shani/os-installer/ui/row/device_choice_row.ui')
class DeviceChoiceRow(Adw.ExpanderRow):
    __gtype_name__ = __qualname__

    whole_disk_row = Gtk.Template.Child()

    def __init__(self, device, callback, **kwargs):
        self._device = device
        self.callback = callback
        super().__init__(**kwargs)

        translate_widgets(self.whole_disk_row)

        _set_subtitle(self, device)

    @Gtk.Template.Callback('use_whole_disk')
    def _use_whole_disk(self, row):
        self.callback(self)

    @GObject.Property(type=DeviceInfo)
    def device(self):
        return self._device


@Gtk.Template(resource_path='/org/shani/os-installer/ui/row/device_mounted_row.ui')
class DeviceMountedRow(Adw.ActionRow):
    __gtype_name__ = __qualname__

    mounted_label = Gtk.Template.Child()
    unmount_button = Gtk.Template.Child()

    def __init__(self, device, unmount_callback, **kwargs):
        self._device = device
        self.unmount_callback = unmount_callback
        super().__init__(**kwargs)

        translate_widgets(self.mounted_label)

    @Gtk.Template.Callback('unmount_clicked')
    def _unmount_clicked(self, button):
        self.unmount_callback(self)

    @GObject.Property(type=DeviceInfo)
    def device(self):
        return self._device


@Gtk.Template(resource_path='/org/shani/os-installer/ui/row/device_rootfs_disk_row.ui')
class DeviceRootfsDiskRow(Adw.ActionRow):
    __gtype_name__ = __qualname__

    rootfs_label = Gtk.Template.Child()

    def __init__(self, device, **kwargs):
        self._device = device
        super().__init__(**kwargs)
        translate_widgets(self.rootfs_label)

    @GObject.Property(type=DeviceInfo)
    def device(self):
        return self._device


@Gtk.Template(resource_path='/org/shani/os-installer/ui/row/device_row.ui')
class DeviceRow(Adw.ActionRow):
    __gtype_name__ = __qualname__

    def __init__(self, device, **kwargs):
        self._device = device
        super().__init__(**kwargs)
        _set_subtitle(self, device)

    @GObject.Property(type=DeviceInfo)
    def device(self):
        return self._device


@Gtk.Template(resource_path='/org/shani/os-installer/ui/row/device_summary_row.ui')
class DeviceSummaryRow(Adw.ExpanderRow):
    __gtype_name__ = __qualname__

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        translate_widgets(self)

        if not state_machine.is_page_available('disk'):
            self.set_visible(False)
            return

        # Hacky workaround to make AdwExpanderRow have property style
        # box -> list_box -> action row
        first_row = self.get_child().get_first_child().get_first_child()
        first_row.add_css_class('property')

        self.children = []
        config.subscribe('chosen_device', self._update)

    def _update(self, device):
        for row in self.children:
            self.remove(row)

        if device == None:
            print("Internal error: Device was not set, can't show summary")
            self.set_subtitle("")
        else:
            self.set_subtitle(device.name)
            row = DeviceRow(device)
            row.connect('activated', self._row_activated)
            self.add_row(row)
            self.children = [row]

    def _row_activated(self, _):
        config.set('displayed-page', 'disk')

    @GObject.Property(type=DeviceInfo)
    def device(self):
        return self._device


@Gtk.Template(resource_path='/org/shani/os-installer/ui/row/device_too_small_row.ui')
class DeviceTooSmallRow(Adw.ActionRow):
    __gtype_name__ = __qualname__

    too_small_label = Gtk.Template.Child()

    def __init__(self, device, **kwargs):
        self._device = device
        super().__init__(**kwargs)

        translate_widgets(self.too_small_label)

        smol = self.too_small_label.get_label()
        required_size_str = config.get('min_disk_size_str')
        self.too_small_label.set_label(smol.format(required_size_str))

    @GObject.Property(type=DeviceInfo)
    def device(self):
        return self._device


@Gtk.Template(resource_path='/org/shani/os-installer/ui/row/no_efi_partition_row.ui')
class NoEfiPartitionRow(Adw.ActionRow):
    __gtype_name__ = __qualname__

    label_1 = Gtk.Template.Child()
    label_2 = Gtk.Template.Child()
    label_3 = Gtk.Template.Child()
    label_4 = Gtk.Template.Child()

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        translate_widgets(self.label_1, self.label_2, self.label_3, self.label_4)
