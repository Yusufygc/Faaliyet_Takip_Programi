# services/discover_filters.py
"""Keşfet isteklerinin ortak filtre kümesi (tür, yıl, platform, anime, +18)."""
from dataclasses import dataclass


@dataclass(frozen=True)
class DiscoverFilters:
    genres: tuple = ()            # API değerleri: TMDB kimliği, RAWG slug'ı ya da Open Library konusu
    genre_mode: str = "all"       # "all" = seçilen türlerin hepsi (VE), "any" = herhangi biri (VEYA)
    platform: int | None = None   # RAWG platform kimliği (yalnızca Oyun)
    year_range: tuple | None = None   # (başlangıç yılı, bitiş yılı); tarih bazlı dönemlerde yok sayılır
    anime: bool = False           # Film/Dizi: Animasyon + Japonca orijinal dil
    show_adult: bool = False      # +18 anahtarı
    min_rating: float = 0.0       # En düşük puan (0 = hepsi)
    sort_mode: str = "default"    # default | rating | year | title

    @property
    def any_mode(self) -> bool:
        return self.genre_mode == "any"

    @property
    def narrowed(self) -> bool:
        """Tür/yıl/anime/min puan/sıralama seçili mi (popüler/en iyi uçları yerine discover gerekir)."""
        return bool(self.genres or self.anime or self.year_range or self.min_rating > 0 or self.sort_mode != "default")

    def year_dates(self):
        """year_range'i ("YYYY-01-01", "YYYY-12-31") çiftine çevirir."""
        if not self.year_range:
            return None
        start, end = self.year_range
        return f"{start}-01-01", f"{end}-12-31"

    @classmethod
    def build(cls, genres=None, filters: dict | None = None) -> "DiscoverFilters":
        """Köprüden gelen (`genres`, `filters` sözlüğü) değerlerden oluşturur; tek değer/liste/None kabul eder."""
        filters = filters or {}
        if genres is None or genres == "":
            genre_values = ()
        elif isinstance(genres, (list, tuple, set)):
            genre_values = tuple(genres)
        else:
            genre_values = (genres,)
        year_range = filters.get("year_range")
        return cls(
            genres=genre_values,
            genre_mode=filters.get("genre_mode", "all"),
            platform=filters.get("platform"),
            year_range=tuple(year_range) if year_range else None,
            anime=bool(filters.get("anime", False)),
            show_adult=bool(filters.get("show_adult", False)),
            min_rating=float(filters.get("min_rating") or 0.0),
            sort_mode=str(filters.get("sort_mode") or "default"),
        )
