# Making a release

Each pack is a folder holding `pack.json` (its tag, title, and each loop's name, seasons and description) and, for each loop, `<id>.sundayloop` (committed) and `<id>.mp4` (exported from SundayLoops at 1080p, 30 fps; not committed: videos go on releases, not in git).

```sh
python3 scripts/package.py examples            # check the pack and build dist/examples/
python3 scripts/package.py examples --publish  # also create a draft release on GitHub
```

The build checks each loop has both files and that each video is H.264, 1920×1080 and 10 to 60 seconds. It then puts the credit and licence in each video's file name and metadata (no re-encode), adds a README and the licence, zips the pack and writes SHA-256 sums. `--publish` creates a **draft** release with all of it attached: check it on GitHub, then press Publish. It needs `ffmpeg` and `gh`.
