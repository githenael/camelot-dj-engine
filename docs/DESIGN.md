# Camelot: how it looks

A transit map for records, in the same family as
[Drake Number](https://github.com/githenael/drake-number). Flat, solid and
readable. All of it is in `frontend/app/globals.css`.

## The idea
- **A key is a train line.** Each of the 12 numbers on the Camelot wheel has a
  color (`lib/camelot.ts`), in order around the rainbow, so keys that mix well
  look alike. `KeyBullet` draws it: minor keys (A) are solid, major keys (B) are
  a ring.
- **Suggestions branch off the track that's playing** (`.route`, `.branch`), in
  that track's color.
- **A planned set is one line**, and every track is a stop on it (`.route.set`).

## Rules
- Color means a key, except the green sign across the top, the amber mark, and
  red for errors and a track that's about to end.
- White panels on a tinted ground. Square-ish corners (4 to 6px), thick borders.
  No shadows, gradients, blur, glows or see-through layers.
- One typeface, Overpass, bundled with the app so it also works offline.
- Plain words in sentence case. Facts are written out ("122 BPM, Afro House,
  energy 6"), not put in pills.
- The only thing that moves is a record on a deck that's playing, and it stops
  for anyone who asks for less motion.
- Only show real data. There are no made-up waveforms: a deck shows how much of
  the track has played, when that's known.

## On a phone
One column. The answer goes right under the list or form, and importing a
library goes last.
