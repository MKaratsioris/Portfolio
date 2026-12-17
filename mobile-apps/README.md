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
All 26 downloadable apps use the exact signed APKs recovered from the Xiaomi
installation on 2026-12-17. Their source paths and checksums are pinned in the
packaging metadata so older releases with the same version number cannot replace
them. The 13 Under development apps retain debug APKs built from the source
checkout; these are not linked by their disabled website buttons. Debug APKs may
not update an existing release installation with a different signature.

La Degu is listed in Tools with Checklist, Settings, and the explicitly requested
Michalis Karatsioris personal November 2026 calendar screenshots. The gallery
uses the APK UI rendered locally; other staff names and schedules are excluded. Its sanitized
package retains the Menu catalogue while removing historical staff schedules,
staff profiles, credential seeds and source document references. The website
password endpoint and private Netlify upload setup have been removed.

The local password file is `.secrets/la-degu-password.txt`, with named
`ADMIN_LOGIN` and `ONE_TIME_PASSWORD` values. The entire `.secrets/` folder is
ignored by Git. Set `ONE_TIME_PASSWORD` manually for the next recipient, then run:

```
python scripts/build_la_degu_public.py
```

This sanitizes, aligns and signs the public APK, refreshes the website metadata,
and leaves both password values unchanged. Never publish the original unsanitized
Android APK. Only salted PBKDF2-SHA-256 verifiers (600,000 iterations) are bundled;
plaintext passwords and signing keys are not included.

The app accepts `ADMIN_LOGIN` in every build. The header sign-out icon signs the
administrator out: it restores an existing recipient activation, or returns to
the password screen on an administrator-only installation. Recipient activation
survives reopening and APK updates; clearing app data resets it. A password in an
older APK can still activate other installations of that APK, because offline
builds cannot enforce globally single-use passwords or revoke downloaded copies.

La Degu follows the normal Git LFS workflow at
`mobile-apps/la-degu/la-degu.apk`. Its website Download button needs no password;
the app asks on first launch. There is no separate Netlify password secret,
private APK store, CLI login or website password endpoint. Existing download
counters continue working normally.

Public app sources and source-matched gate tests are under La-Degustation's
`app/src/public/assets/` and `testing/public-gate/` respectively.

`manifest.json` lists all 40 apps and their packaged files. The website detail pages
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

The 26 app pages originally marked Download link to their public APK files.
La Degu also uses the normal public APK download flow. The remaining pages keep their disabled Under development buttons.

Download buttons pass through `/api/app-downloads` before redirecting to the APK.
A Netlify Function stores independent per-app totals in the site-wide
`mobile-app-downloads` Blobs store with strongly consistent reads and conditional
writes. Counts survive deployments and are shared across devices. The first
tracked request starts at 1; past downloads cannot be reconstructed. This records
download requests, since a website cannot confirm an Android installation or a
completed browser transfer. Repeated downloads count again. Page visits, HEAD
requests and browser prefetches do not increment the counters.

The pages refresh counts when opened, after a Download click, when returning to
the tab, and every 30 seconds while visible. Run `npm test` for counter tests;
deploy through Netlify to enable the function and persistent store. A plain static
preview does not run the counter API. No API keys or extra database are required
for Netlify's integrated Blobs store. Storage failures leave APK downloads working.
