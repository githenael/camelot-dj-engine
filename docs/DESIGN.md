# Camelot — Design System (DESIGN.md)

> A drop-in design spec (in the spirit of voltagent/awesome-design-md). Build UI
> to match this. Aesthetic: **Apple "Liquid Glass" + vinyl booth**. Dark,
> tactile, premium; tracks are records, not boxes.

## 1. Principles
- **Tactile, not flat.** Surfaces are layered glass over a living background.
  Depth comes from blur, refraction, light edges, and shadow — not hard borders.
- **The record is the unit.** A track is a vinyl disc with a key-colored label,
  not a rectangle. Browsing should feel like crate-digging.
- **Mode has a mood.** Library (crate dig), Live (the booth), Planner (a journey)
  each get a distinct accent glow while sharing one glass language.
- **Legibility wins.** Text never sits directly on busy glass; it rides a label
  or a content layer. Respect `prefers-reduced-motion`.

## 2. Color
- Base canvas: near-black indigo `#070912`, with an **animated aurora** of accent
  blobs behind everything (gives the glass something to refract).
- Accents: violet `#7c5cff`, teal `#18d3c8`; status green/amber/red.
- **Camelot key = color wheel.** Key hue = `(number-1) * 30°` (12 hues around the
  wheel); A = inner/deeper, B = brighter. Used on vinyl labels, key pills, rims.
- Text: `#eef0ff` primary, `#9aa3c8` dim. Never pure white on glass.

## 3. Liquid Glass material
Composed like Apple's: blur + refraction + edge light + specular highlight.
```
backdrop-filter: blur(16px) saturate(170%) [url(#lg-refract)];  /* refract: Chromium */
background: rgba(255,255,255,0.06);
border: 1px solid rgba(255,255,255,0.14);          /* edge refraction */
box-shadow: inset 0 1px 0 rgba(255,255,255,0.25),  /* top highlight */
            0 20px 50px rgba(0,0,0,0.45);           /* depth */
```
- `::before` specular sheen (soft linear/radial gradient), low opacity.
- **Progressive enhancement:** SVG displacement only inside
  `@supports (backdrop-filter: url(#x))`; otherwise plain blur; if no
  backdrop-filter at all, fall back to an opaque elevated surface.
- Tier glass: `.glass` (panels), `.glass-soft` (inputs/pills), `.glass-strong`
  (nav / hero).

## 4. Vinyl record (`.vinyl`)
- Circular disc: black with concentric **groove** rings (repeating radial gradient)
  and a faint rotating **sheen**.
- Center **label**: key-colored radial, shows title (clamped) + artist; spindle
  hole in the middle. Key code badge on the label; BPM/energy as a caption strip.
- States: hover → disc lifts + slow spin + sheen sweep; active/selected →
  key-colored glow ring. Reduced-motion → no spin.
- Reuse at small size as a **deck platter** in Live mode.

## 5. Motion
- Aurora drifts slowly (~30s). Glass sheens shift on hover. Vinyl spins on hover
  (`@media (prefers-reduced-motion: reduce)` disables spin/drift).
- Transitions 150–250ms ease; score bars animate width on mount.

## 5b. Performance booth (Live mode)
A DJ-software layout (Rekordbox/Serato) rendered in glass:
- **Deck rack**: 4 deck panels (2×2). Each = `Platter` jog wheel (spinning when
  playing, key-colored label with BPM), title/artist, big BPM + time readout,
  MASTER tag on the primary deck, and a key-colored `Waveform` strip. Empty decks
  are dashed **drop zones**; dragging a row over highlights the target.
- **Collection browser**: Rekordbox-style table (#, key dot, BPM, preview
  waveform, title, artist, energy, time). Rows are **draggable onto decks**;
  double-click / ▸ loads the next free deck.
- The rack is the live `MixState`; it's the surface a future Rekordbox/Serato
  sync populates. Waveforms are deterministic placeholders until real data lands.

## 6. Type & layout
- System/Inter; tight tracking on the gradient wordmark.
- Generous radii (14–22px panels, full circles for vinyl), 8px spacing grid.
- Library = responsive vinyl grid; Live = booth with platters + queue; Planner =
  vertical journey with an energy ribbon.
