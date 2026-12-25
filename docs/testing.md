# Testing

Tests use Catch2 through CTest. Each test carries one label that names its type: `unit`, `integration`, `system`, `ui` or `perf`. CI runs them in that order: `unit`, `integration` and `system` in parallel, `ui` at two jobs, and `perf` last on its own.

CI runs a failed test one more time by name. A pass on the second run is reported as a warning so
flaky tests stay visible. A phase that matches no tests fails, unless the phase is marked optional. The usual presets do not build the `perf` tests, so that phase finds none here. They run in their own build and job (see Performance
tests below).

| Kind | Where | Example |
|---|---|---|
| unit | `libs/*/tests` | `test_tuning.cpp` |
| integration | `apps/game` (in `CMakeLists.txt`) | `game.version` runs the program and reads its answer |
| unit, integration | `apps/game/tests` | `heart_boom_maths_game_tests`, Catch2 on the offscreen platform. It tests the tick driver, the parental gate, the controller with a manual clock and the file save store. It also tests the Game Center score service with a fake GameKit backend. A case tagged `[unit]` or `[integration]` gets that label, and a Qt warning outside the game's own `hbm.game` log category aborts the test |
| unit | `apps/game` (in `CMakeLists.txt`) | `game.audio_placeholders` runs `tools/assets/make_placeholder_sounds.py --check`, and `game.halftone_tiles` runs `tools/assets/make_halftone_tiles.py --check`. Both are added only when Python 3 is found. The app icon has no test: `tools/icons/make_icons.py --check` needs Python packages that CI does not install, so it is run by hand |
| ui | `apps/game` (in `CMakeLists.txt`) | `game.smoke` starts the program on the offscreen platform and waits for the first frame. `game.qmllint` |
| ui, unit | `apps/game/tests` | `heart_boom_maths_ui_tests`, Catch2 with a `QGuiApplication` on the offscreen platform and the software renderer. It loads the shell and the play screen at phone, tablet and desktop sizes. It moves the controller with a manual clock and reads the QML object tree. A Qt or QML warning aborts the test. A case tagged `[ui]` or `[unit]` gets that label. `heart_boom_maths_ui_tests "[shots]"` with `HBM_SHOT_DIR` set writes screenshots for the hand check against the boards. They are not committed |
| perf | `libs/core/tests/perf`, `apps/game/tests/perf` | `heart_boom_maths_core_perf`, `heart_boom_maths_game_perf` and the optional `heart_boom_maths_game_perf_gpu`: speed and memory against budgets. Built only by the `*-perf` presets |
| unit, integration | `libs/core/tests`, `apps/game` (in `CMakeLists.txt`) | Profiling ([Profiling](profiling.md)). The `[profile]` cases check that the profiling marks are real only when the build has Tracy. They also check that a replay gives the same events and hashes with the profiler off, started and stopped. `game.tracy_binary` and `game.tracy_in_core` run `tools/ci/check_binary_tracy.py` over the program and the core (Tracy is there only in a build with it). `game.no_listener_when_not_asked` and `game.loopback_listener_when_asked` run `tools/ci/check_listener.py`. Without the switch, nothing listens. With it, one listener opens, on the loopback interface only. `game.profiler_*` start the program with the flag and the variable. `tracy.refused_for_*` run the configure check as a WebAssembly and an Android build does (Tracy is refused), and `tracy.accepted_for_ios` as an iOS build does. `tools/ci/check_presets_tracy.py`, also a project rule in CI, keeps Tracy out of the web, Android, sanitizer and coverage presets. `test_developer_model.cpp` and `test_ui_developer.cpp` test the Developer page over a profiler that opens no port |

The `game.*` tests exist only when a Qt kit was found. On Windows the Qt `bin` directory must be on `PATH`.
`tools/dev/test.ps1` adds the `bin` directory of `ICL_QT_ROOT`. The scripts in `tools/ci/` carry their own tests: run
`python3 tools/ci/check_core_includes.py --self-test` and the same for `check_link_open.py` and `check_presets_tracy.py`.

## Golden replays and the text harness

A replay is a JSON file. It holds a seed and the commands of a whole run, each with its tick. It also holds the events hash, the final state hash and the score that the run must give. `docs/game-architecture.md` gives the format. With `end_tick`, a run can end when the clock runs out. `recipe` records the method that made the file.

The files are in
`libs/core/tests/data/replays/`. CMake turns each into a byte array in a generated header, so the `[replay]` test reads no
file at run time.

`heart_boom_maths_harness` (built with the tests, from `libs/core/tests/harness.cpp`) plays a game in the terminal from a seed and a script or a policy. It prints each question, the tiles, every event in words, the clock and the score.
The last line is always `FINAL score=<n> level=<n> events_hash=<hex> final_hash=<hex>`.

```bash
harness --auto perfect --seed 7                         # a whole 12-level game, perfect play
harness --auto perfect --endless-to 20                  # win, ENDLESS MODE, on to level 20
harness --auto random 42 --wallet 6 --clear-level 2     # right, wrong, hints and pauses from a second generator
harness --script some-replay.json                       # replay a file; says whether its hashes still match
harness --auto always-wrong --record wrong.json         # also write the run as a replay file
```

A rule or tuning change regenerates the affected replays in the same commit:

```bash
harness --regenerate libs/core/tests/data/replays       # rewrites each file from its recipe
harness --check libs/core/tests/data/replays            # what the ctest test harness.replays-current runs
```

Review the diff of the replay files like any other change. A replay that changes when no rule or tuning was meant to change
is a bug in the change, not a file to regenerate. The `[replay]` test failure says so and names this command.

## Coverage

`linux-coverage` builds with instrumentation. CI runs gcovr and `coverage_gate.py` against
`tools/coverage-floors.json`. The target for every component is 90% statement and 80% branch. The gate needs
each component listed by its path, so `libs/core` and `apps/game` have the same 90 and 80 as `default`.

If a component is temporarily below the target, list it with its measured value. Raise that value in the pull request of the tests that improve it, until it reaches the target. The gate prints a hint when a component is above its floor. Raise the floor in the same pull request, so that coverage only moves up.

A line that cannot be reached by a test, such as a failing system call, is excluded with a
`GCOVR_EXCL_BR_LINE` comment and a reason.

## Nightly checks

`.github/workflows/nightly.yml` runs the jobs that are too slow or too noisy for every pull request. It runs once a night against `develop`, at 02:37 UTC. By hand, use `gh workflow run nightly.yml --ref <branch>`. Add `-f jobs=cppcheck,clang-tidy` to run only those groups. The groups are `sanitizers`, `clang-tidy`, `cppcheck`, `gcc-analyzer`, `msvc-analyze`, `dependencies` and `xcode-27`.

It is not a required check and cannot block a merge. The per-pull-request sanitizer and coverage jobs stay as they are. `docs/ci.md`, "Nightly", lists the
jobs with their runners. CodeQL is `codeql.yml`.

### Sanitizers

Each leg builds the preset, then runs every test label but `perf` and `fuzz` (`.github/ci/nightly-phases.json`). `unit`, `integration` and `system` run in parallel, `ui` runs at two jobs on the offscreen platform, and all others run last. A failed test runs one more time by name, so that a flaky pass is a warning. The core's replay and property tests are the heavy ones.

| Leg | Preset | Catches |
|---|---|---|
| Clang ASan -O1 | `linux-asan-o1` | Out-of-bounds access, use after free, return or scope, double free, and leaks (LeakSanitizer is part of ASan on Linux) |
| Clang UBSan | `linux-ubsan` | Signed overflow, bad shifts, null and misaligned access, invalid enum or bool values, a float cast out of range. The first report fails the run |
| Clang TSan | `linux-tsan` | Data races and lock-order inversions |
| GCC ASan and UBSan | `linux-asan-ubsan` with GCC | The same as Clang's, from GCC's runtimes |
| MSVC ASan /O1 | `windows-msvc-asan` | The ASan checks above on Windows (MSVC has no UBSan, no TSan and no leak check) |
| Apple Clang ASan and UBSan | `macos-asan-ubsan` | The same on macOS, with Apple's runtimes |

Every sanitizer build is optimised at `-O1` (`/O1` on MSVC) and keeps the frame pointers. `cmake/icl/IclSanitizers.cmake` adds the flags to every sanitizer preset. They keep the stacks readable and the run short.

`linux-asan-o1` and `linux-ubsan`
also drop `-DNDEBUG`, so every `assert` runs. So the `linux-asan-ubsan` preset is also -O1, not -O0.
MSVC's AddressSanitizer works at any optimisation level, `/Od` included. We use the optimised build because it is faster.

The run-time options are the `env` block at the top of `nightly.yml`. Set the same three for a run by hand:

```bash
export ASAN_OPTIONS=detect_leaks=1:strict_string_checks=1:detect_stack_use_after_return=1:check_initialization_order=1
export UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1
export TSAN_OPTIONS=halt_on_error=1:second_deadlock_stack=1:ignore_noninstrumented_modules=1
```

On Windows and macOS remove `detect_leaks=1`, because those runtimes have no leak check.

`ignore_noninstrumented_modules=1` makes TSan ignore the operations of Qt's prebuilt libraries. They are not built with TSan, so it cannot see their locks. Without the option, it reports a race on the allocator each time an object goes to a Qt thread. TSan still finds a race between this project's own threads, because the project's code is instrumented.

TSan has no suppressions file. If you must hide a report, add
`tools/sanitizers/tsan.supp` with the reason on every entry and name it in `TSAN_OPTIONS`.

The application and its tests also carry two defaults in an ASan or TSan build (`apps/game/tests/sanitizer_defaults.cpp`). So the leg of a pull request, which sets no options, needs none. The first default is `ignore_noninstrumented_modules=1` for TSan. The second is LeakSanitizer's one suppression. It is for the 320 bytes that the system's fontconfig keeps when Qt first registers one of the game's fonts.

Run a leg by hand on Linux or in WSL (Clang 23 and a Qt kit, set `CC` and `CXX`, and `ICL_QT_ROOT` or `CMAKE_PREFIX_PATH`):

```bash
cmake --preset linux-asan-o1 && cmake --build --preset linux-asan-o1
ctest --test-dir build/linux-asan-o1 -LE 'perf|fuzz' -j8 --output-on-failure
```

and the same with `linux-ubsan`, `linux-tsan` and `linux-asan-ubsan`. Without a Qt kit add `-DHEART_BOOM_MATHS_BUILD_GAME=OFF`
to test the core alone. On Windows:

```powershell
pwsh -NoProfile -File tools/dev/test.ps1 -Preset windows-msvc-asan
```

which also runs the `perf` label. To leave it out, build the preset and run
`ctest --test-dir build/windows-msvc-asan -LE "perf|fuzz"` from a Visual Studio developer prompt with the Qt `bin` directory on
`PATH`. A kernel with wide address randomisation can stop a sanitizer at start ("unexpected memory mapping"):
`sudo sysctl -w vm.mmap_rnd_bits=28`.

### Static analysis and the baseline

| Job | Tool and configuration | Catches |
|---|---|---|
| clang-tidy | `.clang-tidy`: `bugprone`, `clang-analyzer`, `performance`, `portability`, and selected `cert`, `concurrency`, `cppcoreguidelines`, `misc`, `modernize` and `readability` checks, plus the naming rules. The file says which noisy checks are left out and why | Bugs, ownership slips, wasted copies, names that break the conventions |
| cppcheck | `--enable=warning,performance,portability --std=c++23 --inline-suppr`. Suppressions in `tools/static-analysis/cppcheck-suppressions.txt` | A second opinion from a different engine: bad conditions, uninitialised members, arguments passed the wrong way |
| GCC analyzer | `-fanalyzer` over `libs/core` (preset `linux-gcc-analyzer`) | Null dereference, use after free, leaks and uninitialised values on the paths the compiler follows |
| MSVC analyze | `/analyze` with the C++ Core Guidelines checker (preset `windows-msvc-analyze`) | Buffer and arithmetic overflow, uninitialised use, Core Guidelines violations. Six rules that ask for the Guidelines Support Library (`gsl::not_null`, `gsl::span` and the like) are off. Three rules that recommend `noexcept` or `constexpr` are also off, as the preset's description says |

`tools/ci/static_analysis.py` reads the output of a tool. It counts the findings for each check and file, so a count does not change when a line moves. It compares them with `tools/static-analysis-baseline.json`, the findings that we accept for now. The job fails only when a count is higher than the baseline, or when a check and file are not in it. It prints which one.

 It
writes SARIF, which the job uploads to code scanning (one category per tool) and keeps as an artifact with the log. A finding in the baseline is a task, not an approval. Code scanning shows it too.

```bash
python3 tools/ci/static_analysis.py check  --tool clang-tidy --log clang-tidy.log   # what the job does
python3 tools/ci/static_analysis.py lower  --tool clang-tidy --log clang-tidy.log   # after fixing some: lower the baseline
python3 tools/ci/static_analysis.py accept --tool clang-tidy --log clang-tidy.log   # take today's counts, whatever they are
```

`--tool` is `clang-tidy`, `cppcheck`, `gcc-analyzer` or `msvc-analyze`. To lower the baseline, fix the findings and run `lower` on the log of a run that has the fix. Commit the smaller file in the same change. The job's summary prints the command when
the baseline is higher than the findings.

`lower` never raises a count. `accept` does. Use it for a finding that you cannot fix, and put the reason in the pull request. The reviewer reads the diff of the file.

If you can, use a narrow `// NOLINT(check)` or `// cppcheck-suppress id ; reason` at the line, with the reason, and not an entry in the baseline.

To run a tool by hand, configure and build its preset (the build makes the generated sources), then:

```bash
# clang-tidy: every file of ours in the compile database, four at a time
cmake --preset linux-static-analysis && cmake --build --preset linux-static-analysis
python3 tools/ci/static_analysis.py files --compile-commands build/linux-static-analysis/compile_commands.json \
  | xargs -P "$(nproc)" -n 4 clang-tidy -p build/linux-static-analysis --quiet > clang-tidy.log 2>&1
# cppcheck: the command of the "Run cppcheck" step in nightly.yml
# GCC analyzer: CXX=g++. Use GCC 16, the CI's: GCC 14 reports false uses of uninitialised values in the standard library
cmake --preset linux-gcc-analyzer && cmake --build --preset linux-gcc-analyzer -- -k 0 2>&1 | tee gcc-analyzer.log
```

```powershell
# MSVC analyze, from a Visual Studio developer prompt
cmake --preset windows-msvc-analyze
cmake --build --preset windows-msvc-analyze -- -k 0 2>&1 | Tee-Object msvc-analyze.log
python tools/ci/static_analysis.py check --tool msvc-analyze --log msvc-analyze.log
```

The baseline is empty: any finding fails the night. The CI uses Clang 23, the distribution's cppcheck, GCC 16 and its own
MSVC, which can differ from a machine's. When the CI and a machine disagree, the CI is right: read its log artifact.

### Dependencies

The `dependencies` job reads every vcpkg port that `vcpkg.json` asks for, and the dependencies of those ports. It uses the checkout of the vcpkg fork at the baseline. It has three parts:

- `tools/ci/dependency_audit.py licences` fails when a port has no licence, or a licence that is not compatible with GPL-3.0-or-later. That file lists the accepted SPDX identifiers.
- `pip-audit` (pinned in `requirements/audit.txt`) reads `requirements/docs.txt` and fails on a known vulnerability.
- A report compares the vcpkg baseline, the ports, Qt, CMake and the Android NDK with the newest releases. It never fails.

No vulnerability database covers vcpkg ports (OSV has no vcpkg ecosystem). So only Dependabot's vcpkg updates and security alerts show one. By hand: `python3 tools/ci/dependency_audit.py licences --vcpkg-root <checkout at the baseline>` and
`pip-audit -r requirements/docs.txt`.

### Reading a failure

Open the run. **Nightly status** has a table of every job and leg with its time and a link. It opens one issue labelled `nightly`, or adds a comment to it, and closes it when a night is green. A red sanitizer leg has the report in its log, with the
stack. A failed test keeps `Testing/Temporary` as the `sanitizer-logs-<preset>` artifact for two weeks.

A red analyser job has
the new findings in its summary and the whole log and SARIF as an artifact. A report that appears on one sanitizer leg only
usually comes from that runtime. Look for a frame in this project's code first, and then at Qt.

## Running one kind

```bash
ctest --preset linux-debug -L unit
```

The hidden tests tagged `[screenshots]` make pictures for a design review. They write PNG files only when `HBM_SCREENSHOT_DIR` names a folder:

- `Screenshots of the PLAYERS screen and the name screen of a player`, in compact and regular size.
- `Screenshots of the title's player card` (`title-card-*.png`), in `test_ui_journeys.cpp`.
- `Screenshots of the alert frame at the window edge` (`alert-frame-*.png`), in `test_ui_play.cpp`. They simulate the safe-area margins of a phone. The `masked` ones are black outside a rounded rectangle, to show a phone's own corners.
- `Screenshots of Settings with the iCloud sync row` (`settings-icloud-compact.png` and `settings-icloud-regular.png`), in `test_ui_cloud.cpp`.

Run them by hand: `HBM_SCREENSHOT_DIR=private/qa-compare/players heart_boom_maths_ui_tests "[screenshots]"`.

## Performance tests

The tests labelled `perf` catch a regression in speed or memory. They are **not part of the usual run**. The option `HEART_BOOM_MATHS_BUILD_PERF_TESTS` is on only in the two `*-perf` presets. So `ctest` and the pull request gate do not build or run them, and a busy machine cannot fail a good change. They have a separate build directory and run one test at a time. They run nightly in `perf.yml` and by hand.

```bash
pwsh tools/dev/test.ps1 -Perf          # Windows: builds windows-msvc-release-perf, runs label perf, prints the summary
cmake --preset linux-release-perf && cmake --build --preset linux-release-perf
ctest --preset linux-release-perf      # one PERF line per measurement
python3 tools/ci/perf_report.py        # the table, summary.json and summary.csv in <build>/perf-results
```

**What they measure.** Each measurement is the median and the best of nine repetitions after a warm-up, with enough work to be stable. The clock is `std::chrono::steady_clock` in the test, never in the core.

| Program | Measures |
|---|---|
| `heart_boom_maths_core_perf` (`libs/core/tests/perf`) | Ticks per second of a running session (a million ticks of perfect play through the campaign and into endless play, with answers). Questions dealt per second at levels 1, 2, 5, 12, 13, 20 and 100. `snapshot()`, `restore()` and `state_hash()` per call at a campaign and an endless level. Writing and reading a full save (a top 10 and a paused run) and the JSON under it. The hostile 256 KiB inputs: widest array, most members, deepest nesting, too large, too long a string. Parsing and playing every golden replay, which includes the 12-level game and the endless run to level 20. The heap allocations per tick, per answer and per question, counted by a replacement of the global `operator new` that only this program has |
| `heart_boom_maths_game_perf` (`apps/game/tests/perf`) | `GameController::advance_time` per frame, and `answer()` with its signals, on a manual clock. The controller's start-up. The save file's write and read, and `persist()`. The time from the request for a screen to its first polished frame. The screens are Title, Play (three sizes), Level clear, Name entry, Top 10, About and the notices text. The frame time of the Play screen at three sizes, during a level with the held feedback animations at 60 Hz. The numbers are the mean, p95, p99, max and the count of frames over 16.7 ms. A hundred cycles through the screens, which must leave the number of QML objects where it was and the process within a few megabytes |
| `heart_boom_maths_game_perf_gpu` | The optional GPU test: the Play screen on the machine's own renderer, with the GPU time of each frame from `QRhiCommandBuffer::lastCompletedGpuTime()`. It reports and never fails. It needs `HBM_PERF_GPU=1`, a window system (not `offscreen`) and a graphics API that gives timestamps. Without them it skips itself and gives the reason |

The game's numbers are for the **software renderer on the offscreen platform** (their names end in `.software`), as for the `ui` tests. They measure the QML and the C++, not a phone's GPU. A screen's time is its first visit in a fresh QML engine.
The frame times are of the warm screen. The game's programs do not count allocations. Qt's libraries free memory that the program allocates, so a replaced `operator new` makes them crash.

**The result line and the files.** Each measurement prints one line,
`PERF name=... metric=... unit=... median=... best=... budget=... pass=...` and writes `<build>/perf-results/<name>.json`. Any extra numbers follow as `key=value`. Then `tools/ci/perf_report.py` reads all the files and prints the table. It writes `summary.json` and `summary.csv`, to compare one night with the next. It exits 1 when a result is over its budget.

**Budgets.** `tools/perf-budgets.json` holds one entry per measurement: the name, metric, unit and budget. It also holds the median and the machine at the time of the setting. A test fails only when its **median** is over its budget, or has no budget. 

The budgets have a deliberate margin. It is four times the median for a time and twice for a count. A budget is never below 100 ns, 50 us or 4 MiB. So a slower runner passes and only a real regression fails. Examples are a test that is many times slower, one more allocation per tick, or a screen that leaks.

A count of zero stays zero: `core.alloc.per_tick` and `app.leak.objects_after_100_cycles` are exact.

After a deliberate change, or for a new class of machine, set the budgets again. Run the perf tests locally with the budget check off, and let the script write the file:

```bash
HBM_PERF_NO_BUDGET=1 pwsh tools/dev/test.ps1 -Perf          # reports, never fails
python tools/ci/perf_report.py --update-budgets --results build/windows-msvc-release-perf/perf-results \
    --machine "describe this machine"
```

`--update-budgets` refuses to run when `CI` or `GITHUB_ACTIONS` is set. A new test gets its entry the same way. The diff of
`perf-budgets.json` (one entry to a line) is reviewed like any other change. Say in the pull request why a budget rose.

**Baseline.** Set on an AMD Ryzen 9 5950X (16 cores, 32 threads), Windows 11, MSVC Release, Qt 6.12.0, software renderer. The machine also ran other builds at the same time, so the numbers are not the best case. We do not know a Linux runner's numbers yet. The first nightly run is its baseline, and the budgets change from it if necessary.

| Measurement | Median | Budget |
|---|---|---|
| Session tick (an answer every 2 s of play) | 16 ns (62 million ticks a second) | 100 ns |
| Allocations per tick, per answer | 0, 2 | 0, 4 |
| Deal a question at level 1, 5, 12, 20, 100 | 103, 184, 198, 211, 219 ns | 420 to 880 ns |
| `snapshot()`, `restore()`, `state_hash()` | 137 ns, 1.0 to 1.2 us, 385 ns | 0.55 us, 4.2 to 4.8 us, 1.6 us |
| `serialise`, `parse_save` of a full save | 4.6 us, 7.7 us | 19 us, 31 us |
| Hostile 256 KiB: widest array, most members | 6.6 ms, 7.9 ms | 27 ms, 32 ms |
| Hostile 256 KiB: deepest nesting, too large | 0.46 us, 8 ns | 1.9 us, 100 ns |
| Replay run: the 12-level game, endless to level 20 | 143 us, 255 us | 580 us, 1.0 ms |
| `advance_time` per frame, `answer()` with 8.6 signals | 48 ns, 3.2 us | 200 ns, 13 us |
| Controller start-up with a full save | 13.9 us | 56 us |
| Save file: write, read, `persist()` | 1.6 ms, 124 us, 2.1 ms | 6.6 ms, 0.5 ms, 8.3 ms |
| To first frame: Title (cold engine), Play on a phone, Level clear, Name entry, Top 10, About | 24, 16, 7, 12, 12, 23 ms | four times each |
| To first frame: Third-party notices (Xeon 2.1 GHz, Linux) | 24 ms | 98 ms |
| To first frame: Play on a tablet, on a desktop | 21 ms, 29 ms | 84 ms, 120 ms |
| Play frame time p95: phone, tablet, desktop | 2.0, 3.3, 3.5 ms | 8.1, 14, 14 ms |
| Play frames over 16.7 ms, of 600 per size | 0, 0, 3 (one of 54 ms, a one-off) | reported only |
| 100 screen cycles: new objects, process growth | 0, about 1.2 MB | 0, 4 MiB |
| GPU time of a Play frame (RTX 4090, Direct3D 11) | 0.03 ms median, 0.08 ms p95 | reported only |

The rules allocate nothing in a tick. An answer makes two allocations (the events it hands over) and dealing a question
about one (the deck, or the list of questions already dealt). The standard library of a Linux build counts a little fewer.
