# Insta360 360° footage (.insv)

`python3 $S/insv.py` reads the camera's own files, without Insta360 Studio. Engine: OpenSpeleo/insta360-rs (Apache-2.0) at a fixed
commit, because its PyPI release 0.2.1 refuses X6 files. Apple Silicon only.
First use: `insv.py install` (about 2.5 min, 73 MB kept in `~/.local/share/video-studio/insta360`): say so and ask first. `insv.py doctor` checks it.

1. `insv.py info FILE`: 360 or not. An X6 `VID_*.mp4` is single-lens flat video: use it like any other clip.
2. `insv.py sheet FILE --count 12`, then `--views --at 3,8`: look at the pictures to choose times and directions.
   `--views` columns: front, right (yaw 90), back (180), left (-90), up, down.
3. One shot: `insv.py view FILE -o a.mp4 --start 4 --duration 6 --yaw 30 --fov 75` (1080x1920; `--size 1920x1080` for wide).
   Several shots from the same stretch: `insv.py stitch` once, then `view` on the stitched mp4.
4. Camera move: `--keys "0:0,0,75 2:0,0,75 4:180,-10,80"` (TIME:YAW,PITCH,FOV, eased). To pass behind, keep counting: 180, 270, 360.
5. The results are normal clips: put them in the project like other footage.

- Level and steady by default (`--stab lock`, heading fixed). `--stab follow` turns with the camera: riding, walking.
- `--seam fixed` is the default: on the test clips `flow` and `dynamic` made door frames and walls wavy and were slower.
  Anything closer than about 1 m to the camera at the seam (yaw ±90) is doubled or cut: choose another direction.
- Speed on an M3 Max: 4K 360 about 24 fps, 8K about 21 fps with `fixed`; 8K with `flow` 5 fps. A moving `--keys` view: about 6 fps.
- Vertical 1080x1920 at fov 75 from 4K 360 is soft (about 800 source pixels across). Film in 8K for reframing.
- Checked on real clips: X6 4K 30 Standard, and X4 Air 8K 30 for speed. Not checked: X6 at 8K/6K, I-Log (converted to Rec.709 by the
  engine), lens guards, PureVideo. Dolby Vision is refused by the engine: film in Standard or I-Log, or export from Insta360 Studio
  (its 2:1 mp4 works with `sheet` and `view`).
