# services/recommendation_engine.py
"""Keşfet için kişiselleştirilmiş zevk profili, vitrin şeritleri ve Listem rastgele seçici."""
from __future__ import annotations

import hashlib
import random
from datetime import datetime

from services.recommendation_config import PERIOD_NAME_OVERRIDES, PERIODS
from utils import norm_key

SHOWCASE_CACHE_TTL_SEC = 1800
SHELF_ITEM_LIMIT = 14
PERSONAL_MIN_RATING = 8
NEGATIVE_MAX_RATING = 4
KNOWN_CATEGORIES = ("Film", "Dizi", "Oyun", "Kitap")


def _poster_url(item: dict) -> str:
    url = str(item.get("poster") or item.get("image") or item.get("poster_path") or item.get("cover") or "")
    if url and url.startswith("/") and not url.startswith("http"):
        url = f"https://image.tmdb.org/t/p/w500{url}"
    return url


def normalize_discover_item(item: dict, category: str) -> dict:
    """API sonucunu arayüzün beklediği tek sözlük biçimine çevirir."""
    p_url = _poster_url(item)
    return {
        "title": str(item.get("title") or item.get("name") or "İsimsiz"),
        "category": category,
        "poster": p_url,
        "image": p_url,
        "rating": float(item.get("rating") or item.get("vote_average") or 0.0),
        "year": str(item.get("year") or item.get("release_date") or item.get("date") or "")[:4],
        "overview": str(item.get("overview") or item.get("description") or "Açıklama bulunmuyor."),
        "genre": str(item.get("genre") or ""),
        "reason": str(item.get("reason") or ""),
        "id": item.get("id"),
        "adult": bool(item.get("adult")),
    }


def _parse_plan_title(raw_title: str, default_category: str) -> tuple[str, str]:
    title = (raw_title or "").strip()
    if ":" in title:
        prefix, rest = title.split(":", 1)
        prefix_clean = prefix.strip()
        if prefix_clean in KNOWN_CATEGORIES and rest.strip():
            return prefix_clean, rest.strip()
    return default_category, title


class RecommendationEngine:
    """Yerel faaliyet geçmişi ve puanlarla kişisel vitrin şeritleri üretir."""

    def __init__(self, api_service, activity_repo, hidden_repo, plan_repo, cache):
        self._api = api_service
        self._activity_repo = activity_repo
        self._hidden_repo = hidden_repo
        self._plan_repo = plan_repo
        self._cache = cache

    def get_taste_profile(self, category: str) -> dict:
        """Kategori için ağırlıklı pozitif tohumları, negatif sinyalleri ve sahip olunanları çıkarır."""
        current_year = datetime.now().year
        rated_rows = self._activity_repo.get_rated_activities(category, limit=80)
        weighted_seeds: list[tuple[str, float]] = []
        negative_keys: set[str] = set()
        seen_seed_keys: set[str] = set()

        for name, rating, date_str in rated_rows:
            title = str(name or "").strip()
            if not title:
                continue
            key = norm_key(category, title)
            score = float(rating or 0)
            if score >= PERSONAL_MIN_RATING:
                if key in seen_seed_keys:
                    continue
                seen_seed_keys.add(key)
                weight = 3.0 if score >= 10 else (2.0 if score >= 9 else 1.2)
                year_txt = str(date_str or "")[:4]
                if year_txt.isdigit() and int(year_txt) >= current_year - 1:
                    weight += 0.3
                weighted_seeds.append((title, weight))
            elif 0 < score <= NEGATIVE_MAX_RATING:
                negative_keys.add(key)

        weighted_seeds.sort(key=lambda pair: -pair[1])
        owned = {norm_key(t, n) for t, n in self._activity_repo.get_type_name_pairs()}

        if weighted_seeds:
            sample = [t for t, _ in weighted_seeds[:3]]
            if len(sample) == 1:
                summary = f"{sample[0]} zevkine göre kişisel öneriler"
            elif len(sample) == 2:
                summary = f"{sample[0]} ve {sample[1]} zevkine göre kişisel öneriler"
            else:
                summary = f"{sample[0]}, {sample[1]} ve {sample[2]} zevkine göre"
        else:
            summary = "Birkaç faaliyetine 8+ puan vererek önerilerini kişiselleştirebilirsin"

        return {
            "weighted_seeds": weighted_seeds[:5],
            "negative_keys": negative_keys,
            "owned": owned,
            "seed_count": len(weighted_seeds),
            "has_profile": bool(weighted_seeds),
            "summary": summary,
        }

    def _seed_hash(self, weighted_seeds: list[tuple[str, float]]) -> str:
        raw = "|".join(f"{t}:{w:.1f}" for t, w in weighted_seeds)
        return hashlib.md5(raw.encode("utf-8"), usedforsecurity=False).hexdigest()[:10] if raw else "none"

    def _period_title(self, category: str, period_key: str) -> str:
        overrides = PERIOD_NAME_OVERRIDES.get(category, {})
        if period_key in overrides:
            return overrides[period_key]
        return PERIODS.get(period_key, {}).get("name", period_key)

    def _filter_shelf_items(
        self,
        items: list[dict],
        category: str,
        show_adult: bool,
        hide_owned: bool,
        owned: set[str],
        hidden: set[str],
        negative_keys: set[str],
    ) -> list[dict]:
        filtered = []
        for it in items:
            if str(it.get("id")) in hidden:
                continue
            if not show_adult and it.get("adult"):
                continue
            key = norm_key(category, it.get("title") or "")
            if key in negative_keys:
                continue
            if hide_owned and key in owned:
                continue
            filtered.append(it)
        return filtered

    def build_showcase(
        self,
        category: str,
        show_adult: bool = False,
        hide_owned: bool = False,
        force: bool = False,
    ) -> dict:
        """Vitrin modu için kişisel ve kürasyon şeritlerini (cross-shelf tekilleştirilmiş) üretir."""
        profile = self.get_taste_profile(category)
        weighted_seeds = profile["weighted_seeds"]
        seed_hash = self._seed_hash(weighted_seeds)
        cache_key = f"showcase:{category}:{int(bool(show_adult))}:{seed_hash}"

        raw_shelves = None if force else self._cache.get(cache_key)
        if raw_shelves is None:
            raw_shelves = self._fetch_raw_shelves(category, weighted_seeds, profile["has_profile"], show_adult)
            if raw_shelves:
                self._cache.set(cache_key, raw_shelves, SHOWCASE_CACHE_TTL_SEC)

        hidden = self._hidden_repo.get_keys(category)
        owned = profile["owned"]
        negative_keys = profile["negative_keys"]

        visible_shelves = []
        for shelf in raw_shelves or []:
            items = self._filter_shelf_items(
                shelf.get("items") or [],
                category,
                show_adult,
                hide_owned,
                owned,
                hidden,
                negative_keys,
            )
            if not items:
                continue
            visible_shelves.append({
                "id": shelf["id"],
                "title": shelf["title"],
                "subtitle": shelf.get("subtitle") or "",
                "targetPeriod": shelf.get("targetPeriod") or "",
                "items": items[:SHELF_ITEM_LIMIT],
            })

        return {
            "tasteSummary": profile["summary"],
            "hasProfile": profile["has_profile"],
            "shelves": visible_shelves,
        }

    def _fetch_raw_shelves(
        self,
        category: str,
        weighted_seeds: list[tuple[str, float]],
        has_profile: bool,
        show_adult: bool,
    ) -> list[dict]:
        from concurrent.futures import ThreadPoolExecutor

        shelves: list[dict] = []
        seen_ids: set[str] = set()
        flt = {"show_adult": show_adult}

        def add_shelf(shelf_id: str, title: str, subtitle: str, target_period: str, raw_items: list, min_items: int = 1):
            deduped = []
            for raw in raw_items or []:
                item = normalize_discover_item(raw, category)
                item_id = str(item.get("id"))
                if not item_id or item_id in seen_ids:
                    continue
                seen_ids.add(item_id)
                deduped.append(item)
                if len(deduped) >= SHELF_ITEM_LIMIT:
                    break
            if len(deduped) >= min_items:
                shelves.append({
                    "id": shelf_id,
                    "title": title,
                    "subtitle": subtitle,
                    "targetPeriod": target_period,
                    "items": deduped,
                })

        # Bağımsız şeritleri paralel çekerek vitrin açılış süresini düşür
        personal_raw: list = []
        similar_raw: list = []
        month_raw: list = []
        gems_raw: list = []
        best_raw: list = []

        with ThreadPoolExecutor(max_workers=3) as pool:
            f_month = pool.submit(self._api.get_recommendations, category, "this_month", None, 1, False, flt)
            f_gems = pool.submit(self._api.get_recommendations, category, "hidden_gems", None, 1, False, flt)
            f_personal = None
            f_best = None
            if has_profile and weighted_seeds:
                f_personal = pool.submit(self._api.get_personal, category, weighted_seeds, seed_cache=self._cache)
            else:
                f_best = pool.submit(self._api.get_recommendations, category, "all_time_best", None, 1, False, flt)

            if f_personal is not None:
                personal_raw = f_personal.result() or []
            month_raw = f_month.result() or []
            gems_raw = f_gems.result() or []
            if f_best is not None:
                best_raw = f_best.result() or []

        if has_profile and weighted_seeds:
            add_shelf(
                "for_you",
                "Senin Zevkine Göre",
                "Yüksek puanlı kayıtların ışığında seçildi",
                "for_you",
                personal_raw,
                min_items=1,
            )

            # En sevilen tohum için ek şerit (Oyun/Kitap yavaş olmaması için tohum zaten önbellekte olur)
            top_seed = weighted_seeds[0][0]
            if category in ("Film", "Dizi"):
                similar_raw = self._api.get_seed_similar(category, top_seed, seed_cache=self._cache)
                add_shelf(
                    "seed_spotlight",
                    f"{top_seed} Benzeri",
                    "En yüksek puan verdiğin yapıma göre",
                    "",
                    similar_raw,
                    min_items=4,
                )

        add_shelf(
            "this_month",
            self._period_title(category, "this_month"),
            "Güncel ve popüler seçkiler",
            "this_month",
            month_raw,
            min_items=1,
        )

        add_shelf(
            "hidden_gems",
            "Gizli Hazineler",
            "Az bilinen ama yüksek puanlı yapımlar",
            "hidden_gems",
            gems_raw,
            min_items=1,
        )

        if not has_profile:
            add_shelf(
                "all_time_best",
                "Tüm Zamanların En İyileri",
                "Başlamak için güvenilir seçkiler",
                "all_time_best",
                best_raw,
                min_items=1,
            )

        return shelves

    def pick_watchlist_random(self, category: str) -> dict | None:
        """Listem'deki bekleyen (planned / in_progress) kayıtlardan rastgele birini seçer."""
        plans = [
            p for p in self._plan_repo.get_plans()
            if getattr(p, "status", "") in ("planned", "in_progress")
        ]
        if not plans:
            return None

        target_cat = category if category in KNOWN_CATEGORIES else "Film"
        matched = []
        fallback = []
        for plan in plans:
            parsed_cat, parsed_title = _parse_plan_title(plan.title, target_cat)
            if not parsed_title:
                continue
            entry = {
                "title": parsed_title,
                "category": parsed_cat,
                "poster": "",
                "image": "",
                "rating": 0.0,
                "year": str(plan.year or ""),
                "overview": plan.description or "Listem'de bekleyen içerik.",
                "genre": "",
                "reason": "Listem'de bekliyor",
                "id": f"plan_{plan.id}",
                "adult": False,
                "fromWatchlist": True,
            }
            fallback.append(entry)
            if category != "Tümü" and plan.title.strip().startswith(f"{category}:"):
                matched.append(entry)

        pool = matched or fallback
        return random.choice(pool) if pool else None
