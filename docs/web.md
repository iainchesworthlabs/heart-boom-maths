# The browser build

The game runs in a browser as a static site: a page, one script, Qt's loader and one WebAssembly module. There is no
server side, nothing to install, and no network call beyond the download of its own files. It is published at
<https://iainchesworthlabs.com/heart-boom-maths/app/>. This page gives the build, the location of the save, the effect of a hidden tab, the size of the download and the host. It also says which of those facts we ran, and which we only read.

## How it is built

`cmake --preset wasm-release` builds `apps/game` with Qt's single-threaded WebAssembly kit (`wasm_singlethread`), and
leaves the finished site in `build/wasm-release/site`. Single-threaded because a multi-threaded module needs the
host to send cross-origin isolation headers, and the game runs on one thread. `docs/building.md` lists what the preset
needs in the environment.

| File | What it is |
|---|---|
| `index.html` | The page, from `apps/game/web/index.html.in` |
| `page.css`, `start.js` | The loading message, and the script that downloads and unpacks the module, starts it and reports a failure |
| `qtloader.js` | Qt's loader, copied from the kit |
| `heart-boom-maths.js`, `heart-boom-maths.wasm.gz` | Emscripten's glue, and the game with Qt linked in, compressed with gzip |
| `LICENSE.txt`, `notices.txt` | The licence, and the Qt, dependency and font notices About shows |

**One Emscripten release.** Qt 6.12.0's kit was built with Emscripten 5.0.5 and refuses to configure with any other
(`QT_EMCC_VERSION` in its `qconfig.h`). So the `emscripten` pin of `.github/toolchain-versions.json` is 5.0.5, with `emsdk_commit` beside it. The game build and the build of the rules and text harness use it. It stays there until a Qt
release is built against a newer Emscripten. The composite action `.github/actions/web-build`, which builds the game for
CI and for the site, checks it against the kit.

**The page.** Qt's own page is not used. It starts the game from a script inside the page, shows Qt's logo and has no
content security policy. The project's page has a loading message, a viewport for phones, and a message when the module cannot start. It has no pull-to-refresh, because that ends a run.

Its `Content-Security-Policy` permits the page's own files and nothing else. It is `default-src 'none'`, scripts and connections from `'self'`, `'wasm-unsafe-eval'` for the module, and no `unsafe-eval`. Fonts and sounds are application resources inside the module.

`style-src` permits `'unsafe-inline'`
because Qt's browser platform adds a `<style>` element when it starts. No script is inline. The module is linked with `-sDYNAMIC_EXECUTION=0`. Without it, Embind (which Qt uses to speak to the page) builds its call stubs with `new Function`, and the policy refuses that.

 `tools/ci/check_web_site.py` checks the page and the built site for these rules
and for any address, font, script or beacon that leaves the origin. `ci.yml` runs it on the template on every pull
request.

A meta element cannot carry `frame-ancestors`. If a host can set headers, send the same policy as a header and add `frame-ancestors 'none'`.

## Where the save lives

A browser has no file system that lasts: files written with `QFile` go to an in-memory file system and are gone at the
next load. In its browser build Qt makes `QSettings` use the page's `localStorage` (Qt 6.12,
`src/corelib/io/qsettings_wasm.cpp`), which holds about 5 MB for an origin. The save is a few kilobytes, so
`WebSaveStore` keeps the whole save text under one key, `save.json`, in a `KeyValueBackend` (`QSettingsBackend` in the
game). In `localStorage` the key is `qt-v0-iainchesworthlabs-heart--boom--maths-save.json`. The organisation name is
the namespace Qt gives its keys and names no person.

`SaveManager` in the core keeps the rules that are the same everywhere. It never overwrites a save from a newer build, and a bad save starts the game on defaults. These points are different on the web:

| Case | What happens |
|---|---|
| First visit | Nothing is stored. The game starts on defaults |
| Reload, or the tab closed and reopened | The save is read back: wallet, settings, top 10 and a paused run (CONTINUE) |
| A save that cannot be read | The text is copied to the key `save.json.bad` and removed from `save.json`, so the next write cannot destroy it. The browser has no file to rename, and only the latest damaged copy is kept. Clearing the site's data removes it |
| Storage blocked (cookies off, a private window, a sandboxed frame) | The page probes `localStorage` once at start. When that throws, the game keeps its save in memory (`SaveStorage::SESSION`): everything works, and nothing survives the next load. It does not crash, and the player is not told, because the game has no text for it yet |
| Quota full, or another write failure | `store()` returns false and the old text stays. The game goes on |
| Another browser or device | A separate save. There is no sync |

The probe is JavaScript in `src/platform/wasm/browser.cpp` (`EM_JS`, compiled into the script, not evaluated). Without it, the exception of a refused `localStorage` goes through Qt's settings code, which has no handler for it. The selection of the store is `platform::save_storage()`, which has an answer in each `src/platform/<os>/browser.cpp`, so shared code never
asks which system it is on.

This risk is possible, but we did not see it. Safari removes script-written storage of a site that the person did not use for some time. A child who comes back can then find an empty save. Confirm in Safari on a phone (see "Still to confirm").

## A hidden tab

Qt's browser platform does not report a hidden tab. Its code (`src/plugins/platforms/wasm` in Qt 6.12) has no `visibilitychange` or `pagehide` handler and never reports a change of application state. So `applicationStateChanged` does not occur when the tab goes to the background, the window is minimised or the phone locks. Without other code, the bomb timer continues in the background.

`platform::watch_page_visibility` listens for the page's `visibilitychange` through Emscripten's own API (`emscripten_set_visibilitychange_callback`, with no script of the project). It calls the same function as the desktop, `GameController::on_application_state`. The value is `false` when the page is hidden and `true` when it shows. A hidden page pauses the run, writes the save and suspends the sound. When the page shows again, the sound resumes and the game stays on the pause screen.

A page that opens in a background tab is reported once at the start. On other systems the function does nothing, because Qt reports the state itself.

## Sound

Qt Multimedia is not part of the WebAssembly kit that aqtinstall installs for Qt 6.12.0 (the module list of that kit has no `qtmultimedia`). So the browser build has no sound backend and starts silent. The log says `audio: silent (no Qt Multimedia in this build, or no output device)`. The filter that unlocks a browser's sound on the first tap is ready for a backend.

The owner must decide between two solutions. One is Qt Multimedia built from source for the web. The other is a small backend for the browser's own audio. The `AudioBackend` interface permits that with no change to the rules.

## Size

The first measurement, of the build that includes this page (Qt 6.12.0, Emscripten 5.0.5, `-O3`, no sound backend):

| | Raw | Gzipped |
|---|---:|---:|
| `heart-boom-maths.wasm` | 27.2 MB | 9.3 MB |
| `heart-boom-maths.js` | 0.24 MB | 0.06 MB |
| The rest of the site | 0.07 MB | 0.02 MB |
| **Total** | **27.5 MB** | **9.4 MB** |

**The module is stored compressed.** The host is CloudFront. It compresses a file only when its size is [between 1,000 and 10,000,000 bytes](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/ServingCompressedFiles.html). Without other steps, it sends the module as 27 MB. The shared deploy workflow uploads files as they are and cannot mark a file as compressed (`Content-Encoding`).

So the build writes `heart-boom-maths.wasm.gz` (`cmake/HbmWebSite.cmake`). The page fetches it, unpacks it with the browser's `DecompressionStream` and gives the compiled module to Qt's loader (`config.qt.module`). The player downloads about 9.4 MB, from any host. It needs Chrome or Edge 80, Firefox 113 or Safari
16.4, or later. An older browser gets the message that it cannot run the game.

This is the one request that the page makes itself. `tools/ci/check_web_site.py` permits one `fetch` of a bare `.wasm.gz` name and no other. The policy's `connect-src 'self'` does not change.

`wasm-build.yml` records the sizes in the job summary of every run. It fails when the gzipped total is more than the budget of the `web-build` action (`gzip-budget-bytes`), 12 MiB. That budget is a placeholder, and the owner must confirm it. Most of
the module is Qt (Quick and the QML engine, statically linked). To make it smaller, use `-Oz`, link-time optimisation, or a Qt kit without the features that the game does not use. We did not measure the time that a mid-range phone takes to show the first screen.

## Hosting

The company site: `https://iainchesworthlabs.com/heart-boom-maths/app/`, beside the project's pages, in a private S3
bucket behind CloudFront ([Decisions](DECISIONS.md), 10 Dec 2026). `docs.yml` builds the game from the branch `site`, puts
it under `app/` of the built pages and deploys the two as one site ([Continuous integration](ci.md#the-site)). The branch
`site` takes the game only from a final release, so the hosted game is always the last release. A change to the pages
between releases leaves it alone. A pull request preview has the pages only, because previews block every script.

The host sends its own security headers and no content security policy for the production site, so the policy stays in the
page. The save belongs to the origin `https://iainchesworthlabs.com`, under the game's own key.

## What the CI checks

`.github/workflows/wasm-build.yml` is not a required check and runs when something the build reads changes, or by hand
(`gh workflow run wasm-build.yml --ref <branch>`).

| Job | Proves |
|---|---|
| WebAssembly rules (replays under Node) | The golden replays pass when the core is built with Emscripten and runs in Node. Eight fixed games print the same scores and hashes as the native Linux build (`tools/ci/harness_matrix.sh`) |
| WebAssembly game (build, size) | The game builds for the browser, the site is complete and closed, its module is compressed, and it is within the size budget |
| WebAssembly game (browser smoke test) | In the runner's Chrome the game starts with no script error or policy violation, requests only its own files and saves. A hidden tab leaves a paused run, which is still there after a reload (`tools/ci/web_smoke.mjs`) |

## Spike results (M2)

| Question | Answer | How it was found |
|---|---|---|
| Does a save written through `QSettings` survive a reload? | Yes, in Chromium (the app's browser pane) and headless Chrome | Run: the wallet and a paused run came back, and CONTINUE showed |
| With storage blocked? | The game starts on defaults, plays, pauses and "saves" in memory without an error. Nothing survives the reload | Run in Chromium with `localStorage` replaced by an object that throws. Read: Qt's code (cookies off falls back to a temporary file, an exception from `localStorage` is not handled) |
| Does Qt report a hidden tab? | No | Read: Qt 6.12's wasm platform plugin. Run: the hook paused and saved the game when the page's `visibilitychange` fired (simulated by overriding `document.hidden` and dispatching the event) |
| Does audio play after the first tap? | Not answered: there is no sound backend in the web kit | Read: the kit's module list and `lib/cmake` hold no Qt Multimedia |
| Download size | 9.4 MB gzipped, 27.5 MB raw | Run: a build in WSL with Emscripten 5.0.5 |

## Still to confirm

- A real hidden tab (switching tabs, locking a phone) in Chrome, Firefox and Safari, on a phone and a desktop. The event is
  the standard one and the hook is proved with a simulated event.
- Persistence in Firefox and Safari, including Safari's removal of unused storage, and Safari's private window.
- The first-screen time on a mid-range phone.
- Touch input and the layout at phone sizes in a real mobile browser.
- That the CI jobs pass on the hosted runners (written and checked locally in WSL and on Windows, not yet run there).
