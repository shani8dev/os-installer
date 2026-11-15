# SPDX-License-Identifier: GPL-3.0-or-later
"""A language is offered only when its locale exists, and `locale -a`'s
spelling (hi_IN.utf8) matches the one asked for (hi_IN.UTF-8). Before, no
generated locale ever matched, so every language read as unavailable."""

from os_installer import language_provider as lp


def _locales(monkeypatch, listing):
    class Done:
        stdout = listing
    monkeypatch.setattr(lp, '_available_locales', None)
    monkeypatch.setattr(lp.subprocess, 'run', lambda *a, **k: Done())


def test_locale_a_spelling_matches(monkeypatch):
    _locales(monkeypatch, 'C\nC.utf8\nPOSIX\nen_US.utf8\nhi_IN.utf8\nmr_IN.utf8\n')
    assert lp._locale_available('hi_IN.UTF-8')
    assert lp._locale_available('mr_IN.UTF-8')
    assert lp._locale_available('en_US.UTF-8')


def test_missing_locale_is_unavailable(monkeypatch):
    _locales(monkeypatch, 'C.utf8\nen_US.utf8\n')
    assert not lp._locale_available('hi_IN.UTF-8')


def test_only_available_languages_are_offered():
    provider = lp.LanguageProvider.__new__(lp.LanguageProvider)
    provider.all_languages = [lp.LanguageInfo('English', 'en', 'en_US.UTF-8'),
                              lp.LanguageInfo('hi', 'hi', 'hi_IN.UTF-8', False)]
    provider.assert_preloaded = lambda: None
    assert [i.code for i in provider.get_available_languages()] == ['en']


def test_glibc_locales_bare_name(monkeypatch):
    # glibc-locales lists a UTF-8-by-default locale without its codeset
    _locales(monkeypatch, 'C.utf8\nen_US.utf8\nhi_IN\nmr_IN\n')
    assert lp._locale_available('hi_IN.UTF-8') and lp._locale_available('mr_IN.UTF-8')


def test_featured_languages_come_first_in_order(monkeypatch):
    real = lp.config.get
    monkeypatch.setattr(lp.config, 'get', lambda k: ['en', 'hi', 'mr'] if k == 'featured_languages' else real(k))
    infos = [lp.LanguageInfo('Dansk', 'da', 'da_DK.UTF-8'), lp.LanguageInfo('मराठी', 'mr', 'mr_IN.UTF-8'),
             lp.LanguageInfo('English (United States)', 'en_US', 'en_US.UTF-8'),
             lp.LanguageInfo('हिंदी', 'hi', 'hi_IN.UTF-8'), lp.LanguageInfo('Bahasa Indonesia', 'id', 'id_ID.UTF-8')]
    infos.sort(key=lambda k: lp._featured_rank(k.code, k.name))
    assert [i.code for i in infos] == ['en_US', 'hi', 'mr', 'id', 'da']


def test_no_featured_languages_is_alphabetical(monkeypatch):
    real = lp.config.get
    monkeypatch.setattr(lp.config, 'get', lambda k: [] if k == 'featured_languages' else real(k))
    names = ['Dansk', 'Bahasa Indonesia']
    assert sorted(names, key=lambda n: lp._featured_rank('xx', n)) == ['Bahasa Indonesia', 'Dansk']
