# SundayLoops packs

Free looping motion backgrounds for worship lyrics, made with [SundayLoops](https://sundayloops.up.railway.app), the free Mac and Windows app for making them.

**Download them from [Releases](https://github.com/jclavey/sundayloops-packs/releases).** Each pack is one release: a zip of the whole pack, or single loops. Every loop is a 1080p mp4 that loops seamlessly, dark enough for white lyrics on top, with its SundayLoops project file beside it so you can open it in the app and change the colours, speed or layers.

## Packs

| Pack | What's in it |
|---|---|
| [`examples`](examples/) | The examples from the website, and loops for the church seasons. |

## Licence

The loops and project files are licensed under [CC BY 4.0](LICENSE): use them freely, in services, livestreams and recordings, and change them. You don't need to show a credit on screen when you use them in a service or stream. If you share the files on, credit "Background made with SundayLoops (https://sundayloops.up.railway.app)".

## Making a release

Each pack is a folder holding `pack.json` (its tag, title, and each loop's name, seasons and description) and, for each loop, `<id>.sundayloop` (committed) and `<id>.mp4` (exported from SundayLoops at 1080p, 30 fps; not committed: videos go on releases, not in git).

```sh
python3 scripts/package.py examples            # check the pack and build dist/examples/
python3 scripts/package.py examples --publish  # also create a draft release on GitHub
```

The build checks each loop has both files and that each video is H.264, 1920×1080 and 10 to 60 seconds. It then puts the credit and licence in each video's file name and metadata (no re-encode), adds a README and the licence, zips the pack and writes SHA-256 sums. `--publish` creates a **draft** release with all of it attached: check it on GitHub, then press Publish. It needs `ffmpeg` and `gh`.
