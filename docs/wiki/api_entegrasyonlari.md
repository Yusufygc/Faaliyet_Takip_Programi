# API Entegrasyonları

3 harici API: TMDB (film/dizi), RAWG (oyun), Open Library (kitap; 2026-10-31'de Google Books yerine geçti). Tümü `ApiService` sınıfı üzerinden erişilir.

Bağlantılar: [[index]] | [[log]] | [[servisler]] | [[mimari_genel_bakis]] | [[veritabani]]

---

## API Özeti

| API | Kategori | Kimlik Doğrulama | Ücretsiz Limit |
|-----|----------|-----------------|----------------|
| TMDB v3 | Film, Dizi | `api_key` query param | ~1000 istek/gün |
| RAWG | Oyun | `key` query param | 20.000 istek/ay |
| Open Library | Kitap | Anahtarsız (User-Agent ile) | Makul kullanım |

API anahtarları `keyring` ile güvenli saklanır, `.env` kullanılmaz. Detay: [[kontrolcüler]]

---

## TMDB

**Base URL:** `https://api.themoviedb.org/3`

### Kullanılan Endpoint'ler

| Endpoint | Kullanım |
|----------|----------|
| `/discover/movie` | Tarih aralığı, tür, ülke filtreli film arama |
| `/movie/top_rated` | En iyi filmler |
| `/movie/popular` | En popüler filmler |
| `/movie/upcoming` | Yakında çıkacaklar |
| `/movie/{id}` | Kült film detayı (tek tek çekme) |
| `/discover/tv` | Dizi keşif |
| `/tv/top_rated` | En iyi diziler |
| `/tv/popular` | En popüler diziler |
| `/tv/on_the_air` | Yakında başlayacak diziler |
| `/tv/{id}` | Kült dizi detayı |

### Ortak Parametreler
- `language=tr-TR` — Türkçe içerik
- `with_origin_country=TR` — Türkçe yapım filtresi
- `page` — Sayfalama
- Poster URL: `https://image.tmdb.org/t/p/w500{poster_path}`

### Sayfa Başına İçerik
`ITEMS_PER_PAGE = 12` (services/api_service.py)

---

## RAWG

**Base URL:** `https://api.rawg.io/api`

### Kullanılan Endpoint'ler

| Endpoint | Kullanım |
|----------|----------|
| `/games` | Tüm oyun sorguları (filtreler parametre ile) |

### Önemli Parametreler
- `ordering=-added` → Popüler
- `ordering=-metacritic`, `metacritic=80,100` → En iyi
- `ordering=released` → Yakında çıkacaklar
- `dates=YYYY-MM-DD,YYYY-MM-DD` → Tarih aralığı
- `genres=<slug>` → Tür filtresi (örn: `action`, `rpg`)

**Not:** RAWG'da Türkçe yapım filtresi yoktur; `is_turkish` bayrağı oyunlar için görmezden gelinir.

---

## Open Library (Kitap)

Google Books anahtarsız kullanımda `429 Quota exceeded ... Queries per day` verdiği için (2026-10-31'de canlı doğrulandı) kaldırıldı.

**Arama:** `https://openlibrary.org/search.json` — `fields=key,title,author_name,first_publish_year,cover_i,ratings_average,ratings_count`

- `q=subject:"{subject}"` + dönem sorgusu (`first_publish_year:[A TO B]`, `ratings_count:[N TO *]`); Türkçe: `language:tur` (eser Türkçe baskısı varsa; başlık İngilizce kalabilir)
- `sort=rating|readinglog|new`, `page`, `limit=12`
- Kapak: `https://covers.openlibrary.org/b/id/{cover_i}-M.jpg`; kapağı olmayan sonuç atlanır
- Rating: `ratings_average * 2` (5 üzerinden → 10 üzerinden)
- Dönem eşlemesi `BookApiService._period_query`: `this_month` = bu yıl, `last_year` = geçen yıl, `new_releases` = son 2 yıl, `all_time_best` = puana göre (≥20 oy), `must_see` = `readinglog`, `cult_classics` = 1995 öncesi, `hidden_gems` = 5-20 oy
- **Ayrıntı:** `https://openlibrary.org{work_key}.json` (`/works/OL...W`) → `description`, `subjects`; yazar/yayınevi/sayfa sayısı bu ucta yok
- Kapak servisi (`CoverFetchService._open_library`): `search.json?title=...` → `cover_i`
- Sınırlar: "Yakında Gelecekler" kitapta zayıf (az sonuç, puansız); Türkçe filtre eserin Türkçe baskısına bakar

---

## Keşfet: çoklu tür, yıl, anime ve +18 filtresi (2026-10-31)

- **Çoklu tür (`DiscoverFilters.genres`, `genre_mode`):** TMDB `with_genres` VE için `,`, VEYA için `|` (canlı: 28,878 = 5.712 film; 28|878 = çok daha fazla). RAWG `genres=a,b` sunucuda **VEYA** döner → VE için istemci tarafında oyunun `genres` listesi süzülür (VE modunda sayfa 40 oyun istenip 12'ye indirilir). Open Library: `subject:"a" subject:"b"` (VE) / `(… OR …)` (VEYA).
  Tür listeleri genişletildi (`FILM_GENRES` 19, `DIZI_GENRES` 14, `OYUN_GENRES` 19, `KITAP_GENRES` 19); "Tümü" kalktı, boş seçim = hepsi.
- **Anime (Film/Dizi):** `with_genres` + animasyon (16) ve `with_original_language=ja` (VEYA modunda animasyon istemci tarafında süzülür). **Onluk yıl:** TMDB `primary_release_date` (film) / `first_air_date` (dizi), RAWG `dates`, Open Library `first_publish_year:[A TO B]`.
  Yıl yalnızca kendi tarih aralığı olmayan dönemlerde (En İyiler, Popüler, Kült, Gizli Hazineler) uygulanır; Bu Ay/Geçen Yıl/Yeni/Yakında/Sana Özel ve aramada pasiftir (`DATE_BASED_PERIODS`).
- **TMDB dönem davranışı değişti:** tür/yıl/anime seçiliyken `/popular`, `/top_rated`, `/upcoming` uçları yerine `discover` kullanılır (eskiden tür istemcide süzülüp 20 sonuç 12'ye kesiliyordu, liste boş kalabiliyordu). "En iyiler" + filtre → `vote_average.desc` + `vote_count.gte` (film 300, dizi 100). Film/dizi servisleri artık ortak `services/_tmdb_service.py` gövdesini paylaşır.
- **+18 (porno/hentai):** varsayılan **kapalı**, Keşfet filtre çubuğunda "+18 içerik" anahtarı (açarken onay penceresi), seçim `QSettings` `discover/showAdult` ile kalıcı. Kapalıyken:
  - sorgu düzeyi: TMDB `include_adult=false` + `without_keywords=198385,256466,155477` (hentai, erotic, softcore; canlı doğrulandı: virgül ve boru ikisi de tamamen dışlıyor), Open Library `-subject:"erotica" -subject:"hentai" …`;
  - öğe düzeyi (`services/content_filter.py`, her `_parse_item` `adult` bayrağı koyar; köprü `_visible_items` eler — liste, arama, Sana Özel, Rastgele aynı yoldan): TMDB `adult` bayrağı ∨ metin terimi; RAWG güçlü etiket (NSFW, hentai, …) ∨ ESRB `adults-only` ∨ (Nudity + Sexual Content ve ESRB derecesiz); Open Library konu başlıkları (`erotica`, `hentai`, …);
  - arama terimi kendisi açık içerik istiyorsa (ör. "hentai") ve anahtar kapalıysa o aramanın tüm sonuçları işaretlenir.
  Ana akım yapımlar işaretlenmez (testli: Sex Education, Basic Instinct, Witcher 3 vb.): `erotic*` yalnızca başlıkta, `hentai/porn*/xxx/nsfw/softcore` başlık+açıklamada aranır.
  **Sınır:** kusursuz değil — bayraksız, etiketsiz ve başlığında terim geçmeyen bir kayıt süzülemeyebilir; süzme sonrası bir sayfa 12'den az kart gösterebilir.

---

## Keşfet özellikleri (2026-10-31)

- **Arama:** `ApiService.search(kategori, sorgu, sayfa)` → TMDB `/search/movie|tv`, RAWG `/games?search=`, Open Library `search.json?q=`. Görseli/kapağı olmayan sonuçlar da döner; arama modunda dönem/tür/TR filtreleri uygulanmaz.
- **Sana özel (`for_you`, tip `personal`):** kullanıcının en yüksek puanlı (≥8) 3 faaliyeti tohum. Film/Dizi: TMDB başlık araması → `/{movie|tv}/{id}/recommendations`; Oyun: RAWG araması → tohumun türleri (`/games/{id}`) → o türlerde Metacritic ≥75 listesi.
  **Not:** RAWG `/games/{id}/suggested` ücretli plan ister (401), kullanılmaz. Kitap desteklenmez. Aynı içerik birden çok tohumda çıkarsa öne geçer; tohumlar ve kullanıcının zaten eklediği içerik çıkarılır. Tek sayfa.
- **Detay:** TMDB `append_to_response=credits,videos,watch/providers` → TR sağlayıcıları (`providers`: Abonelik/Kiralama/Satın alma) ve YouTube fragmanı (`linkUrl`, önce Türkçe); RAWG `stores` + `website`; Open Library eser bağlantısı.
- **Platform filtresi (Oyun):** RAWG `platforms` kimliği (`OYUN_PLATFORMS`: PC 4, PS5 187, PS4 18, Xbox Series 186, Xbox One 1, Switch 7).
- **İlgilenmiyorum:** `hidden_discover` tablosu (kategori + API kimliği); gösterimde süzülür, ham sonuç/önbellek değişmez. **Plana ekle:** Hedefler > "Keşfet Listem" klasörü, bu yıl kapsamı, durum `planned`.

---

## Öneri Periyotları

`services/recommendation_config.py::PERIODS` tanımlar:

| Periyot Key | Label | Tip |
|-------------|-------|-----|
| `this_month` | Bu Ayın Trendleri | `date_range` |
| `new_releases` | Yeni Çıkanlar | `new` |
| `all_time_best` | Tüm Zamanların En İyileri | `top_rated` |
| `must_see` | Mutlaka İzlenmeli | `popular` |
| `cult_classics` | Kült Klasikler | `cult` |
| `hidden_gems` | Gizli Hazineler | `hidden` |
| `upcoming` | Yakında Gelecekler | `upcoming` |

---

## Önbellek Sistemi

API sonuçları `recommendation_cache` tablosunda 7 gün saklanır:
- Cache hit → API çağrısı yapılmaz
- "Yenile" butonu → Cache temizlenir, taze veri çekilir
- "Eski Verileri Göster" → Cache'deki tüm önceki veriler görüntülenir

Detay: [[veritabani]]

---

## Rastgele Öneri

`ApiService.get_random_recommendation(category=None)`:
- Kategori belirtilmezse rastgele seçilir
- Periyotlar: `['all_time_best', 'must_see', 'cult_classics', 'hidden_gems']`
- Sayfa: 1-3 arası rastgele
- Fallback: başarısız olursa `must_see` kategori 1. sayfasından seçer
