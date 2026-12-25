# Building

## Prerequisites

CMake 4.0 or later, Ninja, and a C++23 compiler with `std::expected` and the C++23 library. CI builds with the oldest compilers that we support, from the pins in `.github/toolchain-versions.json`:

- GCC 16.
- Clang 23, with GCC 16's libstdc++.
- MSVC 14.51. A newer toolset passes.
- The newest Apple Clang on the macOS runners: Xcode 26.6 on `macos-26`. A nightly job that cannot fail the run tries Xcode 27.

It is possible that older compilers work, but we do not test them.

## Dependencies

Dependencies come from vcpkg, using the `iainchesworthlabs/vcpkg` fork. The build finds the fork and Qt through environment variables with the `ICL_` prefix. All the projects of the organisation share them. A variable with the prefix `HEART_BOOM_MATHS_` overrides it for this project. The presets do not
hard-code paths.

| Variable | Meaning |
|---|---|
| `ICL_VCPKG_STORE` | A directory for vcpkg checkouts. The commit that `builtin-baseline` names in `vcpkg.json` gets its own checkout in it (`<store>/<first 12 characters>`). It is made once, and every project that pins the same commit uses it. |
| `ICL_VCPKG_MIRROR` | A clone of the fork to make those checkouts from. Default `<store>/mirror`, cloned on first use. |
| `ICL_QT_ROOT` | A prebuilt Qt kit, for example `~/Qt/6.12.1/gcc_64`. `QT_ROOT_DIR` and `QTDIR` are the fallbacks. Qt is not a vcpkg dependency. Install it with aqtinstall. |
| `HEART_BOOM_MATHS_VCPKG_ROOT`, `HEART_BOOM_MATHS_QT_ROOT` | A vcpkg checkout or Qt kit used for this project only. |

A configure with none of them set stops and lists the options. Set them once in the shell profile. A project with a
Qt application pins the version in the `qt` key of `.github/toolchain-versions.json`. CI installs it from there.

## Presets

```bash
cmake --preset linux-debug
cmake --build --preset linux-debug
ctest --preset linux-debug
```

| Preset | Purpose |
|---|---|
| `linux-debug` | Debug with Tracy built in (feature `profiling`), started only when asked |
| `linux-release` | Optimised build, Tracy built in and dormant (feature `profiling`) |
| `linux-asan-ubsan` | AddressSanitizer and UndefinedBehaviorSanitizer, at -O1 (every sanitizer preset is, from `cmake/icl/IclSanitizers.cmake`) |
| `linux-tsan` | ThreadSanitizer |
| `linux-asan-o1`, `linux-ubsan` | The nightly's AddressSanitizer alone and UndefinedBehaviorSanitizer alone, at -O1 with assertions on. See [Nightly checks](testing.md#nightly-checks) |
| `linux-static-analysis`, `linux-gcc-analyzer` | Inputs of the nightly's clang-tidy, cppcheck and GCC `-fanalyzer`. Nothing is run |
| `linux-codeql` | What CodeQL builds: every C++ file Linux can compile, with CMake's C++ module scan off. Nothing is run. See [CI](ci.md#nightly) |
| `linux-coverage` | Instrumented build for gcovr |
| `macos-release`, `windows-msvc-release` | Platform builds. Tracy built in and dormant (see [Profiling](profiling.md)) |
| `linux-release-perf`, `windows-msvc-release-perf` | The release build with the performance tests built (`HEART_BOOM_MATHS_BUILD_PERF_TESTS=ON`), in a build directory of their own. See [Performance tests](testing.md#performance-tests) |
| `macos-asan-ubsan`, `windows-msvc-analyze` | The nightly's Apple Clang sanitizers, and MSVC `/analyze` (build only) |
| `windows-msvc-asan` | AddressSanitizer on Windows. No Tracy |
| `windows-msvc-profile`, `linux-profile` | Optimised with symbols, Tracy on and started at launch, for taking a profile. The Windows one also builds `tracy-capture` and `tracy-csvexport`. See [Profiling](profiling.md) |
| `ios-release` | The iPhone and iPad application (`apps/ios`), unsigned, on a Mac with Xcode. No tests and no Qt application |
| `ios-game-release` | The whole game on an iPhone or iPad, linked statically against Qt for iOS, unsigned, on a Mac with Xcode. See iOS below and [iOS, Game Center and iCloud sync](ios.md) |
| `wasm-release` | The game in a browser (`apps/game`), single-threaded. See WebAssembly below |
| `android-arm64-release`, `android-arm64-debug` | The game for an Android phone or tablet: an unsigned APK and AAB, and a debug-signed APK. See Android below |
| `wasm-core` | The rules and the text harness for Node, to check the golden replays on WebAssembly. See WebAssembly below |

On Windows, run `pwsh -NoProfile -File tools/dev/test.ps1` to load the Visual Studio environment, build
`windows-msvc-release` and run the tests (`-Filter <regex>` runs some of them). `-Perf` builds
`windows-msvc-release-perf` and runs only the performance tests.

### The game

`apps/game` is a Qt 6 Quick application. It is built when the configure finds a Qt 6.8 or newer kit. CI uses the version in the `qt` key of the toolchain file.

The option `HEART_BOOM_MATHS_BUILD_GAME` has three values. `AUTO` (the default) builds the game when there is a kit, and prints a status line when there is not. `ON` stops the configure if there is no kit. `OFF` skips the game. A machine with no Qt still builds and tests `libs/core`.

Set `ICL_QT_ROOT` once per machine (see above). The
program answers `--version` and, for tests, `--smoke-test` (it exits after the first frame).

Sound needs the `qtmultimedia` module of the Qt kit. It is an add-on in aqtinstall (`--modules qtmultimedia`) and a component of the official installer. If the configure does not find it, the configure prints a status line and builds a silent game. iPhone and iPad take their sound from AVFoundation and need no module.
See [Audio](audio.md).

The build information (version, build number, short commit, branch or tag, date, Qt version) is written at configure
time by `cmake/HbmBuildInfo.cmake`. The build number is `ICL_BUILD_NUMBER`, then `GITHUB_RUN_NUMBER`, and 0 when
neither is a whole number. A commit made after the configure shows at the next configure. 

`cmake/HbmNotices.cmake` builds the notices that About shows, at the same time. They cover Qt, each runtime dependency of `vcpkg.json` and the two font licences. The configure stops when a dependency has no licence file, so list a test-only package in `EXCLUDE`.

### WebAssembly

`wasm-release` builds `apps/game` for a browser with Qt's single-threaded kit, so the page needs no cross-origin isolation
headers. The preset is listed only when `EMSDK` is set. It needs three things in the environment:

| Variable | Meaning |
|---|---|
| `EMSDK` | An activated emsdk of the Emscripten release the Qt kit was built with: **5.0.5 for Qt 6.12.1**. The kit stops the configure with any other. (The `emscripten` key of `.github/toolchain-versions.json` holds the same release, which `wasm-core` below uses too.) |
| `HEART_BOOM_MATHS_QT_WASM_ROOT` | Qt's `wasm_singlethread` kit of the pinned Qt version. With aqtinstall: `aqt install-qt all_os wasm 6.12.1 wasm_singlethread` (the kit is under the host `all_os` and the target `wasm`) |
| `ICL_QT_ROOT` | The desktop kit of the same Qt version, which Qt uses for its host tools |

```bash
cmake --preset wasm-release
cmake --build --preset wasm-release
python3 -m http.server --directory build/wasm-release/site 8000   # then open http://localhost:8000
```

The result is the folder `build/wasm-release/site`, which is ready for any static host. It contains only the page, its script and style, Qt's loader, the module, the licence and the notices. `docs/web.md` describes the page, the save, the size
and the checks. No tests are built for it and vcpkg is not used. `python3 tools/ci/check_web_site.py --site
build/wasm-release/site` checks the site and reports its size.

`wasm-core` builds only `libs/core` and the text harness with a plain Emscripten (the `emscripten` pin, no Qt), to run under
Node:

```bash
cmake --preset wasm-core && cmake --build --preset wasm-core
node build/wasm-core/libs/core/heart_boom_maths_harness.js --check libs/core/tests/data/replays
```

The harness is built without the tests when `HEART_BOOM_MATHS_BUILD_HARNESS=ON` and `HEART_BOOM_MATHS_BUILD_TESTS=OFF`.

Sanitizers, coverage and fuzzing exclude Tracy, and so do the web and Android builds. The configure step stops with a
message when two are enabled. Tracy and its switch are in [Profiling](profiling.md).

### iOS

`cmake --preset ios-release` needs a vcpkg checkout at the baseline of `vcpkg.json` (`VCPKG_ROOT`, CI's `setup-vcpkg` action
sets it) and Xcode. It builds `build/ios-release/heart-boom-maths.app` without signing. 

The release workflow makes a signed build with three cache variables (`docs/releasing.md`, "iOS and TestFlight"). `HEART_BOOM_MATHS_IOS_SIGNING_TEAM` and `HEART_BOOM_MATHS_IOS_SIGNING_PROFILE` go together, and CMake stops when only one is there. `HEART_BOOM_MATHS_IOS_BUILD_NUMBER` sets `CFBundleVersion`. The identifier is `HEART_BOOM_MATHS_APPLICATION_ID` in `CMakeLists.txt`. Check the bundle with
`apps/ios/packaging/verify_app.sh <app> --bundle-id <id> --executable heart-boom-maths`.

`cmake --preset ios-game-release` builds the game itself. It is a cross-build with two Qt kits of the pinned version:

- The iOS kit, without the module `qtmultimedia`. The environment variable `HEART_BOOM_MATHS_QT_IOS_ROOT` is its root. vcpkg's toolchain file loads its `qt.toolchain.cmake`.
- The macOS desktop kit in `ICL_QT_ROOT`. Qt uses it for its host tools (`QT_HOST_PATH`).

`VCPKG_ROOT` is a vcpkg checkout, as for `ios-release`. vcpkg builds only the Tracy client.

The build has no tests and does not build `apps/ios`. The bundle is described in
`apps/game/ios/` (`Info.plist.in`, the entitlements, the asset catalogue) and checked with
`apps/game/ios/verify_game_app.sh <app> --bundle-id <id> --executable heart-boom-maths --entitlements build/ios-game-release/heart-boom-maths.entitlements`.
`HEART_BOOM_MATHS_IOS_BUILD_NUMBER`, `HEART_BOOM_MATHS_IOS_SIGNING_TEAM` and `HEART_BOOM_MATHS_IOS_SIGNING_PROFILE` work as for `ios-release`.

Two options select the entitlements of the bundle, and each is ON by default for a local build:

- `HEART_BOOM_MATHS_IOS_GAME_CENTER`: `com.apple.developer.game-center`.
- `HEART_BOOM_MATHS_IOS_ICLOUD`: `com.apple.developer.ubiquity-kvstore-identifier`, for iCloud sync.

 A signed build asks for an entitlement only when its
provisioning profile carries it, which the release workflow reads. Turn the matching option OFF for a profile that does not.
CMake writes the entitlements file for the two options to `heart-boom-maths.entitlements` in the build directory. Give that
file to `verify_game_app.sh`, with `--game-center` and `--icloud` set to the same states (`docs/ios.md`).
### Android

`cmake --preset android-arm64-release` (an unsigned APK and AAB) and `android-arm64-debug` (an APK signed with Android's debug
key) build `apps/game` with Qt's Android kit. The presets are listed only when `HEART_BOOM_MATHS_QT_ANDROID_ROOT` is set.
They also need these items:

- `ICL_QT_ROOT`: the desktop kit of the same version.
- `ANDROID_SDK_ROOT` and `ANDROID_NDK_ROOT`: the NDK that built the Qt kit is `27.2.12479018` for Qt 6.12.
- A JDK 17 or later.

The build does not use vcpkg and builds no tests. The packages are
under `build/<preset>/apps/game/android-build/build/outputs/`. The version code is `ICL_BUILD_NUMBER` (1 when it is not set).
Check a package with `apps/game/android/verify_package.sh`. [Android](android.md) has the details.

Put personal settings in `CMakeUserPresets.json`, which is ignored by git.
