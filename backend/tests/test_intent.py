from app.core.recommendation import (
    Intent,
    ScoringParams,
    TrackFeatures,
    Weights,
    recommend,
    resolve_intent,
    score_energy,
    score_genre,
)


class TestResolveIntent:
    def test_none_returns_defaults(self):
        weights, params = resolve_intent(None)
        assert weights == Weights()
        assert params == ScoringParams()

    def test_build_energy_targets_a_bigger_step(self):
        _, params = resolve_intent(Intent.BUILD_ENERGY)
        assert params.ideal_energy_step >= 2.0

    def test_cool_down_targets_a_negative_step(self):
        _, params = resolve_intent(Intent.COOL_DOWN)
        assert params.ideal_energy_step < 0

    def test_switch_genres_rewards_change(self):
        _, params = resolve_intent(Intent.SWITCH_GENRES)
        assert params.reward_genre_change is True


class TestIntentAffectsScorers:
    def test_genre_polarity_flips_under_switch(self):
        _, params = resolve_intent(Intent.SWITCH_GENRES)
        same = score_genre("House", "House", params)[0]
        diff = score_genre("House", "Drum and Bass", params)[0]
        assert diff > same  # switching is rewarded

    def test_build_energy_prefers_bigger_jump(self):
        _, params = resolve_intent(Intent.BUILD_ENERGY)
        small = score_energy(5, 6, params)[0]
        big = score_energy(5, 8, params)[0]
        assert big > small

    def test_cool_down_prefers_drop(self):
        _, params = resolve_intent(Intent.COOL_DOWN)
        drop = score_energy(7, 5, params)[0]
        rise = score_energy(7, 9, params)[0]
        assert drop > rise


class TestIntentChangesRanking:
    def _library(self) -> list[TrackFeatures]:
        return [
            TrackFeatures(1, "Seed", bpm=124, camelot="8A", energy=5, genre="House"),
            # a high-energy, same-ish key candidate
            TrackFeatures(2, "Peak", bpm=125, camelot="8A", energy=9, genre="House"),
            # a steady, harmonically perfect candidate
            TrackFeatures(3, "Steady", bpm=124, camelot="8A", energy=5, genre="House"),
            # a different-genre candidate
            TrackFeatures(4, "Switch", bpm=124, camelot="8A", energy=5, genre="Techno"),
        ]

    def test_build_energy_surfaces_high_energy_track(self):
        lib = self._library()
        recs = recommend(lib[0], lib, limit=3, intent=Intent.BUILD_ENERGY)
        assert recs[0].track.id == 2

    def test_maintain_vibe_prefers_steady(self):
        lib = self._library()
        recs = recommend(lib[0], lib, limit=3, intent=Intent.MAINTAIN_VIBE)
        # The energy-9 track should not win when maintaining the vibe.
        assert recs[0].track.id != 2

    def test_switch_genres_surfaces_different_genre(self):
        lib = self._library()
        recs = recommend(lib[0], lib, limit=3, intent=Intent.SWITCH_GENRES)
        assert recs[0].track.id == 4
