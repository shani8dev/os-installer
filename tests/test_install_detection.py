# SPDX-License-Identifier: GPL-3.0-or-later
"""Detecting an install that is already on the target disk."""

from os_installer.install_detection import parse_lsblk


def test_labels_are_found_at_any_depth():
    data = {'blockdevices': [{
        'name': 'sda', 'children': [
            {'name': 'sda1', 'label': 'shani_boot'},
            {'name': 'sda2', 'label': 'shani_root', 'children': [
                {'name': 'luks-1', 'label': None},
            ]},
        ],
    }]}
    assert parse_lsblk(data) == {'shani_boot': '/dev/sda1',
                                 'shani_root': '/dev/sda2'}


def test_nvme_names_get_the_dev_prefix():
    data = {'blockdevices': [{'name': 'nvme0n1p3', 'label': 'shani_root'}]}
    assert parse_lsblk(data) == {'shani_root': '/dev/nvme0n1p3'}


def test_other_labels_are_ignored():
    data = {'blockdevices': [{'name': 'sda1', 'label': 'EFI system'},
                             {'name': 'sda2', 'label': 'Windows'}]}
    assert parse_lsblk(data) is None


def test_empty_output_is_not_an_install():
    assert parse_lsblk({}) is None
    assert parse_lsblk({'blockdevices': []}) is None

def test_an_encrypted_install_is_found_and_said_to_be_encrypted():
    # LUKS hides the root's label until unlocked: the boot label finds the
    # install, the container's type says it has to be unlocked to repair it
    data = {'blockdevices': [{'name': 'sda', 'children': [
        {'name': 'sda1', 'label': 'shani_boot', 'fstype': 'vfat'},
        {'name': 'sda2', 'label': None, 'fstype': 'crypto_LUKS'}]}]}
    assert parse_lsblk(data) == {'shani_boot': '/dev/sda1', 'luks': '/dev/sda2'}


def test_a_plain_install_has_no_luks_entry():
    data = {'blockdevices': [{'name': 'sda', 'children': [
        {'name': 'sda1', 'label': 'shani_boot', 'fstype': 'vfat'},
        {'name': 'sda2', 'label': 'shani_root', 'fstype': 'btrfs'}]}]}
    assert 'luks' not in parse_lsblk(data)
