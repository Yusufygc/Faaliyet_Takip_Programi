# -*- coding: utf-8 -*-
"""
Keşfet & Öneriler modülü için yapılandırma dosyası.
Periyotlar, türler ve API sabitleri burada tanımlanır.
"""

# ============================================================================
# PERİYOT / DÖNEM TANIMLARI
# ============================================================================
# Her periyodun bir key'i, görünen adı ve API parametreleri var

PERIODS = {
    "this_month": {
        "name": "Bu Ayın Trendleri",
        "description": "Bu ay çıkan popüler içerikler",
        "type": "date_range"
    },
    "last_year": {
        "name": "Geçen Yılın Efsaneleri",
        "description": "Geçen yıl çıkan en iyiler",
        "type": "date_range"
    },
    "all_time_best": {
        "name": "Tüm Zamanların En İyileri",
        "description": "Tüm zamanların en yüksek puanlı içerikleri",
        "type": "top_rated"
    },
    "must_see": {
        "name": "Mutlaka İzlenmeli/Oynanmalı",
        "description": "En popüler ve beğenilen içerikler",
        "type": "popular"
    },
    "cult_classics": {
        "name": "Kült Klasikler",
        "description": "Kült statüsü kazanmış efsaneler",
        "type": "cult"
    },
    "hidden_gems": {
        "name": "Gizli Hazineler",
        "description": "Az bilinen ama kaliteli içerikler",
        "type": "hidden"
    },
    "new_releases": {
        "name": "Yeni Çıkanlar",
        "description": "Son 3 ayda çıkan içerikler",
        "type": "new"
    },
    "upcoming": {
        "name": "Yakında Gelecekler",
        "description": "Yakında çıkacak beklenen içerikler",
        "type": "upcoming"
    },
    "for_you": {
        "name": "Sana Özel",
        "description": "Yüksek puan verdiklerine göre öneriler",
        "type": "personal"
    }
}

# Kategoriye göre dönem adı/kapsam farkları (bridge `periods` özelliği uygular)
PERIOD_NAME_OVERRIDES = {
    "Oyun": {"must_see": "Mutlaka Oynanmalı"},
    "Film": {"must_see": "Mutlaka İzlenmeli"},
    "Dizi": {"must_see": "Mutlaka İzlenmeli"},
    "Kitap": {
        "this_month": "Bu Yılın Öne Çıkanları",
        "last_year": "Geçen Yılın Öne Çıkanları",
        "new_releases": "Son 2 Yılın Kitapları",
        "must_see": "Mutlaka Okunmalı",
    },
}
# Anlamlı sonuç vermeyen dönemler kategori seçicisinden çıkarılır
PERIOD_EXCLUDED = {"Kitap": {"upcoming", "for_you"}}

# Period key listesi (UI için sıralı)
PERIOD_ORDER = [
    "for_you",
    "this_month",
    "new_releases",
    "all_time_best",
    "must_see",
    "cult_classics",
    "hidden_gems",
    "last_year",
    "upcoming"
]

# ============================================================================
# TÜR / KATEGORİ TANIMLARI
# ============================================================================

# TMDB Film Türleri (Tümü yok: boş seçim = hepsi; çoklu seçim VE/VEYA)
FILM_GENRES = {
    "Aksiyon": 28,
    "Macera": 12,
    "Animasyon": 16,
    "Komedi": 35,
    "Suç": 80,
    "Belgesel": 99,
    "Dram": 18,
    "Aile": 10751,
    "Fantastik": 14,
    "Tarih": 36,
    "Korku": 27,
    "Müzik": 10402,
    "Gizem": 9648,
    "Romantik": 10749,
    "Bilim Kurgu": 878,
    "TV Filmi": 10770,
    "Gerilim": 53,
    "Savaş": 10752,
    "Vahşi Batı": 37,
}

# TMDB Dizi Türleri
DIZI_GENRES = {
    "Aksiyon & Macera": 10759,
    "Animasyon": 16,
    "Komedi": 35,
    "Suç": 80,
    "Belgesel": 99,
    "Dram": 18,
    "Aile": 10751,
    "Çocuk": 10762,
    "Gizem": 9648,
    "Reality": 10764,
    "Bilim Kurgu & Fantezi": 10765,
    "Pembe Dizi": 10766,
    "Savaş & Politik": 10768,
    "Vahşi Batı": 37,
}

# RAWG Oyun Türleri
OYUN_GENRES = {
    "Aksiyon": "action",
    "Indie": "indie",
    "Macera": "adventure",
    "RPG": "role-playing-games-rpg",
    "Strateji": "strategy",
    "Shooter": "shooter",
    "Casual": "casual",
    "Simülasyon": "simulation",
    "Bulmaca": "puzzle",
    "Arcade": "arcade",
    "Platform": "platformer",
    "MMO": "massively-multiplayer",
    "Yarış": "racing",
    "Spor": "sports",
    "Dövüş": "fighting",
    "Aile": "family",
    "Masa Oyunu": "board-games",
    "Kart": "card",
    "Eğitici": "educational",
}

# Open Library Kitap Türleri (subject search)
KITAP_GENRES = {
    "Dünya Klasikleri": "classic literature",
    "Gerilim": "thriller",
    "Romantik": "romance",
    "Bilim Kurgu": "science fiction",
    "Fantastik": "fantasy",
    "Korku": "horror",
    "Macera": "adventure",
    "Tarih": "history",
    "Gizem": "mystery",
    "Polisiye": "detective fiction",
    "Genç Yetişkin": "young adult",
    "Çocuk": "juvenile fiction",
    "Çizgi Roman": "comics",
    "Biyografi": "biography",
    "Felsefe": "philosophy",
    "Psikoloji": "psychology",
    "Kişisel Gelişim": "self-help",
    "Mutfak": "cooking",
    "Sanat": "art",
}

# Onluk yıl filtresi (Keşfet): ad -> (başlangıç yılı, bitiş yılı); "Tümü" (None) filtre yok
DECADES = {
    "Tümü": None,
    "2020'ler": (2020, 2029),
    "2010'lar": (2010, 2019),
    "2000'ler": (2000, 2009),
    "1990'lar": (1990, 1999),
    "1980'ler": (1980, 1989),
    "1980 öncesi": (1900, 1979),
}
# Yıl filtresinin uygulanamadığı (kendi tarih aralığı olan / tohuma dayalı) dönem anahtarları
DATE_BASED_PERIODS = frozenset({"this_month", "last_year", "new_releases", "upcoming", "for_you"})

# RAWG platform kimlikleri (Oyun filtresi)
OYUN_PLATFORMS = {
    "Tümü": None,
    "PC": 4,
    "PlayStation 5": 187,
    "PlayStation 4": 18,
    "Xbox Series X/S": 186,
    "Xbox One": 1,
    "Nintendo Switch": 7,
}

# ============================================================================
# KÜLT KLASİKLER LİSTESİ (TMDB ID'leri)
# ============================================================================
# Bu manuel listeler, API'nin bulamayacağı klasikleri garantilemek için

CULT_MOVIE_IDS = [
    550,    # Fight Club
    680,    # Pulp Fiction
    238,    # The Godfather
    424,    # Schindler's List
    389,    # 12 Angry Men
    129,    # Spirited Away
    497,    # The Green Mile
    13,     # Forrest Gump
    155,    # The Dark Knight
    278,    # The Shawshank Redemption
]

CULT_SERIES_IDS = [
    1396,   # Breaking Bad
    1399,   # Game of Thrones
    60625,  # Rick and Morty
    1418,   # The Big Bang Theory
    1100,   # How I Met Your Mother
    456,    # The Simpsons
    2316,   # The Office
    4614,   # Lost
    1402,   # The Walking Dead
    66732,  # Stranger Things
]

# ============================================================================
# API YAPILANDIRMASI
# ============================================================================

# Minimum puan eşikleri
MIN_VOTE_COUNT = 100  # Minimum oy sayısı (gizli hazineler hariç)
MIN_RATING_ALL_TIME = 8.0  # Tüm zamanların en iyileri için min puan
MIN_RATING_CULT = 7.5  # Kült klasikler için min puan
