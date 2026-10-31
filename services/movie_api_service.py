# services/movie_api_service.py
from services._tmdb_service import _TmdbService
from services.recommendation_config import CULT_MOVIE_IDS


class MovieApiService(_TmdbService):
    KIND = "movie"
    LABEL = "Film"
    TITLE_KEY = "title"
    DATE_KEY = "release_date"
    DATE_FILTER = "primary_release_date"
    CULT_IDS = CULT_MOVIE_IDS
    UPCOMING_ENDPOINT = "upcoming"
    TOP_RATED_VOTES = 300
    TOP_RATED_VOTES_TR = 100
    HIDDEN_VOTES = (50, 500)
    HIDDEN_VOTES_TR = (20, 200)

    def _details_extra(self, data: dict) -> dict:
        runtime = data.get('runtime')
        return {'runtime': f"{runtime} dk" if runtime else ""}
