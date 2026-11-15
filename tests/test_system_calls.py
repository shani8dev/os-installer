# SPDX-License-Identifier: GPL-3.0-or-later
"""External commands (browser, disks, Wi-Fi settings, reboot): a button whose
program is not installed is greyed out instead of doing nothing on a click.
The live ISO has gnome-disks but no browser, which is what this was for."""

from os_installer import config as config_module
from os_installer.system_calls import command_available


def _commands(monkeypatch, commands):
    real = config_module.config.get
    monkeypatch.setattr(config_module.config, 'get',
                        lambda key: commands if key == 'commands' else real(key))


def test_installed_program_is_available(monkeypatch):
    _commands(monkeypatch, {'disks': 'sh -c true'})
    assert command_available('disks')


def test_missing_program_is_not(monkeypatch):
    _commands(monkeypatch, {'browser': 'no-such-browser-here https://x'})
    assert not command_available('browser')


def test_unconfigured_or_empty_is_not(monkeypatch):
    _commands(monkeypatch, {'wifi': ''})
    assert not command_available('wifi') and not command_available('nothing')

