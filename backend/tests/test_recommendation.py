from app.core.recommendation import (
    TrackFeatures,
    Weights,
    recommend,
    score_bpm,
    score_energy,
    score_genre,
    score_harmonic,
)


class TestBpm:
    def test_exact_match_is_best(self):
        s, _ = score_bpm(128, 128)
        assert s == 1.0

    def test_close_tempo_scores_high(self):
        s, _ = score_bpm(128, 126)
        assert s > 0.9

    def test_wide_gap_scores_low(self):
        close, _ = score_bpm(128, 129)
        far, _ = score_bpm(128, 150)
        assert far < close

    def test_half_double_time(self):
        s, _ = score_bpm(140, 70)
        assert s > 0.8  # half-time still very mixable

    def test_missing_is_neutral(self):
        assert score_bpm(None, 128)[0] == 0.5


class TestHarmonic:
    def test_identical_key(self):
        assert score_harmonic("8A", "8A")[0] == 1.0

    def test_adjacent_same_mode(self):
        assert score_harmonic("8A", "9A")[0] == 0.90
        assert score_harmonic("8A", "7A")[0] == 0.90

    def test_relative_major_minor(self):
        assert score_harmonic("8A", "8B")[0] == 0.85

    def test_clash_scores_low(self):
        assert score_harmonic("8A", "2A")[0] == 0.15

    def test_wraps_around_wheel(self):
        assert score_harmonic("12A", "1A")[0] == 0.90  # adjacent across the wrap

    def test_unknown_is_neutral(self):
        assert score_harmonic(None, "8A")[0] == 0.5


class TestEnergy:
    def test_slight_increase_is_ideal(self):
        hold, _ = score_energy(5, 5)
        up_one, _ = score_energy(5, 6)
        assert up_one >= hold

    def test_big_drop_penalized(self):
        up, _ = score_energy(5, 6)
        drop, _ = score_energy(5, 2)
        assert drop < up


class TestGenre:
    def test_exact_match(self):
        assert score_genre("Tech House", "tech house")[0] == 1.0

    def test_related_family(self):
        assert score_genre("House", "Deep House")[0] == 0.7

    def test_unrelated(self):
        assert score_genre("Disco", "Drum and Bass")[0] == 0.3


class TestRecommend:
    def _library(self) -> list[TrackFeatures]:
        return [
            TrackFeatures(1, "Seed", bpm=124, camelot="8A", energy=6, genre="Tech House"),
            # ideal: same genre, adjacent key, +1 bpm, +1 energy
            TrackFeatures(2, "Great", bpm=125, camelot="9A", energy=7, genre="Tech House"),
            # ok: same genre, relative key, close bpm
            TrackFeatures(3, "Good", bpm=123, camelot="8B", energy=6, genre="Deep House"),
            # poor: clashing key, big tempo gap, different genre
            TrackFeatures(4, "Bad", bpm=150, camelot="2A", energy=2, genre="Disco"),
        ]

    def test_orders_best_first(self):
        lib = self._library()
        recs = recommend(lib[0], lib, limit=3)
        assert recs[0].track.id == 2
        assert recs[0].confidence > recs[-1].confidence

    def test_excludes_seed(self):
        lib = self._library()
        recs = recommend(lib[0], lib, limit=10)
        assert all(r.track.id != 1 for r in recs)

    def test_limit_respected(self):
        lib = self._library()
        assert len(recommend(lib[0], lib, limit=2)) == 2

    def test_reasons_present(self):
        lib = self._library()
        recs = recommend(lib[0], lib, limit=1)
        assert len(recs[0].reasons) == 4

    def test_weights_change_ranking(self):
        # With genre weighted to zero and harmonic dominant, ordering still
        # places harmonically-adjacent track first.
        lib = self._library()
        w = Weights(bpm=0, harmonic=1, energy=0, genre=0)
        recs = recommend(lib[0], lib, limit=3, weights=w)
        assert recs[0].track.id == 2
