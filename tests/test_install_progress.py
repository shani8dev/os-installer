# SPDX-License-Identifier: GPL-3.0-or-later
"""The Installing page's number: the scripts write a whole percentage to
OSI_PROGRESS_FILE; anything else (no file, junk, out of range) shows no number,
so the bar pulses instead of showing a wrong one."""
def test_progress_file_is_read_as_a_percentage(tmp_path):
    from os_installer.logger import read_progress
    f = tmp_path / 'progress'
    assert read_progress(str(f)) is None            # no file: nothing to show
    f.write_text('42\n'); assert read_progress(str(f)) == 42
    f.write_text('100 done'); assert read_progress(str(f)) == 100
    for bad in ('', 'abc', '-1', '101'):
        f.write_text(bad); assert read_progress(str(f)) is None


def test_time_left_appears_once_the_number_has_moved(monkeypatch):
    import builtins
    monkeypatch.setattr(builtins, '_', lambda s: s, raising=False)
    from os_installer.logger import progress_text
    assert progress_text(40, None) == '40 %'                       # no start yet
    assert progress_text(12, (0, 10), now=60) == '12 %'            # moved 2 points: too little
    assert progress_text(20, (0, 10), now=20) == '20 %'            # 20 s: too soon
    # 10 -> 30 % in 120 s: 70 points left at 20 points / 2 min = 7 min
    assert progress_text(30, (0, 10), now=120) == '30 % · About 7 minutes left'
    assert progress_text(99, (0, 10), now=300) == '99 % · Less than a minute left'
    assert progress_text(100, (0, 10), now=300) == '100 %'
