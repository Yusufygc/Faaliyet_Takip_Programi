# services/series_api_service.py
from services._tmdb_service import _TmdbService
from services.recommendation_config import CULT_SERIES_IDS


class SeriesApiService(_TmdbService):
    KIND = "tv"
    LABEL = "Dizi"
    TITLE_KEY = "name"
    DATE_KEY = "first_air_date"
    DATE_FILTER = "first_air_date"
    CULT_IDS = CULT_SERIES_IDS
    UPCOMING_ENDPOINT = "on_the_air"
    TOP_RATED_VOTES = 100
    TOP_RATED_VOTES_TR = 50
    HIDDEN_VOTES = (20, 200)
    HIDDEN_VOTES_TR = (10, 100)

    def _details_extra(self, data: dict) -> dict:
        run_times = data.get('episode_run_time') or []
        seasons = data.get('number_of_seasons')
        episodes = data.get('number_of_episodes')
        return {
            'runtime': f"{run_times[0]} dk/bölüm" if run_times else "",
            'seasons': f"{seasons} Sezon" if seasons else "",
            'episodes': f"{episodes} Bölüm" if episodes else "",
        }
