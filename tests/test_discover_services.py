"""Keşfet servisleri: arama, "sana özel" birleştirme, yayın sağlayıcı/fragman ayrıştırma, platform filtresi (ağ yok)."""

from __future__ import annotations

import pytest

from services import _base_api_service as base
from services.api_service import ApiService
from services.book_api_service import BookApiService
from services.discover_filters import DiscoverFilters
from services.game_api_service import GameApiService
from services.movie_api_service import MovieApiService
from services.series_api_service import SeriesApiService


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def json(self) -> dict:
        return self._payload


@pytest.fixture()
def calls(monkeypatch: pytest.MonkeyPatch):
    """`_request_with_retry` yerine adres -> yanıt tablosu kullanır ve (adres, parametre) çağrılarını kaydeder."""
    recorded: list[tuple[str, dict]] = []
    routes: dict[str, dict] = {}

    def fake(self, url: str, params: dict, timeout: int = 10):
        recorded.append((url, dict(params)))
        for suffix, payload in routes.items():
            if url.endswith(suffix):
                return FakeResponse(payload(params) if callable(payload) else payload)
        return FakeResponse({})

    monkeypatch.setattr(base._BaseApiService, "_request_with_retry", fake)
    monkeypatch.setattr(base._BaseApiService, "_get_key", lambda self, name: "anahtar")
    return recorded, routes


def test_movie_details_parse_turkish_providers_and_pick_a_turkish_trailer_first(calls) -> None:
    _, routes = calls
    routes["/movie/7"] = {
        "genres": [{"name": "Dram"}],
        "runtime": 120,
        "credits": {"cast": [{"name": "Oyuncu A"}]},
        "watch/providers": {"results": {
            "US": {"flatrate": [{"provider_name": "Hulu"}]},
            "TR": {
                "flatrate": [{"provider_name": "Netflix"}, {"provider_name": "Disney Plus"}],
                "rent": [{"provider_name": "Apple TV"}],
            },
        }},
        "videos": {"results": [
            {"site": "YouTube", "type": "Trailer", "key": "ENG", "iso_639_1": "en"},
            {"site": "Vimeo", "type": "Trailer", "key": "VIM", "iso_639_1": "tr"},
            {"site": "YouTube", "type": "Trailer", "key": "TUR", "iso_639_1": "tr"},
        ]},
    }
    details = MovieApiService().fetch_details(7)
    assert details["providers"] == "Abonelik: Netflix, Disney Plus · Kiralama: Apple TV"
    assert details["linkUrl"] == "https://www.youtube.com/watch?v=TUR" and details["linkLabel"] == "Fragmanı İzle"
    assert details["runtime"] == "120 dk" and "Oyuncu A" in details["cast"]


def test_movie_details_without_providers_or_videos_leave_fields_empty(calls) -> None:
    _, routes = calls
    routes["/movie/8"] = {"genres": [], "credits": {"cast": []}}
    details = MovieApiService().fetch_details(8)
    assert details["providers"] == "" and details["linkUrl"] == ""


def test_personal_merges_seeds_prefers_repeats_and_excludes_the_seeds_themselves(calls) -> None:
    _, routes = calls
    routes["/search/movie"] = lambda params: {"results": [{"id": {"Film 1": 1, "Film 2": 2}[params["query"]]}]}
    routes["/movie/1/recommendations"] = {"results": [
        {"id": 2, "title": "Diğer tohum", "poster_path": "/s.jpg", "vote_average": 9.9},
        {"id": 10, "title": "Tekrar eden", "poster_path": "/b.jpg", "vote_average": 6.0},
        {"id": 11, "title": "Yüksek puanlı", "poster_path": "/c.jpg", "vote_average": 8.0},
        {"id": 12, "title": "Afişsiz", "poster_path": None, "vote_average": 9.0},
    ]}
    routes["/movie/2/recommendations"] = {"results": [
        {"id": 1, "title": "Tohumun kendisi", "poster_path": "/a.jpg", "vote_average": 9.5},
        {"id": 10, "title": "Tekrar eden", "poster_path": "/b.jpg", "vote_average": 6.0},
        {"id": 13, "title": "Orta puanlı", "poster_path": "/d.jpg", "vote_average": 7.0},
    ]}
    titles = [r["title"] for r in MovieApiService().fetch_personal(["Film 1", "Film 2"])]
    assert "Tohumun kendisi" not in titles and "Diğer tohum" not in titles and "Afişsiz" not in titles
    assert titles == ["Tekrar eden", "Yüksek puanlı", "Orta puanlı"]  # iki tohumda da çıkan öne geçer, sonra puan


def test_api_service_personal_is_empty_for_missing_seeds_and_supports_books(calls) -> None:
    _, routes = calls
    routes["/search.json"] = lambda params: (
        {"docs": [{"key": "/works/OL1W", "title": "Dune", "author_name": ["Frank Herbert"], "subject": ["Science fiction"], "cover_i": 1}]}
        if params.get("q") == "Dune"
        else {"docs": [{"key": "/works/OL2W", "title": "Dune Messiah", "author_name": ["Frank Herbert"], "cover_i": 2, "ratings_average": 4.2}]}
    )
    api = ApiService()
    assert api.get_personal("Film", []) == []
    book_recs = api.get_personal("Kitap", ["Dune"])
    assert [r["title"] for r in book_recs] == ["Dune Messiah"]
    assert "Frank Herbert" in book_recs[0]["reason"]


def test_tmdb_cult_uses_single_discover_request_with_turkish_and_decade(calls) -> None:
    recorded, routes = calls
    routes["/discover/movie"] = {"results": [{"id": 10, "title": "Kült Film", "poster_path": "/k.jpg"}]}
    items = MovieApiService().fetch("cult_classics", DiscoverFilters(year_range=(1990, 1999)), 1, True)
    assert [it["title"] for it in items] == ["Kült Film"]
    assert len(recorded) == 1
    params = recorded[-1][1]
    assert params["with_origin_country"] == "TR"
    assert params["primary_release_date.gte"] == "1990-01-01"
    assert params["primary_release_date.lte"] == "1999-12-31"


def test_tmdb_details_english_overview_fallback_and_similar(calls) -> None:
    _, routes = calls
    routes["/movie/99"] = {
        "overview": "",
        "genres": [{"name": "Bilim Kurgu"}],
        "credits": {"cast": []},
        "translations": {"translations": [{"iso_639_1": "en", "data": {"overview": "English summary text"}}]},
        "recommendations": {"results": [
            {"id": 101, "title": "Benzer 1", "poster_path": "/b1.jpg", "vote_average": 8.2, "release_date": "2020-01-01"},
            {"id": 102, "title": "Afişsiz", "poster_path": None, "vote_average": 7.0},
            {"id": 103, "title": "Hentai X", "poster_path": "/b3.jpg", "adult": True},
        ]},
    }
    details = MovieApiService().fetch_details(99)
    assert details["description"] == "English summary text"
    assert [s["title"] for s in details["similar"]] == ["Benzer 1"]


def test_tmdb_min_rating_and_sort_mode_reach_discover(calls) -> None:
    recorded, routes = calls
    routes["/discover/movie"] = {"results": []}
    MovieApiService().fetch("must_see", DiscoverFilters(min_rating=7.5, sort_mode="rating"), 1, False)
    params = _last(recorded, "/discover/movie")
    assert params["sort_by"] == "vote_average.desc"
    assert params["vote_average.gte"] == 7.5
    assert params["vote_count.gte"] == 100


def test_game_periods_use_distinct_queries(calls) -> None:
    recorded, routes = calls
    routes["/games"] = {"results": [
        {"id": 1, "name": "Dev Oyun", "background_image": "a.jpg", "ratings_count": 5000, "rating": 4.5, "metacritic": 90, "genres": [{"name": "RPG"}]},
        {"id": 2, "name": "Gizli Oyun", "background_image": "b.jpg", "ratings_count": 200, "rating": 4.3, "metacritic": 84, "genres": [{"name": "Indie"}]},
    ]}
    games = GameApiService()

    games.fetch("all_time_best", DiscoverFilters(), 1, False)
    p_best = dict(recorded[-1][1])
    games.fetch("cult_classics", DiscoverFilters(), 1, False)
    p_cult = dict(recorded[-1][1])
    hidden = games.fetch("hidden_gems", DiscoverFilters(), 1, False)
    p_hidden = dict(recorded[-1][1])

    assert p_best["ordering"] == "-metacritic" and p_best["metacritic"] == "82,100"
    assert p_cult["ordering"] == "-rating" and "dates" in p_cult
    assert p_hidden["page_size"] == 40
    assert [g["title"] for g in hidden] == ["Gizli Oyun"]
    assert "Indie" in hidden[0]["description"] and "Metacritic 84" in hidden[0]["description"]


def test_random_recommendation_excludes_hidden_and_owned(monkeypatch: pytest.MonkeyPatch) -> None:
    api = ApiService()
    items = [
        {"id": 1, "title": "Gizli Film"},
        {"id": 2, "title": "İzlediğim Film"},
        {"id": 3, "title": "Yeni Film"},
    ]
    monkeypatch.setattr(api, "get_recommendations", lambda *a, **k: [dict(i) for i in items])
    from utils import norm_key
    picked = api.get_random_recommendation(
        "Film",
        show_adult=False,
        exclude_ids={"1"},
        exclude_titles={norm_key("Film", "İzlediğim Film")},
    )
    assert picked["title"] == "Yeni Film"


def test_game_platform_filter_adds_platforms_param(calls) -> None:
    recorded, routes = calls
    routes["/games"] = {"results": [{"id": 3, "name": "Oyun", "background_image": "x.jpg", "rating": 4.0}]}
    GameApiService().fetch("must_see", DiscoverFilters(platform=187), 1, False)
    assert recorded[-1][1]["platforms"] == 187
    recorded.clear()
    GameApiService().fetch("must_see", DiscoverFilters(), 1, False)
    assert "platforms" not in recorded[-1][1]


def test_game_personal_uses_seed_genres_not_the_paid_suggested_endpoint(calls) -> None:
    recorded, routes = calls
    routes["/games"] = lambda params: (
        {"results": [{"id": 50, "name": "Tohum"}]} if "search" in params else
        {"results": [
            {"id": 50, "name": "Tohum", "background_image": "s.jpg", "rating": 4.9},
            {"id": 51, "name": "Benzer", "background_image": "b.jpg", "rating": 4.5},
        ]}
    )
    routes["/games/50"] = {"genres": [{"slug": "rpg"}, {"slug": "action"}, {"slug": "indie"}]}
    titles = [r["title"] for r in GameApiService().fetch_personal(["Tohum Oyun"])]
    assert titles == ["Benzer"]  # tohumun kendisi çıkarılır
    assert not any(url.endswith("/suggested") for url, _ in recorded)
    assert any(params.get("genres") == "rpg,action" for _, params in recorded)


def test_game_details_include_store_names_and_website(calls) -> None:
    _, routes = calls
    routes["/games/5"] = {
        "genres": [{"name": "RPG"}],
        "platforms": [{"platform": {"name": "PC"}}],
        "stores": [{"store": {"name": "Steam"}}, {"store": {"name": "GOG"}}],
        "website": "https://example.com/oyun",
    }
    details = GameApiService().fetch_details(5)
    assert details["stores"] == "Steam, GOG"
    assert details["linkUrl"] == "https://example.com/oyun" and details["linkLabel"] == "Resmi Site"


def test_book_search_keeps_items_without_cover_and_details_link_to_open_library(calls) -> None:
    _, routes = calls
    routes["/search.json"] = {"docs": [
        {"key": "/works/OL1W", "title": "Kapaklı", "author_name": ["A"], "cover_i": 11, "first_publish_year": 1999, "ratings_average": 4.0},
        {"key": "/works/OL2W", "title": "Kapaksız", "first_publish_year": 2001},
    ]}
    results = BookApiService().search("kitap")
    assert [r["title"] for r in results] == ["Kapaklı", "Kapaksız"]
    assert results[0]["image"].endswith("/11-M.jpg") and results[0]["rating"] == 8.0
    assert results[1]["image"] == ""

    routes["/works/OL1W.json"] = {"description": {"value": "Açıklama"}, "subjects": ["Roman"]}
    details = BookApiService().fetch_details("/works/OL1W")
    assert details["description"] == "Açıklama" and details["linkUrl"] == "https://openlibrary.org/works/OL1W"


def test_search_returns_nothing_for_blank_query() -> None:
    assert ApiService().search("Film", "   ") == []


# ---------------------------------------------------------------- tür / yıl / anime / +18 parametreleri


def _last(recorded, suffix):
    return next(params for url, params in reversed(recorded) if url.endswith(suffix))


def test_tmdb_multi_genre_and_vs_or_and_adult_exclusion(calls) -> None:
    recorded, routes = calls
    routes["/discover/movie"] = {"results": [{"id": 1, "title": "A", "poster_path": "/a.jpg"}]}
    movies = MovieApiService()

    movies.fetch("all_time_best", DiscoverFilters(genres=(28, 878)), 1, False)
    params = _last(recorded, "/discover/movie")
    assert params["with_genres"] == "28,878"            # VE
    assert params["sort_by"] == "vote_average.desc" and params["vote_count.gte"] == 300
    assert params["include_adult"] == "false" and params["without_keywords"] == "198385,256466,155477"

    movies.fetch("all_time_best", DiscoverFilters(genres=(28, 878), genre_mode="any"), 1, False)
    assert _last(recorded, "/discover/movie")["with_genres"] == "28|878"  # VEYA

    movies.fetch("all_time_best", DiscoverFilters(genres=(28,), show_adult=True), 1, False)
    params = _last(recorded, "/discover/movie")
    assert params["include_adult"] == "true" and "without_keywords" not in params


def test_tmdb_unfiltered_lists_still_use_the_plain_endpoints(calls) -> None:
    recorded, routes = calls
    routes["/movie/popular"] = {"results": []}
    MovieApiService().fetch("must_see", DiscoverFilters(), 1, False)
    assert recorded[-1][0].endswith("/movie/popular")


def test_tmdb_anime_decade_and_tv_date_field(calls) -> None:
    recorded, routes = calls
    routes["/discover/movie"] = {"results": []}
    routes["/discover/tv"] = {"results": []}

    MovieApiService().fetch("must_see", DiscoverFilters(anime=True, year_range=(1990, 1999)), 1, False)
    params = _last(recorded, "/discover/movie")
    assert params["with_original_language"] == "ja" and params["with_genres"] == "16"
    assert params["primary_release_date.gte"] == "1990-01-01" and params["primary_release_date.lte"] == "1999-12-31"

    SeriesApiService().fetch("must_see", DiscoverFilters(genres=(18,), anime=True, year_range=(2010, 2019)), 1, False)
    params = _last(recorded, "/discover/tv")
    assert params["with_genres"] == "18,16"  # anime, VE modunda ek koşul olarak animasyon türünü ekler
    assert params["first_air_date.gte"] == "2010-01-01" and "primary_release_date.gte" not in params


def test_tmdb_date_based_periods_ignore_the_decade(calls) -> None:
    recorded, routes = calls
    routes["/discover/movie"] = {"results": []}
    MovieApiService().fetch("this_month", DiscoverFilters(year_range=(1990, 1999)), 1, False)
    params = _last(recorded, "/discover/movie")
    assert not params["primary_release_date.gte"].startswith("1990")  # dönemin kendi tarih aralığı kalır


def test_tmdb_search_sends_the_adult_switch(calls) -> None:
    recorded, routes = calls
    routes["/search/movie"] = {"results": []}
    MovieApiService().search("hentai", 1, False)
    assert _last(recorded, "/search/movie")["include_adult"] == "false"
    MovieApiService().search("hentai", 1, True)
    assert _last(recorded, "/search/movie")["include_adult"] == "true"


def test_tmdb_items_carry_the_adult_flag(calls) -> None:
    _, routes = calls
    routes["/discover/movie"] = {"results": [
        {"id": 1, "title": "Normal", "poster_path": "/a.jpg"},
        {"id": 2, "title": "Hentai Film", "poster_path": "/b.jpg"},
        {"id": 3, "title": "Bayraklı", "poster_path": "/c.jpg", "adult": True},
    ]}
    flags = {r["title"]: r["adult"] for r in MovieApiService().fetch("must_see", DiscoverFilters(genres=(28,)), 1, False)}
    assert flags == {"Normal": False, "Hentai Film": True, "Bayraklı": True}


def test_game_and_mode_filters_on_the_client_and_or_mode_does_not(calls) -> None:
    recorded, routes = calls
    routes["/games"] = {"results": [
        {"id": 1, "name": "Sadece Aksiyon", "background_image": "a.jpg", "genres": [{"slug": "action"}]},
        {"id": 2, "name": "Aksiyon RPG", "background_image": "b.jpg", "genres": [{"slug": "action"}, {"slug": "role-playing-games-rpg"}]},
    ]}
    flt = DiscoverFilters(genres=("action", "role-playing-games-rpg"))
    names = [r["title"] for r in GameApiService().fetch("must_see", flt, 1, False)]
    assert names == ["Aksiyon RPG"]  # sunucu VEYA döndürür, istemci VE uygular
    assert _last(recorded, "/games")["genres"] == "action,role-playing-games-rpg"

    names = [r["title"] for r in GameApiService().fetch("must_see", DiscoverFilters(genres=flt.genres, genre_mode="any"), 1, False)]
    assert names == ["Sadece Aksiyon", "Aksiyon RPG"]


def test_game_decade_sets_dates_only_for_non_date_periods(calls) -> None:
    recorded, routes = calls
    routes["/games"] = {"results": []}
    GameApiService().fetch("all_time_best", DiscoverFilters(year_range=(2000, 2009)), 1, False)
    assert _last(recorded, "/games")["dates"] == "2000-01-01,2009-12-31"
    GameApiService().fetch("last_year", DiscoverFilters(year_range=(2000, 2009)), 1, False)
    assert not _last(recorded, "/games")["dates"].startswith("2000")


def test_game_items_flag_adult_games(calls) -> None:
    _, routes = calls
    routes["/games"] = {"results": [
        {"id": 1, "name": "Normal", "background_image": "a.jpg", "tags": [{"name": "Singleplayer"}]},
        {"id": 2, "name": "Oyun X", "background_image": "b.jpg", "tags": [{"name": "NSFW"}]},
    ]}
    flags = {r["title"]: r["adult"] for r in GameApiService().fetch("must_see", DiscoverFilters(), 1, False)}
    assert flags == {"Normal": False, "Oyun X": True}


def test_book_query_builds_subject_year_and_adult_clauses(calls) -> None:
    recorded, routes = calls
    routes["/search.json"] = {"docs": []}
    books = BookApiService()

    books.fetch("all_time_best", DiscoverFilters(genres=("fantasy", "romance"), year_range=(1990, 1999)), 1, False)
    query = _last(recorded, "/search.json")["q"]
    assert 'subject:"fantasy" subject:"romance"' in query
    assert "first_publish_year:[1990 TO 1999]" in query
    assert '-subject:"erotica"' in query

    books.fetch("all_time_best", DiscoverFilters(genres=("fantasy", "romance"), genre_mode="any", show_adult=True), 1, False)
    query = _last(recorded, "/search.json")["q"]
    assert '(subject:"fantasy" OR subject:"romance")' in query and "-subject" not in query

    books.fetch("this_month", DiscoverFilters(year_range=(1990, 1999)), 1, False)
    assert "1990" not in _last(recorded, "/search.json")["q"]  # tarih bazlı dönemde onluk yok sayılır

    books.search("dune", 1, False)
    assert _last(recorded, "/search.json")["q"].startswith("dune") and "-subject" in _last(recorded, "/search.json")["q"]
    books.search("dune", 1, True)
    assert "-subject" not in _last(recorded, "/search.json")["q"]


def test_book_items_flag_erotica_subjects(calls) -> None:
    _, routes = calls
    routes["/search.json"] = {"docs": [
        {"key": "/works/OL1W", "title": "Dune", "cover_i": 1, "subject": ["Science fiction"]},
        {"key": "/works/OL2W", "title": "Bound", "cover_i": 2, "subject": ["Erotica"]},
    ]}
    flags = {r["title"]: r["adult"] for r in BookApiService().fetch("all_time_best", DiscoverFilters(), 1, False)}
    assert flags == {"Dune": False, "Bound": True}


def test_random_recommendation_drops_adult_items_when_switch_is_off(monkeypatch: pytest.MonkeyPatch) -> None:
    api = ApiService()
    items = [{"title": "Normal", "adult": False}, {"title": "Hentai", "adult": True}]
    monkeypatch.setattr(api, "get_recommendations", lambda *a, **k: [dict(i) for i in items])
    for _ in range(10):
        assert api.get_random_recommendation("Film", show_adult=False)["title"] == "Normal"
