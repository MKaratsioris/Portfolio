# Mobile app files

Each app has its own folder, named after its website URL slug:

```
mobile-apps/<app-title>/
  <app-title>.apk
  logo.png (or logo.svg)
  app.json
  screenshots/
    01.png
    02.png
    03.png
```

Passwords uses JPEG screenshots of the bundled web interface with demo-generated
passwords. Its Android screenshot protection remains enabled. Other new screenshots
are captured from the running Android apps on a disposable emulator. Tasks retains
its existing store screenshots.

`app.json` records the app version, APK build type, SHA-256 checksum, screenshot
paths and package identity. The APKs contain no signing keys or app source code.
Tasks uses the exact signed 1.4.1 APK recovered from the Xiaomi installation on
2026-12-17. Its source path and checksum are pinned in the packaging metadata
so an older release with the same version number cannot replace it. Other apps use debug APKs built
from the current source checkout. Debug APKs are installable development builds.
They may not update an existing release installation with a different signature.

`manifest.json` lists all 39 apps and their packaged files. The website detail pages
remain at `/mobile-app-categories/<category>/<app-title>/` and reference assets here.

To refresh copies from the Android checkout and rebuild the website pages:

```
python scripts/package_mobile_apps.py C:/Users/mkara/Desktop/Mobile-Apps/Mobile
python scripts/build_mobile_pages.py
```

All APKs are tracked with Git LFS through `.gitattributes`. Recipes and Translate
include large bundled resources and exceed GitHub's regular Git file limit.
Install Git LFS before cloning or pushing this repository so APKs are restored
as binary files rather than pointer files. No APKs have been uploaded by this task.

The Netlify build runs `node scripts/prepare_site.cjs`. It fetches any APKs that
are still Git LFS pointers and rejects the deploy if a binary archive is missing.
For Git LFS checkout at clone time, set `GIT_LFS_ENABLED=true` and
`GIT_LFS_FETCH_INCLUDE=*.apk` in the Netlify environment settings (not only in
`netlify.toml`, which is read after cloning).

The 26 app pages originally marked Download link directly to their APK files.
The remaining pages keep their disabled Under development buttons.
