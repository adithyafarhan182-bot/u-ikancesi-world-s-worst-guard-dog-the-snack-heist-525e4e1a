# World's Worst Guard Dog: The Snack Heist

[![make.fun bounty](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)
[![rank](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/adithyafarhan182-bot/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/rank.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)
[![reward](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/adithyafarhan182-bot/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/reward.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)

A flat-vector cartoon drawn entirely with code: a big, friendly guard dog —
cap on, badge shining, eyes squeezed shut in a beaming proud grin, tail
wagging — helpfully lifts a masked raccoon onto the kitchen counter like a
little elevator. The raccoon, cheeks bulging, hugs an armful of cookies, a
donut and a wedge of cheese beside the knocked-over cookie jar, with snacks
scattered across the counter and floor. No text, no labels, no speech
bubbles: the joke reads at a glance.

Bounty: https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a

New to make.fun? Join with my referral: https://make.fun/r/mgwpv082

## Run

Pure Python 3 standard library — no dependencies, no image assets. The PNG
is encoded by hand with `zlib` + `struct`, and the scene is rasterised by a
tiny built-in drawing engine (ellipses, polygons, capsules, arcs) at 2x
supersampling for smooth edges.

```sh
python3 main.py                 # writes /output/entry.png
python3 main.py my-picture.png  # or choose your own output path
```

Output: a 1024x1024 PNG, well under 1 MiB.

## How it is drawn

- `Canvas` — a minimal RGB rasteriser with outlined-shape helpers.
- `draw_background` / `draw_counter` — cream kitchen, tiled wall, pendant
  lamp, round window, teal cabinets, wooden floor and rug.
- `draw_dog` — the proud guard dog: floppy ears, tilted cap with a star
  badge, red collar, wagging tail with motion arcs, arms raised as a lift.
- `draw_raccoon` — bandit mask, stuffed cheeks, striped tail, and the loot
  (cookies, donut, cheese) hugged to its belly.
- `tipped_jar` — the knocked-over cookie jar spilling its contents.

## License

MIT — see [LICENSE](LICENSE).
