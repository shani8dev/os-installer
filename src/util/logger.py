# SPDX-License-Identifier: GPL-3.0-or-later
"""Where the installer's output goes.

The app's own prints (config decisions, errors) and every script's output are
written to one file as well as to the terminal, so a failed install can be
reported without the user having to open the in-app terminal and copy it.
"""

import os
from time import monotonic
import sys

LOG_PATH = os.environ.get('OSI_LOG') or f'/tmp/os-installer-{os.getuid()}.log'
# The scripts' progress (OSI_PROGRESS_FILE): one line, a whole percentage of
# the current step, rewritten as they go. Absent or unreadable: no number known.
PROGRESS_PATH = f'/tmp/os-installer-{os.getuid()}.progress'


class _Tee:
    def __init__(self, stream, file):
        self.stream = stream
        self.file = file

    def write(self, data):
        try:
            self.file.write(data)
            self.file.flush()
        except Exception:
            pass
        return self.stream.write(data)

    def flush(self):
        try:
            self.file.flush()
        except Exception:
            pass
        return self.stream.flush()

    def isatty(self):
        return False


def install(path=None):
    """Send stdout/stderr to the terminal *and* the log file."""
    path = path or LOG_PATH
    try:
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        file = open(path, 'a', buffering=1)
    except OSError as error:
        print(f'Could not open the installer log {path}: {error}')
        return None
    sys.stdout = _Tee(sys.stdout, file)
    sys.stderr = _Tee(sys.stderr, file)
    try:
        from .config import config
        config.set('log_path', path)
    except Exception:
        pass
    print(f'Logging to {path}')
    return path

def read_progress(path):
    ''' The scripts' percentage, 0-100, or None when there is none to show. '''
    try:
        with open(path) as progress:
            value = int(progress.read().split()[0])
    except (OSError, ValueError, IndexError):
        return None
    return value if 0 <= value <= 100 else None

def progress_text(percent, started, now=None):
    ''' "42 % · About 6 minutes left" - the estimate from how fast the number
    has moved since it first appeared, once it has moved enough to mean
    something (5 points and half a minute); before that, just the number. '''
    text = f'{percent} %'
    if not started:
        return text
    t0, p0 = started
    elapsed = (now if now is not None else monotonic()) - t0
    moved = percent - p0
    if moved < 5 or elapsed < 30 or percent >= 100:
        return text
    left = elapsed * (100 - percent) / moved
    minutes = round(left / 60)
    if minutes < 1:
        # Translators: Estimated time left for the installation.
        return f'{text} · ' + _("Less than a minute left")
    # Translators: Estimated time left for the installation, in minutes.
    return f'{text} · ' + _("About {} minutes left").format(minutes)
