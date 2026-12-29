# services/book_api_service.py
"""Kitap önerileri: Open Library (https://openlibrary.org) — API anahtarı gerektirmez.

Google Books anahtarsız kullanımda günlük kota hatası (429) verdiği için yerine geçti.
Arama `search.json`, ayrıntı `works/<id>.json`, kapak `covers.openlibrary.org` üzerinden gelir."""
import datetime

from logger_setup import logger
from services._base_api_service import _BaseApiService, ITEMS_PER_PAGE, _SEED_CACHE_TTL_SEC
from services.content_filter import BOOK_EXCLUSION_CLAUSE, book_doc_adult
from services.discover_filters import DiscoverFilters
from exceptions import RateLimitError, ApiError

OPEN_LIBRARY_BASE = "https://openlibrary.org"
COVER_URL = "https://covers.openlibrary.org/b/id/{cover_id}-M.jpg"
SEARCH_FIELDS = "key,title,author_name,first_publish_year,cover_i,ratings_average,ratings_count,subject"

# Dönem -> (sıralama, ek sorgu). Open Library'de "bu ay" kavramı yok: yıl aralığına çevrilir.
_MIN_RATINGS = 20


class BookApiService(_BaseApiService):

    def _period_query(self, period: str, flt: DiscoverFilters | None = None) -> tuple[str, str]:
        """Dönem anahtarına göre (sort, ek sorgu parçası) döndürür.

        Kullanıcının yıl aralığı (onluk) yalnızca kendi yıl kısıtı olmayan dönemlerde uygulanır."""
        year = datetime.datetime.now().year
        user_years = f"first_publish_year:[{flt.year_range[0]} TO {flt.year_range[1]}]" if flt and flt.year_range else ""
        if period == 'this_month':
            sort, extra = "rating", f"first_publish_year:[{year} TO {year}]"
        elif period == 'last_year':
            sort, extra = "rating", f"first_publish_year:[{year - 1} TO {year - 1}]"
        elif period == 'new_releases':
            sort, extra = "rating", f"first_publish_year:[{year - 1} TO {year}]"
        elif period == 'upcoming':
            sort, extra = "new", f"first_publish_year:[{year + 1} TO {year + 2}]"
        elif period == 'cult_classics':
            sort, extra = "rating", f"{user_years or 'first_publish_year:[* TO 1995]'} ratings_count:[{_MIN_RATINGS * 3} TO *]"
        elif period == 'hidden_gems':
            sort, extra = "rating", f"{user_years} ratings_count:[5 TO {_MIN_RATINGS}]".strip()
        elif period == 'must_see':
            sort, extra = "readinglog", user_years
        else:
            sort, extra = "rating", f"{user_years} ratings_count:[{_MIN_RATINGS} TO *]".strip()

        if flt and flt.sort_mode == "year":
            sort = "new"
        elif flt and flt.sort_mode == "rating":
            sort = "rating"
        return sort, extra

    @staticmethod
    def _subject_clause(flt: DiscoverFilters) -> str:
        """Seçilen türler: VE -> `subject:"a" subject:"b"`, VEYA -> `(subject:"a" OR subject:"b")`; hiçbiri -> fiction."""
        subjects = [f'subject:"{s}"' for s in flt.genres] or ['subject:"fiction"']
        if len(subjects) > 1 and flt.any_mode:
            return "(" + " OR ".join(subjects) + ")"
        return " ".join(subjects)

    def fetch(self, period, flt: DiscoverFilters | None = None, page=1, is_turkish=False) -> list:
        flt = flt or DiscoverFilters()
        sort, extra = self._period_query(period, flt)
        query = self._subject_clause(flt)
        if extra:
            query += f" {extra}"
        if is_turkish:
            query += " language:tur"
        if not flt.show_adult:
            query += BOOK_EXCLUSION_CLAUSE

        params = {
            'q': query,
            'sort': sort,
            'page': max(1, int(page)),
            'limit': ITEMS_PER_PAGE,
            'fields': SEARCH_FIELDS,
        }
        try:
            response = self._request_with_retry(f"{OPEN_LIBRARY_BASE}/search.json", params, timeout=15)
            return self._parse_response(response.json())
        except RateLimitError:
            logger.warning("Open Library rate limit aşıldı.")
            return []
        except ApiError as e:
            logger.error(f"Open Library API hatası: {e}")
            return []
        except Exception as e:
            logger.error(f"Open Library API beklenmeyen hata: {e}")
            return []

    def search(self, query, page=1, show_adult=False) -> list:
        """Başlık/yazar araması (Open Library); kapağı olmayan sonuçlar da döner."""
        params = {
            'q': query if show_adult else f"{query}{BOOK_EXCLUSION_CLAUSE}",
            'page': max(1, int(page)),
            'limit': ITEMS_PER_PAGE,
            'fields': SEARCH_FIELDS,
        }
        try:
            response = self._request_with_retry(f"{OPEN_LIBRARY_BASE}/search.json", params, timeout=15)
            return self._parse_response(response.json(), require_cover=False)
        except RateLimitError:
            logger.warning("Open Library arama rate limit aşıldı.")
        except ApiError as e:
            logger.error(f"Open Library arama hatası: {e}")
        except Exception as e:
            logger.error(f"Open Library arama beklenmeyen hata: {e}")
        return []

    def _resolve_book_seed(self, title: str, seed_cache=None) -> tuple[str, list[str], str]:
        """Tohum kitabı Open Library'de arar; (ilk yazar, ilk 2 anlamlı konu, eser anahtarı) döndürür."""
        from utils import norm_key

        cache_key = f"seed:book:{norm_key('Kitap', title)}"
        if seed_cache is not None:
            cached = seed_cache.get(cache_key)
            if isinstance(cached, dict) and (cached.get("author") or cached.get("subjects")):
                return str(cached.get("author") or ""), list(cached.get("subjects") or []), str(cached.get("key") or "")

        resp = self._request_with_retry(
            f"{OPEN_LIBRARY_BASE}/search.json",
            {'q': title, 'limit': 1, 'fields': SEARCH_FIELDS},
            timeout=10,
        ).json()
        docs = resp.get('docs') or []
        if not docs:
            return "", [], ""
        doc = docs[0]
        author = str((doc.get('author_name') or [""])[0] or "").strip()
        subjects = [
            str(s).strip()
            for s in (doc.get('subject') or [])
            if s and 3 <= len(str(s).strip()) <= 32
        ][:2]
        work_key = str(doc.get('key') or "")
        if seed_cache is not None and (author or subjects):
            seed_cache.set(
                cache_key,
                {"author": author, "subjects": subjects, "key": work_key},
                _SEED_CACHE_TTL_SEC,
            )
        return author, subjects, work_key

    def fetch_personal(self, titles, seed_cache=None) -> list:
        """Sevilen kitapların yazar ve konularına göre Open Library önerileri."""
        from utils import norm_key

        seeds = self._normalize_seeds(titles)[:2]
        if not seeds:
            return []
        seed_keys = {norm_key('Kitap', t) for t, _ in seeds}
        scored: dict = {}

        for title, weight in seeds:
            try:
                author, subjects, work_key = self._resolve_book_seed(title, seed_cache=seed_cache)
                queries: list[tuple[str, str, float]] = []
                if author:
                    queries.append((f'author:"{author}"{BOOK_EXCLUSION_CLAUSE}', f"{author} eseri", weight + 0.5))
                if subjects:
                    sub_q = " OR ".join(f'subject:"{s}"' for s in subjects)
                    queries.append((f"({sub_q}){BOOK_EXCLUSION_CLAUSE}", f"{title} ile benzer konular", weight))
                for q_str, reason_txt, q_weight in queries:
                    resp = self._request_with_retry(
                        f"{OPEN_LIBRARY_BASE}/search.json",
                        {'q': q_str, 'sort': 'rating', 'limit': 10, 'fields': SEARCH_FIELDS},
                        timeout=10,
                    )
                    for parsed in self._parse_response(resp.json(), require_cover=True):
                        p_title = (parsed.get('title') or '').lower()
                        p_key = norm_key('Kitap', parsed.get('title') or '')
                        if parsed.get('id') == work_key or p_key in seed_keys:
                            continue
                        if any(tag in p_title for tag in ("(adaptation)", "(abridged)", "study guide", "sparknotes")):
                            continue
                        if parsed.get('adult'):
                            continue
                        entry = scored.setdefault(parsed['id'], [parsed, 0.0, reason_txt])
                        entry[1] += q_weight
            except (ApiError, RateLimitError):
                continue
            except Exception as e:
                logger.error(f"Kitap sana özel öneri hatası: {e}")
                continue

        ordered = sorted(scored.values(), key=lambda e: (-e[1], -(e[0].get('rating') or 0)))
        results = []
        for parsed, _score, reason_txt in ordered[:ITEMS_PER_PAGE]:
            parsed['reason'] = reason_txt
            results.append(parsed)
        return results

    def fetch_seed_similar(self, seed_title, seed_cache=None) -> list:
        """Tek bir tohum kitaba benzer öneriler (vitrin şeridi için)."""
        return self.fetch_personal([(seed_title, 2.0)], seed_cache=seed_cache)[:14]

    def fetch_details(self, volume_id) -> dict:
        """`volume_id`: arama sonucundaki eser anahtarı (`/works/OL...W`)."""
        key = str(volume_id or "")
        if not key.startswith("/works/"):
            return {}
        try:
            resp = self._request_with_retry(f"{OPEN_LIBRARY_BASE}{key}.json", {}, timeout=15)
            data = resp.json()
            description = data.get('description') or ""
            if isinstance(description, dict):  # {"type": "/type/text", "value": "..."} biçimi
                description = description.get('value', "")
            description = str(description).strip()
            if len(description) > 500:
                description = description[:500] + "..."
            subjects = [str(s) for s in (data.get('subjects') or [])[:5]]
            return {
                'genres': ", ".join(subjects),
                'description': description,
                'linkUrl': f"{OPEN_LIBRARY_BASE}{key}",
                'linkLabel': "Open Library'de Aç",
            }
        except (ApiError, RateLimitError) as e:
            logger.warning(f"Kitap detay hatası: {e}")
            return {}
        except Exception as e:
            logger.error(f"Kitap detay beklenmeyen hata: {e}")
            return {}

    def _parse_response(self, data: dict, require_cover: bool = True) -> list:
        results = []
        seen_titles = set()

        for doc in data.get('docs', []):
            title = (doc.get('title') or '').strip()
            cover_id = doc.get('cover_i')
            if not title or title.lower() in seen_titles or (require_cover and not cover_id):
                continue
            seen_titles.add(title.lower())

            authors = doc.get('author_name') or []
            author_name = ', '.join(authors[:2]) if authors else 'Bilinmiyor'
            year = str(doc.get('first_publish_year') or 'Bilinmiyor')
            rating = round((doc.get('ratings_average') or 0) * 2, 1)  # 5 üzerinden -> 10 üzerinden

            results.append({
                'title': title,
                'description': f"Yazar: {author_name} · {year}",
                'rating': rating,
                'image': COVER_URL.format(cover_id=cover_id) if cover_id else '',
                'date': year,
                'type': 'Kitap',
                'id': doc.get('key', title),
                'adult': book_doc_adult(doc),
            })

        return results[:ITEMS_PER_PAGE]
