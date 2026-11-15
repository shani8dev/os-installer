# SPDX-License-Identifier: GPL-3.0-or-later

''' Wi-Fi networks from NetworkManager (libnm), for the internet page. '''

try:
    import gi
    gi.require_version('NM', '1.0')
    from gi.repository import NM
except (ImportError, ValueError):
    NM = None


class Network:
    def __init__(self, ssid, strength, secured, ap, device):
        self.ssid = ssid
        self.strength = strength
        self.secured = secured
        self.ap = ap
        self.device = device


_cached_client = None


def _client():
    ''' One NetworkManager client for the installer's life: creating one
    fetches all of NetworkManager's state over D-Bus, and the internet page
    asks every few seconds. '''
    global _cached_client
    if NM is None:
        return None
    if _cached_client is None:
        try:
            _cached_client = NM.Client.new(None)
        except Exception as error:
            print(f'NetworkManager is not available: {error}')
            return None
    return _cached_client


def networks():
    ''' Visible networks, one entry per name, strongest first; [] without NM or Wi-Fi. '''
    client = _client()
    if not client:
        return []
    best = {}
    for device in client.get_devices():
        if device.get_device_type() != NM.DeviceType.WIFI:
            continue
        for ap in device.get_access_points():
            raw = ap.get_ssid()
            if not raw:
                continue
            ssid = NM.utils_ssid_to_utf8(raw.get_data())
            secured = bool(ap.get_wpa_flags() or ap.get_rsn_flags()
                           or ap.get_flags() & getattr(NM, '80211ApFlags').PRIVACY)
            network = Network(ssid, ap.get_strength(), secured, ap, device)
            if ssid not in best or best[ssid].strength < network.strength:
                best[ssid] = network
    return sorted(best.values(), key=lambda n: -n.strength)


def request_scan():
    client = _client()
    if not client:
        return
    for device in client.get_devices():
        if device.get_device_type() == NM.DeviceType.WIFI:
            device.request_scan_async(None, None, None)


def connect(network, password, done):
    ''' Join `network`; done(error_or_None) runs on the main loop. '''
    client = _client()
    if not client:
        done('NetworkManager is not running')
        return
    connection = NM.SimpleConnection.new()
    if network.secured:
        security = NM.SettingWirelessSecurity.new()
        security.set_property(NM.SETTING_WIRELESS_SECURITY_KEY_MGMT, 'wpa-psk')
        security.set_property(NM.SETTING_WIRELESS_SECURITY_PSK, password)
        connection.add_setting(security)

    def finished(client, result):
        try:
            client.add_and_activate_connection_finish(result)
            done(None)
        except Exception as error:
            done(str(error))

    client.add_and_activate_connection_async(
        connection, network.device, network.ap.get_path(), None, finished)
