"""Sensor fallbacks that do not require a full coordinator refresh."""

from __future__ import annotations

from types import SimpleNamespace

from custom_components.floppy.sensor import FloppyNextEpisodeSensor, FloppyNextMovieSensor


class _Coordinator:
    def __init__(self, data):
        self.data = data
        self.url = "http://floppy.test"
        self.config_entry = SimpleNamespace(entry_id="entry")


def test_next_episode_without_data_or_results():
    assert FloppyNextEpisodeSensor(_Coordinator({})).native_value is None
    assert FloppyNextEpisodeSensor(_Coordinator({})).extra_state_attributes == {}

    empty = _Coordinator({"results": {"all": {"results": []}}})
    assert FloppyNextEpisodeSensor(empty).native_value is None
    assert FloppyNextEpisodeSensor(empty).extra_state_attributes == {}


def test_next_sensor_handles_a_movie_without_season_numbers():
    coordinator = _Coordinator(
        {
            "results": {
                "all": {
                    "results": [
                        {
                            "title": "A Movie",
                            "season": None,
                            "episode": None,
                            "media_type": "movie",
                        }
                    ]
                }
            }
        }
    )
    sensor = FloppyNextEpisodeSensor(coordinator)
    assert sensor.native_value == "A Movie"


def test_next_movie_without_movies():
    assert FloppyNextMovieSensor(_Coordinator({"collections": {"movie": []}})).native_value is None
    assert FloppyNextMovieSensor(_Coordinator({})).extra_state_attributes == {}
