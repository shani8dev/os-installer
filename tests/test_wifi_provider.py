# SPDX-License-Identifier: GPL-3.0-or-later
"""The internet page's Wi-Fi list (wifi_provider), against fake libnm objects:
one row per network name (its strongest access point), strongest first,
secured told from the WPA/RSN/privacy flags, hidden networks left out, and an
empty list - never an error - without NetworkManager."""

from types import SimpleNamespace as NS

from os_installer import wifi_provider as wp


class Bytes:
    def __init__(self, s): self.s = s
    def get_data(self): return self.s.encode()


def ap(ssid, strength, wpa=0, rsn=0, flags=0):
    return NS(get_ssid=lambda: Bytes(ssid) if ssid else None, get_strength=lambda: strength,
              get_wpa_flags=lambda: wpa, get_rsn_flags=lambda: rsn, get_flags=lambda: flags)


def fake_nm(monkeypatch, aps):
    wifi = NS(get_device_type=lambda: 'wifi', get_access_points=lambda: aps)
    eth = NS(get_device_type=lambda: 'ethernet', get_access_points=lambda: [ap('wired?', 99)])
    nm = NS(DeviceType=NS(WIFI='wifi'),
            utils_ssid_to_utf8=lambda b: b.decode(),
            Client=NS(new=lambda _: NS(get_devices=lambda: [eth, wifi])))
    setattr(nm, '80211ApFlags', NS(PRIVACY=1))
    monkeypatch.setattr(wp, 'NM', nm)
    monkeypatch.setattr(wp, '_cached_client', None)   # each test its own fake


def test_strongest_first_one_row_per_name(monkeypatch):
    fake_nm(monkeypatch, [ap('Home', 40, rsn=8), ap('Cafe', 70), ap('Home', 90, rsn=8), ap(None, 99)])
    nets = wp.networks()
    assert [(n.ssid, n.strength, n.secured) for n in nets] == [('Home', 90, True), ('Cafe', 70, False)]


def test_wep_privacy_flag_is_secured(monkeypatch):
    fake_nm(monkeypatch, [ap('Old', 50, flags=1)])
    assert wp.networks()[0].secured


def test_no_networkmanager_is_an_empty_list(monkeypatch):
    monkeypatch.setattr(wp, 'NM', None)
    monkeypatch.setattr(wp, '_cached_client', None)
    assert wp.networks() == []
