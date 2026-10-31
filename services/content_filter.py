# services/content_filter.py
"""Keşfet'te porno/hentai gibi açık (+18) içeriği tanıma ve dışlama kuralları.

Hiçbir kaynak bu iş için tek başına güvenilir değil (TMDB `adult` bayrağı çoğu kaydı kaçırır; RAWG ve Open Library
bayrak sunmaz), bu yüzden her kaynakta birkaç sinyal birleştirilir. Amaç ana akım yapımları (Sex Education,
Witcher 3, Fifty Shades dışı romanlar vb.) ELEMEDEN açık içeriği ayıklamak; kusursuzluk iddia edilmez."""
import re

# Başlıkta ya da açıklamada geçmesi yeterli kesin terimler
_STRONG_TERMS = re.compile(r"\b(hentai|porn\w*|xxx|nsfw|softcore)\b", re.IGNORECASE)
# Yalnızca başlıkta anlamlı terimler (açıklamada "erotik gerilim" gibi ana akım kullanımlar yaygın)
_TITLE_TERMS = re.compile(r"\b(erotic\w*|erotik\w*|erotica)\b", re.IGNORECASE)

# TMDB anahtar kelime kimlikleri: hentai, erotic, softcore (discover `without_keywords` ile dışlanır)
TMDB_ADULT_KEYWORD_IDS = (198385, 256466, 155477)

# RAWG: bu etiketlerden biri tek başına yeterli
_RAWG_STRONG_TAGS = frozenset({"nsfw", "hentai", "erotic", "porn", "pornographic", "adult"})
# RAWG: "Nudity" + "Sexual Content" ana akım olgun oyunlarda (Witcher 3, GTA) da var; ESRB derecesi olmayan oyunlarda açık sayılır
_RAWG_SOFT_TAGS = frozenset({"nudity", "sexual content"})

# Open Library konu başlıkları (küçük harf)
_BOOK_ADULT_SUBJECTS = frozenset({"erotica", "hentai", "erotic fiction", "erotic stories", "pornography", "erotic literature"})
_BOOK_ADULT_SUBSTRINGS = ("hentai", "pornograph", "erotic")
# Open Library sorgusuna eklenen dışlama cümlesi
BOOK_EXCLUSION_CLAUSE = ' -subject:"erotica" -subject:"hentai" -subject:"erotic fiction" -subject:"pornography"'


def is_adult_text(title: str = "", overview: str = "") -> bool:
    """Başlık/açıklamada açık içerik terimi var mı."""
    return bool(_STRONG_TERMS.search(title or "") or _STRONG_TERMS.search(overview or "") or _TITLE_TERMS.search(title or ""))


def tmdb_item_adult(item: dict, title: str = "") -> bool:
    """TMDB film/dizi kaydı: `adult` bayrağı ya da metin terimi."""
    return bool(item.get("adult")) or is_adult_text(title, item.get("overview") or "")


def rawg_item_adult(item: dict) -> bool:
    """RAWG oyun kaydı: güçlü etiket, ESRB 'adults-only' ya da (Nudity + Sexual Content ve derecesiz) ya da metin terimi."""
    tags = {str(t.get("name", "")).lower() for t in item.get("tags") or []}
    esrb = (item.get("esrb_rating") or {}).get("slug")
    if tags & _RAWG_STRONG_TAGS or esrb == "adults-only":
        return True
    if _RAWG_SOFT_TAGS <= tags and esrb is None:
        return True
    return is_adult_text(item.get("name") or "")


def book_doc_adult(doc: dict) -> bool:
    """Open Library eseri: konu başlıkları ya da başlıkta terim."""
    subjects = [str(s).lower() for s in doc.get("subject") or []]
    if any(s in _BOOK_ADULT_SUBJECTS or any(part in s for part in _BOOK_ADULT_SUBSTRINGS) for s in subjects):
        return True
    return is_adult_text(doc.get("title") or "")
