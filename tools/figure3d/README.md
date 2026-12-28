# 3D figure: how it is made

The app doesn't need anything in this folder to run. These scripts make `fig3d/figure.kb3`, which holds the mannequin, its muscle map and the baked moves.

| File | What it does |
|---|---|
| `kbmoves.py` | One entry per move: poses, timing, muscles, camera. **This is the file to edit** |
| `build.py` | Builds the figure and writes `fig3d/figure.kb3` |
| `figure.py` | Makes the body and skeleton. Run once |
| `boot.py` | Switches on MPFB, the free body add-on |

## Set up

Needs Python 3.13 and about 1.5 GB of disk.

```bash
export WORKDIR=~/figure-work && mkdir -p $WORKDIR
python3.13 -m venv $WORKDIR/venv && $WORKDIR/venv/bin/pip install bpy==5.3.1
git clone https://github.com/makehumancommunity/mpfb2 $WORKDIR/mpfb2
git -C $WORKDIR/mpfb2 checkout 30c159e4632ce72a6c0c6ec9650987cf432608cc
export PY=$WORKDIR/venv/bin/python MPFB_SRC=$WORKDIR/mpfb2/src/mpfb CLIP_WORK=$WORKDIR
$PY tools/figure3d/figure.py
```

## Change or add a move

1. Edit `kbmoves.py`. Pose the **left** side; the app flips the picture for the right.
2. Give `seg` one entry per keyframe in the app's `kf`, with the same seconds, so the figure stays in step with the voice calls.
3. `$PY tools/figure3d/build.py check` (add move IDs to check only those). Planted feet and hands should drift by a few mm at most, and the lowest point should be within about 10 mm of the floor.
4. `$PY tools/figure3d/build.py`, then `python3 tests/check_3d.py` (which also fails if a move jolts), and look at `tests/out/3d_*.png`.
5. Bump the cache name in `sw.js`.

## three.js

`fig3d/three.min.js` is three.js 0.188.0 (MIT, licence beside it), cut down with esbuild to the parts `fig3d.js` uses. To rebuild it, install `three@0.188.0` and `esbuild` in a scratch folder, then bundle `three-entry.js`:

```bash
npx esbuild three-entry.js --bundle --minify --format=esm --legal-comments=inline --outfile=fig3d/three.min.js
```

## Licences

The body comes from MPFB / MakeHuman, whose bundled assets and output are CC0, so it can be shared freely.
