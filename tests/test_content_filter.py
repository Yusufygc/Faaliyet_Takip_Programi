"""+18 (porno/hentai) tanıma kuralları: açık içerik işaretlenir, ana akım yapımlar işaretlenmez."""

from __future__ import annotations

import pytest

from services import content_filter as cf


@pytest.mark.parametrize("title", ["Hentai Kazoku", "Xxx Girls", "Porno Night", "NSFW Quest", "The Erotic Traveler", "Erotica 3"])
def test_explicit_titles_are_flagged(title: str) -> None:
    assert cf.is_adult_text(title) is True


@pytest.mark.parametrize("title", ["Sex Education", "Basic Instinct", "Sexy Beast", "The Witcher 3", "Dune", "Grease"])
def test_mainstream_titles_are_not_flagged(title: str) -> None:
    assert cf.is_adult_text(title) is False


def test_strong_terms_in_overview_flag_but_erotic_only_counts_in_titles() -> None:
    assert cf.is_adult_text("Bir Film", "An uncensored hentai anthology") is True
    assert cf.is_adult_text("Bir Film", "A stylish erotic thriller about a detective") is False  # ana akım türü


def test_tmdb_adult_flag_or_text() -> None:
    assert cf.tmdb_item_adult({"adult": True}, "Normal") is True
    assert cf.tmdb_item_adult({"adult": False, "overview": "Sıradan bir hikaye"}, "Normal") is False
    assert cf.tmdb_item_adult({"adult": False}, "Hentai Princess") is True


def test_rawg_tags_and_esrb() -> None:
    assert cf.rawg_item_adult({"name": "Oyun", "tags": [{"name": "NSFW"}]}) is True
    assert cf.rawg_item_adult({"name": "Oyun", "tags": [{"name": "Singleplayer"}], "esrb_rating": {"slug": "adults-only"}}) is True
    # Nudity + Sexual Content tek başına ana akım olgun oyunlarda da var (ESRB derecesi olan): işaretlenmez
    witcher = {"name": "The Witcher 3", "tags": [{"name": "Nudity"}, {"name": "Sexual Content"}], "esrb_rating": {"slug": "mature"}}
    assert cf.rawg_item_adult(witcher) is False
    # derecesiz oyunda aynı iki etiket açık içerik sayılır
    unrated = {"name": "Bilinmeyen Oyun", "tags": [{"name": "Nudity"}, {"name": "Sexual Content"}], "esrb_rating": None}
    assert cf.rawg_item_adult(unrated) is True
    assert cf.rawg_item_adult({"name": "Portal 2", "tags": [{"name": "Puzzle"}], "esrb_rating": {"slug": "everyone-10-plus"}}) is False


def test_book_subjects() -> None:
    assert cf.book_doc_adult({"title": "Bound by Honor", "subject": ["Erotica", "Romance"]}) is True
    assert cf.book_doc_adult({"title": "Manga", "subject": ["Yaoi hentai"]}) is True
    assert cf.book_doc_adult({"title": "Dune", "subject": ["Science fiction", "Ecology"]}) is False
    assert cf.book_doc_adult({"title": "Dune"}) is False


def test_tmdb_keyword_ids_and_book_clause_are_defined() -> None:
    assert set(cf.TMDB_ADULT_KEYWORD_IDS) == {198385, 256466, 155477}
    assert cf.BOOK_EXCLUSION_CLAUSE.startswith(" -subject:") and '"erotica"' in cf.BOOK_EXCLUSION_CLAUSE
