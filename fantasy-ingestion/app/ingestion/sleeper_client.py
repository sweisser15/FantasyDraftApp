import requests

SLEEPER_PLAYERS_URL = "https://api.sleeper.app/v1/players/nfl"


def fetch_sleeper_players() -> dict:
    """
    Pulls the full Sleeper player pool. This is a big JSON blob (~5MB) keyed by
    Sleeper player_id. Sleeper doesn't rate-limit this, but it's a heavy payload —
    don't call this more than once a day (player metadata barely changes week to week).

    Returns a dict like:
    {
        "3086": {"full_name": "Tom Brady", "position": "QB", "team": "NE", "status": "Active", ...},
        ...
    }
    """
    response = requests.get(SLEEPER_PLAYERS_URL, timeout=30)
    response.raise_for_status()
    return response.json()
