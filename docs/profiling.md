# Profiling

The game has marks for the profiler [Tracy](https://github.com/wolfpld/tracy). They are in the rules library (`libs/core`), the app layer, the save, the sound and the scene graph's frame. So a trace shows the time from a command to the picture on the screen. The numbers measured on one machine are at the end of this page.

The Tracy client is **built into the desktop builds and the iPhone and iPad app, dormant**. It starts only when a person
asks for it. The web and Android builds, and the sanitizer, coverage and fuzz builds, have no Tracy at all.

| Build | Tracy is | It starts |
|---|---|---|
| `windows-msvc-release`, `linux-release`, `macos-release` | built in, dormant | only for `--profile`, `HBM_PROFILE=1` or the Developer page |
| `linux-debug` (and any Debug build with `ICL_ENABLE_TRACY=ON`) | built in, dormant | the same |
| `ios-game-release`, and so the App Store app | built in, dormant | only for the switch of the Developer page |
| `windows-msvc-profile`, `linux-profile` | built in | at launch. `--no-profile` stops it |
| `windows-msvc-asan`, `linux-asan-ubsan`, `linux-tsan`, `linux-coverage`, fuzz | not built | never |
| `wasm-release`, `android-*`, and `ios-release` (the stub) | not built | never. The configure stops if it is asked for on the web or Android |

A Debug build follows the same switch as a release. So there is one way to start the profiler everywhere, and a debug test run opens no socket. (The profile presets exist to take a trace, so they start by
default.)

## What is listening, when, and how to be sure it is not

A running Tracy client opens one TCP port (8086, `TRACY_PORT` in the environment changes it), and on a desktop it
sends discovery broadcasts. Four settings of the client library, made by the overlay port in `vcpkg-overlay-ports/tracy`,
decide when, to whom and what:

- **Manual lifetime** (`TRACY_MANUAL_LIFETIME`): By default, Tracy starts its worker thread and opens its socket in a static initialiser, before `main`. It does that in every process that links it. Here the client does not exist until the program calls `tracy::StartupProfiler()`. That call is only in `profile::start()`, and only the switches below call it. Without the switch, a process has no Tracy thread, no socket, no broadcast and no allocation.
- **Only localhost** (`TRACY_ONLY_LOCALHOST`), but not on [iPhone and iPad](#iphone-and-ipad): the listener and the broadcast are bound to the loopback interface
  (127.0.0.1). The machine's network address does not answer. To profile from another machine, tunnel the port
  (`ssh -L 8086:127.0.0.1:8086 host`).
- **On demand** (`TRACY_ON_DEMAND`): once started, nothing is collected until a viewer connects.
- **No code transfer** (`TRACY_NO_CODE_TRANSFER`): without it, a connected viewer can read any file that the game can open
  and that is older than the game. The viewer cannot show the machine code of a function.

Until `main()` starts the client, every mark of the game is one relaxed atomic load and a branch that is not taken.

`main()` reads the switch at launch, in this order (`apps/game/src/profiling/profile_switch.hpp`):

1. The command line. `--profile` starts it and `--no-profile` does not. `--profile-wait` starts it and waits (at most 30 s) for a viewer before the window opens. Then the start-up is in the trace. The last switch wins.
2. The environment variable `HBM_PROFILE`, in capital or small letters. `1`, `true`, `on` or `yes` starts it. `wait` starts it and waits. `0`, `false`, `off` or `no` does not start it. The program ignores all other values, so an incorrect value never opens or closes a profiler.
3. The switches of the [Developer page](#the-developer-page), when one is on.
4. The build's default: off, except in the profile presets.

The Developer page can also start it later, while the game runs. Nothing else starts it. When it starts, the program prints one line to the error stream:
`Tracy profiler started: connect a Tracy 0.15.1 profiler to 127.0.0.1:8086`.

**To make sure that there is no listener** in a build that has Tracy, look for the line above. It must not be there. While the game runs, `netstat -an | findstr 8086` (Windows) or `ss -ltn | grep 8086` (Linux) must show nothing. The test suite checks the same for the built program:

- `game.no_listener_when_not_asked` starts the program without the switch. During the full run, it tries to connect to the profiler's port on the loopback interface. Nothing accepts, and the program never says that it started the profiler.
- `game.loopback_listener_when_asked` starts it with `--profile`. The loopback port accepts a connection and the machine's own network address does not. The program says one time that it started the profiler.
- `game.profiler_dormant`, `game.profiler_declined`, `game.profiler_asked_by_flag` and `game.profiler_asked_by_environment`
  check the same by what the program prints, including that the command line beats the environment.
- `game.tracy_binary` and `game.tracy_in_core` check that the program and the rules library carry Tracy only when the build has it (`tools/ci/check_binary_tracy.py`).
- `tracy.refused_for_EMSCRIPTEN` and `tracy.refused_for_ANDROID` run the configure check (`tools/ci/tracy_platform_check.cmake`) as a WebAssembly and an Android build does. The check refuses Tracy there.
- The configure of a desktop build stops if its Tracy client is not loopback-only (`cmake/HbmProfiling.cmake`).
- `tools/ci/check_presets_tracy.py` (a project rule in CI) checks that no web, Android, sanitizer, coverage or fuzz preset has Tracy on. The configure of such a build stops if `ICL_ENABLE_TRACY` is on (`cmake/HbmProfiling.cmake`).

The `[profile]` tests of the core check that a replay gives the same events and hashes with the profiler never started, started and stopped. A mark only observes.

## The Developer page

Five taps on the version in About show the row Developer, and the parental gate is in front of its page. The page has two switches, which `developer.ini` keeps beside the save:

- **Profiler** starts Tracy now and at each start of the game. Tracy cannot stop while the threads of the game use it, so off is for the next start.
- **Wait for Tracy** starts Tracy at the next start only, and waits at most 10 seconds for a viewer. Then the start-up is in the trace.

The page also shows the status and the address to type in the viewer. A build with no Tracy says so. The model is `apps/game/src/developer_model.hpp`. A smoke test and a scripted run do not read the switches.

A profiler that starts from the page has no `startup` section and no `startup.first_frame_ms`. It has no GPU frame time either, because Qt must be asked for the timestamps before the window opens.

## iPhone and iPad

The App Store app has the client. No viewer can run on the device, so there the listener accepts a connection from the local network. The client does not announce itself (`TRACY_NO_BROADCAST`). Apple asks for a permission to send or to connect, but not to accept a connection. So there is no prompt and no usage text ([TN3179](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy)).

1. Put the device and the computer on the same network.
2. Open the Developer page and turn **Profiler** on. The page shows the address of the device.
3. In Tracy 0.15.1 on the computer, type that address and press Connect. The device is not in Tracy's list of clients.
4. Turn the switch off at the end, and close the game.

iOS takes the port from an app that it suspends. When the game comes back, it opens the port again with `tracy::ListenAgain()`, an addition of the overlay port (`listen-again.patch`, from Cubeulator).

A person on the same network can connect while the profiler is on. That person can read times, the names of the marks and details of the device. The marks have no names of players.

## Profiling a release

No rebuild. With a release build of the game (the one you ship, or a CI artifact):

```sh
HBM_PROFILE=1 ./heart-boom-maths          # Linux, macOS (set it in the launching environment)
heart-boom-maths.exe --profile            # Windows
```

then start the Tracy viewer, press Connect and enter `127.0.0.1`. For the start-up too, use `--profile-wait` and start
the viewer (or `tracy-capture`) within 30 seconds: the program waits before it builds anything.

Use a viewer of the **same version** as the client (0.15.1). The wire protocol changes between releases.

## Building

`ICL_ENABLE_TRACY` is on in the desktop release and debug presets and in `ios-game-release` (they set the vcpkg feature `profiling` too) and off
everywhere else. The feature supplies the Tracy client from `vcpkg-overlay-ports/tracy`, an overlay of the registry's
port. The overlay adds three compile-time options (`manual-lifetime`, `only-localhost`, `no-broadcast`) and one patch. A new Tracy
version means re-copying the registry's port at the new baseline and re-applying those lines.

With it off, every mark is empty and Tracy need not be installed.

For a trace you want the command-line tools. `windows-msvc-profile` builds them (the `profiling-tools` feature, built for
the host) and starts profiling at launch:

```sh
cmake --preset windows-msvc-profile
cmake --build --preset windows-msvc-profile
```

`linux-profile` is the same without the tools (add `profiling-tools` to `VCPKG_MANIFEST_FEATURES` to get them). The
preset is RelWithDebInfo: optimised, with symbols, the right shape for a profiler. Take numbers from it or from a
release. A Debug build is for finding where something happens, not how long it takes.

## Capturing a trace

```sh
TOOLS=build/windows-msvc-profile/vcpkg_installed/x64-windows/tools/tracy

# start the capture first; it waits for the program to appear
$TOOLS/tracy-capture -o game.tracy -a 127.0.0.1 -f &
build/windows-msvc-profile/apps/game/heart-boom-maths.exe --profile-run 90 --profile-summary summary.json

$TOOLS/tracy-csvexport game.tracy > zones.csv         # per-zone statistics: count, total, mean, min, max
$TOOLS/tracy-csvexport -e game.tracy > self.csv       # the same by self time
$TOOLS/tracy-csvexport -u game.tracy > events.csv     # every zone event
$TOOLS/tracy-csvexport -m game.tracy > messages.csv   # the messages (phases, backend, scene graph life)
$TOOLS/tracy-csvexport -u -p game.tracy > plots.csv   # zone events, then the plot samples
```

The capture ends when the program exits. Interactively, run the `tracy-profiler` GUI (0.15.1) and press Connect.

In the GUI: the frame set `UI` is the presentation cadence (one frame per presented picture). Threads `main`
(the GUI thread) and the scene graph's render thread carry the zones. Plots are listed below. Messages mark the screens and the phases of a scripted run. Sections filter the timeline to the start-up or to play.
The information window has the version, the revision, the branch and the graphics backend.

## What is instrumented

Zone names are `<layer>.<thing>`, lower case, dotted. They are what the CSV and the viewer show, so they are the stable
interface: rename one deliberately.

| Layer | Zones |
|---|---|
| core: session | `session.start_game`, `.begin_level`, `.deal_question`, `.tick`, `.answer`, `.use_hint`, `.next_level`, `.snapshot`, `.restore`, `.state_hash` |
| core: question generator | `generator.begin_level` (the deck build), `generator.next` (the deal), `generator.snapshot` |
| core: data | `json.parse`, `json.write`, `save.parse`, `save.serialise`, `save.parse_shared`, `save.serialise_shared`, `save.merge`, `save_manager.load`, `save_manager.save`, `replay.parse`, `replay.write`, `replay.run` |
| controller | `controller.construct`, `.start_game`, `.continue_game`, `.answer`, `.use_hint`, `.pause`, `.resume`, `.quit`, `.next_level`, `.keep_going`, `.finish`. `.save_name`, `.select_player`, `.add_player`, `.rename_player`, `.submit_gate`, `.on_application_state`, `.advance_time`. `.process`, `.refresh_view`, `.handle_event`, `.remember_answer`, `.finish_game`, `.sync_driver`, `.update_music`, `.persist`, `.save_now`, `.remember_run`, `.cloud_sync`, `.apply_settings` |
| tick driver, feedback, gate | `tick_driver.ticks_due`, `feedback.on_correct`, `.on_wrong`, `.on_game_over`, `.hold`, `.clear`, `.read_answered`, `gate.make_challenge`, `gate.answer_matches` |
| services | `save_store.load`, `.store`, `.set_damaged_aside`. `audio.play_effect`, `.play_music`, `.set_enabled`, `.refresh_music`, `.load_players`, `.backend_play_effect`. `cloud.read`, `.write`. `scores.set_enabled`, `.submit`. `haptics.fire`. `notices.read`. `build_info.current` |
| start-up | `main`, `startup.load_qml` |
| scene graph (render thread) | `render.sync` is the blocked GUI thread while the scene graph copies the QML scene. `render.rhi_frame` is the whole RHI frame: start, record, submit and present. `render.frame` is the scene graph's render. `render.pass` is the record of the main pass. `render.gpu` is the work of the GPU for the pass, on Direct3D 11 and OpenGL |

The plots are:

- `session.ticks_left`, `controller.ticks_due` and `startup.first_frame_ms`.
- `render.frame_ms`: the time between presentations.
- `GPU frame time (ms)`: from the RHI's timestamps, on any backend that has them.
- `profile.phase`: the phase of a scripted run.
- With `--profile-sg-stats`: `qsg.nodes`, `qsg.batches`, `qsg.frame_ms`, `qsg.sync_ms`, `qsg.render_ms`, `qsg.swap_ms` and `qsg.renderer_*_ms`.

The messages are:

- `screen.<name>`: the screen or the page that shows, with its name in `AppShell.qml`.
- `app.put_away` and `app.came_back`.
- `session.alert_entered`, `graphics backend: ...`, the phases of a scripted run and `render.gpu_zone_unavailable`.

The frame set is `UI`. The section `startup` is from the start of `main` to the loaded window. The section `play` is a level that runs, until a pause, a card or the end. A section that starts before the viewer connects is not in the trace, so use `--profile-wait` for `startup`.

### The scene graph, CPU and GPU

`RenderProfiler` (`apps/game/src/profiling/tracy/render_profiler.cpp`) connects to the window's signals. They are `beforeSynchronizing` to `afterSynchronizing`, `beforeFrameBegin` to `afterFrameEnd`, `beforeRendering` to `afterRendering`, `beforeRenderPassRecording` to `afterRenderPassRecording`, and `frameSwapped`. It draws the zones above on the render thread, because a GPU context must be there. It is installed only while the profiler runs, or for a scripted run.

- **GPU zone.** On Direct3D 11, Qt's default on Windows, Tracy's D3D11 context uses the device and the immediate context of Qt (`QSGRendererInterface`). On OpenGL, Qt's default on Linux, Tracy's OpenGL context uses the functions of the window's `QOpenGLContext`. The timestamps go around the main render pass, between `beginExternalCommands()` and `endExternalCommands()`. Those calls first replay the commands that Qt recorded, so the timestamps are in order.
- **No GPU zone.** Metal and Direct3D 12 get only the plot, because Tracy needs a pass descriptor or a command list that Qt does not give. Vulkan is not the default on any desktop, and Tracy's context for it needs one more dependency, so it is not built. A driver with no timestamps gets no zone. The trace then says `render.gpu_zone_unavailable`.
- **GPU frame time plot.** The plot "GPU frame time (ms)" shows `QRhiCommandBuffer::lastCompletedGpuTime()` (Qt 6.6 and later). The RHI must have timestamps, and the profiling code asks for them with `QSG_RHI_PROFILE=1`. D3D11, Metal, Vulkan and OpenGL with timer queries support `QRhi::Timestamps`. The RHI's header is semi-public, so a build with Tracy links Qt's
  `GuiPrivate` target.
- **Batches and nodes.** Qt exposes no API for these. `--profile-sg-stats` turns on the scene graph's own log (`QSG_RENDERER_DEBUG=render` and `qt.scenegraph.time.*`) and reads it (`scene_graph_log.cpp`). It gives the nodes, the batches and the phases of each frame, as plots and as counts in the summary. The format is Qt's and can change. The log also costs frame time, so take it in a separate run.

## The scripted run

`--profile-run <seconds>` plays scripted games through the real controller and the real window for a fixed time, with the
real clock, and quits. `--profile-summary <file>` writes the per-phase statistics as JSON (to the output otherwise).
It needs a build with Tracy (the profile, release or debug presets) and does not start the profiler by itself: add
`--profile` for a trace. It plays on an in-memory save, so the player's save is never touched, and the sound is real.

Each phase gets a part of the seconds in proportion to its weight. The phases are:

- The title, and the new game page.
- A level on a phone window (390 by 844).
- The alert. Wrong answers remove time until the alert is on, and then the script stops the answers.
- A level on a tablet window (820 by 1180) and on a desktop window (1280 by 800).
- Endless play at a fast pace, to about level 26.
- A rush in Times tables, and then the look again page with the sums that it missed.
- The top 10 on the phone and the tablet.

The game has two size classes (`Theme.compactMaxWidth` is 600), so the tablet and the desktop are two shapes of the same class. For each phase, the summary has:

- The presented frames, and the idle gaps (more than 250 ms, on a screen with nothing to move).
- The interval mean, p95, p99 and max, and the dropped frames (gaps of more than 33.3 ms).
- The render thread's work per frame (`beforeRendering` to `afterRendering`), and the number of times that it was longer than one refresh.
- The GPU frame time, and the visible items of the QML scene.
- The nodes and batches, with `--profile-sg-stats`.

## What it costs

The machine is the one in [The first profile](#the-first-profile). The table compares the release preset (`windows-msvc-release`, optimised, Tracy dormant) with the same source and `-DICL_ENABLE_TRACY=OFF` (no Tracy). The values are medians of 20 interleaved runs of each.

| | No Tracy | Tracy, dormant (switch unset) | Tracy started, no viewer | Viewer capturing |
|---|---|---|---|---|
| One `HBM_ZONE`, ns | 0 (the macro is empty) | +0.65 | +1.7 | about 25 (Tracy's figure, not measured here) |
| One `HBM_PLOT`, ns | 0 | +0.43 | +1.3 | |
| Start-up: `--smoke-test`, process start to exit, ms | 693 | 699 (+6, inside the 32 ms spread of the runs) | 1060 (+370: starting the client and stopping it at exit) | |
| Idle at the title: working set, MB | 98.8 | 100.1 | 278.8 (Tracy's queues) | |
| Threads of the process | 114 | 114 | 117 | |
| Program size, KB | 4438 | 4511 (+73), plus `TracyClient.dll` 137 KB | | |
| A scripted 90 s run: frame interval p95 (play, tablet) ms | not available | 16.0 | 15.3 | 15.5 |

The cost of one mark comes from a loop of a no-inline function, minus the same loop without the mark. It is the best of nine runs of 50 million calls. The differences between the scripted runs are smaller than the noise. On all three, the render thread's work per frame is 0.3 ms and the first frame is at 0.87 to 0.95 s. During play, the game makes about 400 marks a second (37 000 zone events in 90 s). So the dormant client costs some hundreds of nanoseconds a second.

A started client with no viewer costs memory and the thread. Use `--no-profile` (the default) for all other work.

## The first profile

These are the results of one capture of the game before version 1.0, on one machine that also ran other builds. The scripted run did not have the new game page, the rush or the look again page then. So read the orders of magnitude and the ratios, not the last digit.

- Machine: AMD Ryzen 9 5950X, 96 GB, NVIDIA GeForce RTX 4090, Windows 11 Pro for Workstations 10.0.26200. The screen is one Acer X34 P (3440 by 1440). Qt reports a 10 ms refresh period, and Qt's animation driver runs at 60 Hz (16.7 ms).
- Renderer: Direct3D 11 through Qt's RHI, the threaded render loop.
- Build: `windows-msvc-profile` (RelWithDebInfo, MSVC 14.51), Qt 6.12.0, Tracy 0.14.1 (port version 2).
- Run: `heart-boom-maths.exe --profile-run 90`, captured with `tracy-capture` and read with `tracy-csvexport`. The scene graph's
  nodes and batches from a second run with `--profile-sg-stats`.

### Frames

Interval is the time between presentations. A screen with nothing to move draws nothing. So a pause of a quarter of a second or more is an idle gap, and the interval does not count it. Dropped is a gap of more than 33.3 ms. It is a missed 60 fps frame, or a pause while the screen did not move, such as the answer feedback. 

Work is the time that the render thread uses to record the frame
(`beforeRendering` to `afterRendering`). GPU is `lastCompletedGpuTime()`.

| Phase | Window | s | Frames | Interval mean / p95 / p99 / max ms | Dropped | Work mean / p99 / max ms | GPU mean / p95 / max ms |
|---|---|---|---|---|---|---|---|
| Title | 390 x 844 | 3.9 | 1 | (idle) | 0 | 1.9 (the first frame) | |
| Play, level 1 to 2 | 390 x 844 | 11.7 | 641 | 18.2 / 20.8 / 51.0 / 247 | 20 | 0.32 / 0.98 / 1.4 | 0.16 / 0.21 / 2.9 |
| Alert | 390 x 844 | 5.9 | 344 | 17.1 / 20.2 / 40.2 / 70.0 | 4 | 0.34 / 0.62 / 0.74 | 0.16 / 0.16 / 2.9 |
| Play, level 3 to 5 | 820 x 1180 | 11.8 | 791 | 14.1 / 15.5 / 92.9 / 101 | 23 | 0.30 / 0.64 / 0.97 | 0.21 / 0.21 / 3.1 |
| Play, level 5 to 6 | 1280 x 800 | 11.8 | 836 | 13.7 / 14.6 / 93.1 / 116 | 21 | 0.28 / 0.59 / 1.3 | 0.21 / 0.27 / 2.8 |
| Endless, level 6 to 27 | 1280 x 800 | 39.1 | 2744 | 14.3 / 15.2 / 92.8 / 95.1 | 80 | 0.29 / 0.55 / 1.1 | 0.19 / 0.21 / 0.52 |
| Top 10 | 390 x 844 | 2.9 | 2 | (idle) | 0 | 0.43 | |
| Top 10 | 820 x 1180 | 2.9 | 1 | (idle) | 0 | 0.05 | |

The 90 ms gaps (p99 on the tablet and desktop) are the pauses between answers, when nothing animates. The work behind every
frame is under 1.5 ms of CPU and about 0.2 ms of GPU, a tenth of a 60 fps frame. The 250 ms gap in the first play phase is the window resize and the first frame of the play screen. The first draw after a resize takes 75 to 130 ms, and the first frame of the program takes 130 to 230 ms. Qt makes the pipelines at those times.

The QML scene has 68 visible items on the title and 141 to 150 on the play screen. It has 135 on the alert and 45 on the top 10.

### Scene graph

These numbers come from `--profile-sg-stats`. They are the nodes and batches (opaque and alpha) of the last frame of each phase, and the maximum in the phase.

| Screen | Opaque nodes / batches | Alpha nodes / batches | Most nodes / batches |
|---|---|---|---|
| Title | 2 / 2 | 46 / 35 | 48 / 37 |
| Play (phone) | 4 / 4 | 52 / 37 | 69 / 51 |
| Play (tablet) | 4 / 4 | 56 / 42 | 69 / 51 |
| Play (desktop) | 4 / 4 | 59 / 40 | 72 / 53 |
| Alert (phone) | 5 / 4 | 61 / 46 | 69 / 51 |
| Endless (desktop) | 4 / 4 | 65 / 44 | 69 / 48 |
| Top 10 (phone) | 2 / 2 | 16 / 11 | 31 / 15 |
| Top 10 (tablet) | 2 / 2 | 16 / 11 | 18 / 13 |

### Zones

Over the 90 s run, by total time (inclusive) and by self time, with per-call time. Times in milliseconds.

| Zone | Calls | Total | Self | Mean per call | Max |
|---|---|---|---|---|---|
| `render.rhi_frame` (render thread) | 5367 | 8936 | 7111 | 1.66 | 129 |
| `render.frame` (record the frame) | 5367 | 1609 | 858 | 0.30 | 7.8 |
| `controller.process` | 1749 | 1194 | 2 | 0.68 | 27 |
| `controller.answer` | 261 | 890 | 0.3 | 3.41 | 27 |
| `render.pass` | 5367 | 733 | 733 | 0.14 | 1.7 |
| `controller.handle_event` | 579 | 724 | 1.3 | 1.25 | 24 |
| `feedback.on_correct` | 242 | 616 | 455 | 2.54 (1.88 self) | 24 |
| `controller.refresh_view` | 1749 | 467 | 467 | 0.27 | 21 |
| `startup.load_qml` | 1 | 262 | 262 | 262 | 262 |
| `render.sync` (GUI thread blocked) | 5367 | 216 | 216 | 0.04 | 5.3 |
| `feedback.hold`, `feedback.clear` | 260, 70 | 173, 142 | 173, 142 | 0.67, 2.0 | 24, 3.6 |
| `controller.next_level` | 25 | 119 | 0 | 4.7 | 21 |

For the rules library in the same run, these are the times of one call in microseconds. `session.answer` is 7.9 (260 calls) and `session.tick` is 1.0 (1457 calls). `session.deal_question` is 4.6 and `generator.next` is 3.1. `generator.begin_level` (the deck) is 14 and `session.begin_level` is 20. For each save, `save.serialise` is 9 and `json.write` is 2.6. The total is less than 10 ms in 90 s.

The save to disk (`save_store.store`) happens at
the pause and the end, and is a file write of a few kilobytes.

### The three biggest costs, and what they suggest

Nothing was changed for this page. These are findings.

1. **An answer costs 3.4 ms on the GUI thread, 27 ms at worst** (`controller.answer`, 889 ms in the run). The rules take 8 microseconds of it. `feedback.on_correct` takes 2.5 ms, and 1.9 ms of that is the QML bindings that react to its signals. The other time is the signals of `handle_event`. 27 ms is more than a frame at 60 fps. It occurs once, at the end of a level (`controller.next_level` 4.7 ms, 21 ms at worst). The cost is the QML side of the signals, not the game's rules. To decrease it, send fewer property signals for each answer. Also make the feedback and level-clear bindings smaller.
2. **Every tick refreshes the view for 0.27 ms, 21 ms at worst** (`controller.refresh_view`, 467 ms). It runs 20 times a second, and once for each command. The timer and score signals go to QML at the same rate. It is less than 2% of a frame, but it is the largest constant cost of the app layer. To decrease it, emit only the changes, because the controller already compares. Also keep the bindings that read `timeChanged` small.
3. **The first frame is at 0.87 to 0.95 s after the start.** `startup.load_qml` (the QML engine and its components) takes 262 ms of it. The first frame's pipelines take 130 to 230 ms. A window resize takes 75 to 130 ms on the next frame. The other time is Qt's own start and the audio start (`audio.load_players`). On a phone the same work is slower. To decrease it, make the pipelines earlier, or use less QML on the title screen.

Not a cost: the rules library (microseconds), the render thread (0.3 ms of CPU and 0.2 ms of GPU per frame), the save. In `render.rhi_frame`, 7.1 of the 8.9 seconds are the wait for the display.

The title screen correctly draws nothing while it does not move. A started profiler with no viewer uses 180 MB more memory (Tracy's queues), so do not leave it on.

## Adding instrumentation

Include `heart_boom_maths/profile.hpp` (the core's, which the app layer uses too) and use the macros. Do not use other parts of Tracy's API outside it, because only the macros compile to nothing. `tools/ci/check_core_includes.py` fails the build if another file of `libs/core` includes Tracy.

| Macro | Use |
|---|---|
| `HBM_ZONE("layer.name")` | a zone for the rest of the C++ scope. The default choice. `HBM_ZONE_FN()` names it after the function |
| `HBM_ZONE_VALUE(n)` | attaches a number to the zone of the enclosing `HBM_ZONE` |
| `HBM_PLOT("name", n)` | a number on a timeline, integer or floating point |
| `HBM_MESSAGE("text")`, `HBM_MESSAGE_DYNAMIC(view)` | a discrete event. The first needs a literal, the second copies a string built at run time |
| `HBM_FRAME_MARK("name")` | a frame boundary of a named set |
| `HBM_THREAD_NAME("name")` | names the calling thread, once per thread |
| `HBM_INFO(view)` | text for the trace's information window |

`profile::ZoneSpan` is a zone and `profile::SectionSpan` is a section that start in one function and stop in another.

Rules:

- **Names are string literals.** Tracy keeps the pointer.
- **Arguments are not evaluated in a build without Tracy.** Keep them free of side effects, and never let a mark be the only use of a variable. In a build without Tracy, that gives an unused-variable warning, which is an error.
- **Put a zone where there is work, not in an inner loop.** The cost is below. In the core, a zone belongs to a command,
  a level, a parse. A per-tick zone is there only because it measured as cheap.
- **A mark never decides anything.** The core's state is integers, and a mark must not change it.

## Why it is built this way

- **CMake selects the header, not the preprocessor.** `libs/core/variants/profile-on` and `profile-off` each hold a
  `heart_boom_maths/profile.hpp`. CMake puts one on the include path, as it does for the platform directories. So no source asks which one it has, and the project's rule of no `#if` is kept. In the empty variant every macro becomes nothing, and its arguments are not evaluated. The app layer's `src/profiling/tracy` and `src/profiling/null` work the same way.
- **Built in and dormant, not a second build.** This is the only way to look at a problem on a person's machine. You can turn the profiler on in the released build, with no new build, and nothing runs until then. The price is the client library in
  the package and a flag test at each mark.
- **Loopback only.** A profiler that a shipped binary can be made to open must not be reachable from the network.
- **The core can include Tracy through one header.** It cannot read a clock or hold state, but a mark needs neither. The one
  piece of state in the header is the flag that says whether the profiler started, which no rule reads.
- **Tracy's crash handler is off** in the overlay's feature set. On Windows it replaces the unhandled-exception filter when a viewer connects, and does not call the filter that it replaced.
- **WebAssembly, Android and iOS cannot host a listener usefully** (a page cannot open one, a phone app must not), so they
  have none. The configure refuses it.

## Licence

Tracy is BSD-3-Clause. A build that has it also contains its library (`TracyClient.dll` beside the program on Windows). So its licence text is in the notices of the About screen and in `THIRD-PARTY-NOTICES.txt`.
