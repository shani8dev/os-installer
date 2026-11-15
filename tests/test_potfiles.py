# SPDX-License-Identifier: GPL-3.0-or-later
"""Every source file with a translatable string is listed in po/POTFILES.
A file missing from it is never extracted, so its text stays English in every
language - the failure page, the confirm and done pages were, until 2026-11."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GETTEXT = re.compile(r"""(^|[^A-Za-z0-9_])_\(['"]""", re.M)


def test_every_translatable_file_is_in_potfiles():
    listed = {line.strip() for line in (ROOT / 'po' / 'POTFILES').read_text().splitlines()
              if line.strip() and not line.startswith('#')}
    sources = [p for p in (ROOT / 'src').rglob('*.py')] + [p for p in (ROOT / 'data' / 'resources').rglob('*.blp')]
    missing = sorted(str(p.relative_to(ROOT)) for p in sources
                     if GETTEXT.search(p.read_text()) and str(p.relative_to(ROOT)) not in listed)
    assert missing == []


def test_potfiles_names_only_files_that_exist():
    listed = [line.strip() for line in (ROOT / 'po' / 'POTFILES').read_text().splitlines()
              if line.strip() and not line.startswith('#')]
    assert [f for f in listed if not (ROOT / f).exists()] == []
