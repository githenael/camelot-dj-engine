# Recommendation Algorithm

Given a **seed** track (the one currently playing) and a **candidate pool** (the
rest of the library), score each candidate as a transition target and return the
top N. Every recommendation includes a **confidence score (0–100)** and a
breakdown explaining *why*.

## 1. Final score

A weighted sum of four normalized component scores, each in `[0, 1]`:

```
score = w_bpm · BPM + w_key · KEY + w_genre · GENRE + w_energy · ENERGY
```

Default weights (sum to 1.0), tuned for harmonic-mixing-first DJing:

| Component | Weight | Rationale                                              |
| --------- | ------ | ------------------------------------------------------ |
| Harmonic (Camelot) | **0.35** | The strongest perceptual signal for a clean blend |
| BPM       | **0.30** | Beatmatching feasibility                               |
| Energy    | **0.20** | Keeps the set's arc moving the right direction         |
| Genre     | **0.15** | Stylistic cohesion                                     |

Weights live in config and are overridable per-request, so the model is tunable
without code changes.

Confidence = `round(score * 100)`.

## 2. Component: BPM compatibility

Let `r = candidate.bpm / seed.bpm`. DJs can also mix at half/double time, so we
take the best of `r`, `2r`, `r/2` mapped near 1.0.

- Compute `pct = |effective_ratio − 1|` (percentage tempo difference).
- Score with a Gaussian falloff so small differences barely cost anything and
  large ones decay smoothly:

```
BPM = exp(−0.5 · (pct / TOLERANCE)^2)        TOLERANCE ≈ 0.06 (6%)
```

- A pure half/double-time match is slightly discounted (× 0.9) versus a same-tempo
  match because it's a more advanced move.
- Missing BPM on either side → neutral 0.5 (don't reward or punish unknowns).

Examples (seed 128 BPM): 128→1.0, 126→0.97, 132→0.93, 140→0.65, 64→~0.9 (half-time).

## 3. Component: Harmonic mixing (Camelot wheel)

Keys are normalized to Camelot codes `1A..12A` (minor) / `1B..12B` (major). The
score is a lookup of the relationship between seed and candidate:

| Relationship                                   | Score | Example (seed 8A) |
| ---------------------------------------------- | ----- | ----------------- |
| Identical key                                  | 1.00  | 8A → 8A           |
| Adjacent ±1, same mode (energy stays)          | 0.90  | 8A → 7A / 9A      |
| Relative major/minor (same number, swap A/B)   | 0.85  | 8A → 8B           |
| ±2 same mode ("energy-boost" two-step)         | 0.60  | 8A → 6A / 10A     |
| Diagonal (±1 number AND mode swap)             | 0.50  | 8A → 7B / 9B      |
| Everything else                                | 0.15  | clash             |
| Unknown key on either side                     | 0.50  | neutral           |

The wheel is circular (12 wraps to 1). This encodes the standard Camelot/Mixed-In-Key
harmonic-mixing rules used by working DJs.

## 4. Component: Energy progression

Energy is `1..10`. Good sets *build* — a small upward step is ideal, big jumps or
drops are penalized. With `delta = candidate.energy − seed.energy`:

```
ENERGY = exp( −((delta − IDEAL_STEP)^2) / (2 · SPREAD^2) )
IDEAL_STEP = +1     SPREAD = 2.0
```

This is a Gaussian centered at +1: holding energy (0) or nudging up (+1, +2)
scores high; a −3 drop or +5 spike scores low. The ideal step is configurable so
the same engine can serve "peak time" (steeper build) or "warm up" profiles.

## 5. Component: Genre similarity

1. Exact (case-insensitive) match → **1.0**.
2. Same family via a curated adjacency map (e.g. `house ↔ tech house ↔ techno`,
   `hip hop ↔ trap ↔ r&b`) → **0.7**.
3. Token overlap (Jaccard on whitespace/`/`-split words, e.g. "Deep House" vs
   "Progressive House") scaled to `[0, 0.6]`.
4. No signal / missing genre → **0.3** (mild neutral, not a hard zero).

## 6. Explanation generation

For each candidate we emit a structured breakdown plus short natural-language
reasons, e.g.:

```json
{
  "track_id": 42,
  "confidence": 88,
  "components": { "bpm": 0.97, "harmonic": 0.90, "energy": 0.88, "genre": 1.0 },
  "reasons": [
    "Tempo is a near-perfect match (126 vs 128 BPM).",
    "8A → 9A is an adjacent harmonic move on the Camelot wheel.",
    "Energy steps up slightly (6 → 7), building the set.",
    "Same genre (Tech House)."
  ]
}
```

## 7. Properties & extensibility

- **Pure & deterministic** — `recommend()` is a pure function over dataclasses;
  unit tests assert exact orderings on fixtures.
- **Explainable by construction** — every number maps to a reason string.
- **Tunable** — weights, BPM tolerance, ideal energy step are config, not magic
  numbers buried in code.
- **Future signals** (roadmap): vocal/instrumental clash detection, key-camelot
  confidence from audio analysis, learned weights from user accept/reject feedback.


## Candidate retrieval (exact branch and bound)

Ranking is unchanged: the same weighted sum, the same tie-break (score, then confidence, then lower id). Only *which tracks get scored* changed. See `app/core/recommendation/index.py` for the full explanation. In short:

1. Index: `dict[camelot_key] -> tracks sorted by BPM` (plus unknown-BPM and unknown-key lists).
2. For a seed, each (key, BPM band) cell gets an upper bound: `w_h * harmonic(seed_key, key) + w_b * bpm_score(band near edge) + w_e + w_g`. BPM bands are measured from three anchors (seed BPM, half, double), matching the BPM scorer.
3. Cells are visited in descending bound order into a size-k min-heap; the search stops when the heap's minimum is strictly greater than the next bound. Strictly, so ties keep the full scan's id tie-break.

Why it is exact: an unvisited track sits in a cell whose bound is at most the next bound, and its real score can't exceed its cell's bound.
