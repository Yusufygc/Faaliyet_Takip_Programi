# services/book_api_service.py
"""Kitap önerileri: Open Library (https://openlibrary.org) — API anahtarı gerektirmez.

Google Books anahtarsız kullanımda günlük kota hatası (429) verdiği için yerine geçti.
Arama `search.json`, ayrıntı `works/<id>.json`, kapak `covers.openlibrary.org` üzerinden gelir."""
import datetime

from logger_setup import logger
from services._base_api_service import _BaseApiService, ITEMS_PER_PAGE
from exceptions import RateLimitError, ApiError

OPEN_LIBRARY_BASE = "https://openlibrary.org"
COVER_URL = "https://covers.openlibrary.org/b/id/{cover_id}-M.jpg"
SEARCH_FIELDS = "key,title,author_name,first_publish_year,cover_i,ratings_average,ratings_count"

# Dönem -> (sıralama, ek sorgu). Open Library'de "bu ay" kavramı yok: yıl aralığına çevrilir.
_MIN_RATINGS = 20


class BookApiService(_BaseApiService):

    def _period_query(self, period: str) -> tuple[str, str]:
        """Dönem anahtarına göre (sort, ek sorgu parçası) döndürür."""
        year = datetime.datetime.now().year
        if period == 'this_month':
            return "rating", f"first_publish_year:[{year} TO {year}]"
        if period == 'last_year':
            return "rating", f"first_publish_year:[{year - 1} TO {year - 1}]"
        if period == 'new_releases':
            return "rating", f"first_publish_year:[{year - 1} TO {year}]"
        if period == 'upcoming':
            return "new", f"first_publish_year:[{year + 1} TO {year + 2}]"
        if period == 'cult_classics':
            return "rating", f"first_publish_year:[* TO 1995] ratings_count:[{_MIN_RATINGS * 3} TO *]"
        if period == 'hidden_gems':
            return "rating", f"ratings_count:[5 TO {_MIN_RATINGS}]"
        if period == 'must_see':
            return "readinglog", ""
        return "rating", f"ratings_count:[{_MIN_RATINGS} TO *]"  # all_time_best ve bilinmeyenler

    def fetch(self, period, subject="fiction", page=1, is_turkish=False) -> list:
        subject = subject or "fiction"
        sort, extra = self._period_query(period)
        query = f'subject:"{subject}"'
        if extra:
            query += f" {extra}"
        if is_turkish:
            query += " language:tur"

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
            }
        except (ApiError, RateLimitError) as e:
            logger.warning(f"Kitap detay hatası: {e}")
            return {}
        except Exception as e:
            logger.error(f"Kitap detay beklenmeyen hata: {e}")
            return {}

    def _parse_response(self, data: dict) -> list:
        results = []
        seen_titles = set()

        for doc in data.get('docs', []):
            title = (doc.get('title') or '').strip()
            cover_id = doc.get('cover_i')
            if not title or title.lower() in seen_titles or not cover_id:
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
                'image': COVER_URL.format(cover_id=cover_id),
                'date': year,
                'type': 'Kitap',
                'id': doc.get('key', title),
            })

        return results[:ITEMS_PER_PAGE]
