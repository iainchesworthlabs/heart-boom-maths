# Heart Boom Maths: architecture

Source: Implementation Plan v1, 14 Nov 2026, with all twelve decisions accepted. Where this file and `SPEC.md` disagree about a game rule, `SPEC.md` wins. This file owns how the rules are built.

v1 is one deterministic C++23 game core inside a Qt 6 and QML shell. The build order is spec, then core, then screens.

## Repository

```
heart-boom-maths
  libs/core/             game rules, standard library only (include, src, tests, data)
  apps/game/             Qt and QML application
    qml/                 screens
    src/                 view-models, GameController, tick driver
    src/services/        service interfaces and shared code (save, audio, scores, links)
    src/platform/<os>/   the per-OS implementations
    fonts/               Bangers and Lilita One with their licence texts
  docs/                  this documentation (not a code layer)
  private/               not committed: design spec and boards
```

The handover called these `libs/core`, `app/`, `platform/`, `tuning/` and `tests/`. The layers below keep those names. The core layer is `libs/core`. The platform layer is `apps/game/src/services` and `src/platform/<os>`. The app layer is the other parts of `apps/game`.

| Item | Choice |
|---|---|
| Repository | `iainchesworthlabs/heart-boom-maths` |
| Language | C++23 |
| UI | Qt 6 with QML |
| Build | CMake presets. vcpkg (the organisation's fork) for non-Qt dependencies. Qt installed with aqtinstall in CI |
| Licence | GPL-3.0-or-later (see the Qt and App Store risk in `DECISIONS.md`) |
| Branches | `develop` is the fast trunk. `main` carries releases only |
| CI | Staged tiers, actions pinned by commit SHA, ThreadSanitizer run required |
| Naming | PascalCase types, snake_case functions and locals, `m_PascalCase` members, UPPER_SNAKE constants, camelCase for names QML sees, Allman braces |

Fonts (Bangers and Lilita One, SIL OFL 1.1) are bundled in `apps/game/fonts/` with their licence text. Third-party licences and notices are collected into one generated file that About reads.

## Layers

Dependencies point down: the app layer uses the platform and core layers, the platform layer uses core types, and the core layer uses nothing.

1. `libs/core` includes only the C++ standard library. It has no Qt, file access, clock, threads or global state. The one exception is Tracy, through `heart_boom_maths/profile.hpp`. That header is empty unless the build has the profiler (see [Profiling](profiling.md)). Its only state is the flag that says if the profiler started, and no rule reads it.
2. The platform layer declares the service interfaces and implements them once per OS. It can use Qt and core types.
3. The app layer can use both. It is the only place that holds a real-time clock, a `QObject` or a QML type.
4. The tests in `libs/core/tests` link `libs/core` alone, so the whole rule set runs without Qt or a display.

CMake enforces rule 1, because the core target links no Qt target. CI fails if a core file includes a Qt header, or if a file other than `profile.hpp` includes a Tracy header. This keeps rules testable in milliseconds, makes replays repeat exactly, and lets the v2 ESP32-P4 handheld reuse `libs/core` unchanged.

## Game core

`GameSession` takes commands and returns events. It reads no clock and draws nothing, so one seed and one list of commands always produce the same run.

```cpp
class GameSession
{
public:
    GameSession(const Tuning& tuning, std::uint64_t seed);

    void start_game(int start_level = 1, PlayMode mode = PlayMode::CLASSIC, World world = World::SUMS);
    void tick();
    void answer(int tile_index);
    void use_hint();
    void pause();
    void resume();
    void quit();        // QUIT on the pause screen
    void next_level();  // leaves the level-clear card
    void keep_going();  // win screen: into level 13
    void finish();      // win screen: end the run
    void set_wallet(std::int64_t coins);   // from the save, before a game starts
    void set_won_once(bool won_once);      // from the save, before a game starts

    const SessionView& view() const;
    std::vector<Event> take_events();
    std::vector<std::int64_t> snapshot() const;
    bool restore(std::span<const std::int64_t> values);
    std::uint64_t state_hash() const;
};
```

Events: `level_started`, `question_shown`, `answer_correct`, `answer_wrong`, `hint_used`, `alert_entered`, `level_cleared`, `game_won`, `game_over`. Each event carries the numbers the screens and sounds need (points, coins, streak, seconds added), so the app never recomputes a rule. The app reads `view()` every frame for what to draw.

The session is in one of six states (idle, playing, paused, level clear, won, game over). It ignores a command that the state does not accept. Pause and resume work from the Playing state only. Clearing level 12 pays the 1,000-coin bonus once and waits in the won state, where `keep_going()` starts level 13, the first endless level. The win screen is an app-layer choice between ENDLESS MODE and FINISH (see `SPEC.md`, Ending a game).

### Time

The core counts integer ticks. The first build uses 20 ticks per second, set by one constant in `tuning.json`:

| Quantity | Seconds | Ticks |
|---|---|---|
| Level time | 60 | 1,200 |
| Alert zone | 10 | 200 |
| Right answer | +7 | +140 |
| Wrong answer | −3 | −60 |

The app layer owns the real clock. It turns elapsed time into whole ticks and calls `tick()` that many times. Pausing means it stops calling. After a stall such as a window drag, catch-up is limited to a few ticks per frame.

### Random numbers

The core has its own small generator and its own bounded-integer function. It must not use `std::uniform_int_distribution` or other standard distributions, because their results are different between standard libraries, and that breaks replays across platforms. The generator state is a few integers and is part of the saved run.

### State

All core state is integers: ticks, points, coins, run, step, counters. No floating point, so every platform produces the same state hash.

## Question generator

`level_spec(level)` returns the PRD level table row for levels 1 to 12. Endless levels use three small functions of k (level 13 is k = 1):

```cpp
constexpr int endless_level_seconds(int k)
{
    return std::max(60 - 2 * k, 30);
}

constexpr int endless_bonus_seconds(int k)
{
    return std::max(7 - (k - 1) / 3, 3);
}

constexpr int endless_multi_term_percent(int k)
{
    return std::min(40 + (k - 1) * 60 / 7, 100);
}
```

A test checks every row of the PRD endless table against these.

Dealing a question:

1. Pick the shape: from the level table for levels 1 to 12, and in endless by the multi-term percentage. Endless keeps level 12's range of 1,000.
2. Select the kind evenly from the level's kinds (endless keeps its own split). Then select one of that kind's questions with equal chance. So no question occurs more often than another.
   - One random index selects the question, with no retry loop. The questions of the kind are counted by result. For a − b, a + b − c and a + b + c − d, the result is the sum before the subtraction.
   - The index finds the result whose running count is more than the index. The remainder of the index selects the split of that result. For three parts, it selects from all splits, not first one part and then the other.
   - The counts are closed forms in 64-bit integers. The four-term kind at 1,000 has about 1.25 × 10¹¹ questions.
   - Operands are at least 1. Every running total stays between 0 and the level's largest number.
3. Make three wrong tiles from near misses of the answer: ±1, ±2, ±10 and a digit swap. They are different numbers in the range. First select the number of tiles below the answer (0 to 3). Each count that the range permits has equal chance. Then fill each side at random from its near misses. If a side has too few, add the nearest unused numbers. So the answer is the smallest, a middle or the largest tile with equal chance.
4. Place the four tiles with a Fisher-Yates shuffle on the session generator.
5. Avoid repeats within a level. When a level has 50 or fewer possible questions, list them all, shuffle and deal ten. Larger levels redraw on a repeat.

### Tuning

Every number lives in a `Tuning` struct in `libs/core`. `Tuning::defaults()` returns the release values. Developer builds can read an optional `tuning.json` in the app layer to override them, so playtests change numbers without a rebuild. A test pins `Tuning::defaults()` to `libs/core/tests/data/prd-tables.json`, so a change to either fails CI until the other follows. `libs/core/data/tuning.json` is the starting data.

## Persistence

One small JSON document per device. `libs/core` owns the schema. Platforms store and return the text, so every platform reads and writes the same file. The table below is version 1, which a build still reads and migrates. Version 2 follows it.

| Field | Holds | Written when |
|---|---|---|
| `version` | Schema number, starting at 1 | Every save |
| `coins` | The wallet | Level clear, game over, pause |
| `won_once` | Whether the 1,000-coin win bonus was paid | Level 12 cleared |
| `sound`, `music` | The two Settings switches | When changed |
| `game_center` | The Game Center switch (Apple only, default off) | When changed |
| `haptics` | The Haptics switch (default on, optional on reading: an older save reads as on) | When changed |
| `top10` | Up to 10 entries of name and score | After name entry |
| `run` | Saved run snapshot | On pause. Removed as soon as CONTINUE loads it, and when a game ends |

The plan's field table does not list `game_center`. The PRD and decision 6 require the switch to persist, so add it and note it in the schema. `haptics` is added the same way. It is an optional boolean that reads as its default when it is absent. A wrong type damages the save. The writer always writes it, and the version stays 1.

In version 1 the best score is the top entry of `top10`, so it is not stored twice.

### Version 2: players and a part that syncs

Version 2 (decided 15 Nov 2026, see `SPEC.md`, Players and Sync) splits the document in two. `device` stays on the device. `shared` is what a sync sends, and what `merge` joins.

```json
{
  "version": 2,
  "device": {
    "id": "9f1c2a7b3d4e5f60",
    "sound": true, "music": true, "haptics": true, "game_center": false, "cloud_sync": false,
    "current_player": "first",
    "next_seq": 3,
    "run": [1, 2, 3],
    "run_player": "first"
  },
  "shared": {
    "players": [
      {
        "id": "first", "name": "ROCKET", "name_rev": 1, "removed": false,
        "won_once": false, "best": 1640,
        "coins": [{ "device": "9f1c2a7b3d4e5f60", "earned": 80, "spent": 19 }]
      }
    ],
    "top10": [{ "name": "ROCKET", "score": 1640, "device": "9f1c2a7b3d4e5f60", "seq": 2 }]
  }
}
```

| Field | Holds |
|---|---|
| `device.id` | 16 lowercase hex digits, made once from the system's random source by the app (the core has none). Empty until then |
| `device.next_seq` | The next number this device gives a top 10 entry. With `device`, it makes an entry's identity, so a merge can drop duplicates. Adopting a merge keeps it past this device's own entries (see `adopt_shared`) |
| `device.run`, `device.run_player` | The saved run and the player who paused it. Both absent when there is none |
| `players[].id` | `first` for the player that every save starts with, so two devices' first players merge into one. `new_player_id` makes a later player's id of 16 hex digits. The first 4 are a creation counter: one more than the largest in the list, with removed players, to a maximum of `ffff`. The other 12 are random. The list stays in ascending id order, so a new player is last on the device that adds it. The random part breaks a tie between two devices that added players at the same time |
| `players[].name_rev` | Counts name changes. The higher one wins a merge. On a tie the name that sorts first wins |
| `players[].removed` | A removed player is kept as a mark, so a merge cannot bring the player back |
| `players[].coins` | One entry per device that earned or spent for this player. The wallet is the sum of `earned` less the sum of `spent`, never below 0 |
| `players[].best` | The player's best final score |
| `players[].worlds` | `best`, `cleared` and `rush_best` for `number_bonds`, `times_tables` and `sharing`. A world is left out while the player has no result in it. The values of Sums are the ones beside this field |
| `world_top10` | The top 10 of each world after Sums, by the same names. An empty list is left out |
| `players[].rush_best` | The player's best Rush score. Optional on reading, 0 when absent |
| `players[].cleared` | The highest campaign level that the player completed, 0 for none. Optional on reading: when absent it is 12 for a player with the win mark and 0 for any other |

A version 1 save migrates to one player, `first`, and keeps its run. Its coins become `earned` under the device, and its top 10 entries get numbers in rank order. A later field for a new feature is optional on reading, and takes its default when it is absent, as `haptics` did. So the version does not change for each one. In version 2 `game_center`, `haptics` and `cloud_sync` are optional on reading. `id`, `sound`, `music`, `current_player` and `next_seq` are required.

As built (`save_data.hpp`, `save_codec.hpp`):

- `SaveData` is `{version, device, shared}`. The default is a first run: one unnamed player, `first`, who is current, with `next_seq` 1. A file with no players at all is valid, and `ensure_current_player` adds one.
- A device that has no id yet writes the empty string as the `device` of its coin and top 10 entries. `assign_device_id` gives the id to those entries and to the device in one step. The app does this right after loading.
- `run` and `run_player` are two fields that go together: both set, or both absent.
- Format bounds, not game numbers: 64 players in the list (removed included), 64 coin entries per player, counters up to `MAX_SAVED_COUNTER` (2,147,483,647). `max_players` (4, in `tuning.json`) only stops `add_player`. A save with more active players is valid, because a merge can make one. The top 10 is checked for descending score only. Of equal scores the order is the merge's business.
- The migration moves values as they are, and the reader checks them. So a damaged version 1 file reports the same rule as before (`COINS_OUT_OF_RANGE`, `NAME_INVALID` and so on) and not `MIGRATION_FAILED`.
- `best` increases only when `record_score` puts an entry in the top 10. For one player, that is the old rule that best is the top entry. A game that does not qualify does not raise it yet. Stage work that wants best for every game calls `record_best`.
- `record_wallet` keeps both counters growing: a rise adds to this device's `earned`, a fall to its `spent`. If the sums are below zero after a merge, a rise also removes that difference, so the wallet reads the requested value.

`merge(a, b)` (`save_merge.hpp`) joins two `shared` parts by the table in `SPEC.md`. It is commutative, associative and idempotent, and property tests hold that. As built:

- The result is in canonical form (`canonical`): `first`, then the other players by id. Each player's coin entries by device. The top 10 by descending score, then `device`, then `seq`, cut to `top10_size`. `add_player` puts a new player at its canonical place.
- Two top 10 entries with one `device` and `seq` are one entry. If they are different (a damaged file), the merge keeps the higher score, then the name that sorts first. A name tie on `name_rev` goes to the name that sorts first.
- More than `max_players` active players is kept (P6). A result over `MAX_SAVED_PLAYERS`, or over `MAX_SAVED_COIN_ENTRIES` for one player, is a `MergeError`. The merge cuts nothing, because then the order of the merges changes the result.
- `serialise_shared` and `parse_shared` (`save_codec.hpp`) are the sync payload: `{"version": 2, "shared": {...}}`. Its `shared` is byte for byte the text that `serialise` writes in a save, and the same `validate` checks it. A payload of a later version reads as NEWER, and the game does not change it (P7). One below 2 is DAMAGED.
- `adopt_shared` puts a merged part in the local save and repairs the device part. If the current player is absent or removed, it calls `ensure_current_player`. If the player of the run is absent or removed, it drops `run` and `run_player`. No other device field changes. The sync layer decides when to push, pull and adopt.
- `adopt_shared` also makes `next_seq` larger than the largest `seq` of this device's own entries in the merged top 10. Without that, a device restored from an older backup uses a number again, and the merge drops its next score as a duplicate. A refusal does not change the save. One cause of a refusal is a `next_seq` above `MAX_SAVED_COUNTER`.

```cpp
class SaveStore
{
public:
    virtual ~SaveStore() = default;
    virtual std::optional<std::string> load() = 0;
    virtual bool store(std::string_view text) = 0;
};
```

Implementations: `FileSaveStore` (iOS, Android, desktop), `WebSaveStore` (browser), `MemorySaveStore` (tests).

Rules:

- Atomic writes: write a temporary file and rename it over the old one.
- A file that fails to parse is renamed to `save.json.bad` and the game starts on defaults. If it cannot be renamed, it is left alone and nothing is saved that session. It never crashes on a save.
- A file with a higher `version` than the build knows is left alone. The game runs on defaults for that session and does not overwrite it.
- Each schema step is one function from version n to n + 1 in `libs/core`, with a fixture file in `libs/core/tests/` for every old version.
- `libs/core` carries a small JSON reader and writer limited to objects, arrays, strings, integers and booleans. Round-trip and random-input tests cover it.
- Names and scores stay on the device unless an adult turns iCloud sync on. Then they go only to the family's own iCloud account.

### Browser storage

On WebAssembly, files written with `QFile` go to an in-memory file system by default, and it is possible that standard data folders do not exist. `QSettings` has a local-storage backend with a 5 MB limit. The save is a few kilobytes, so `WebSaveStore` keeps the whole text under one `QSettings` key. The M2 web spike confirmed this on the pinned Qt version. If the browser blocks storage, the game keeps its save in memory for the session. See [The browser build](web.md).

If a browser has a problem with this, the alternative is a small JavaScript storage bridge.

## App layer

QML screens driven by one view-model each. The QML is the same on every platform and the layout adapts to the window. One `GameController` owns the `GameSession`, the tick driver, the save data and the platform services. Screens bind to read-only properties of small view-models and send commands as method calls. The tick driver lives in the controller because the app layer is the only layer allowed a clock.

| Screen | Board | Shows |
|---|---|---|
| Title | CP1, CP18 | The player card (name, best score, coins), CONTINUE when the current player has a saved run |
| Play | CP2 to CP5, CP13 | Question, four tiles, timer, multiplier, streak, hint button |
| Level clear | CP6 | Points breakdown, coins earned, wallet |
| Win | CP8 | The 1,000-coin bonus, ENDLESS MODE (endless) or FINISH |
| Name entry | CP11 | Rank, score, name field, SAVE and SKIP |
| Top 10 | CP12 | Rank, name and score per entry |
| PLAYERS | none (P8) | The players with best score and coins, ADD PLAYER, NAME or RENAME, REMOVE behind the gate |
| Game over | CP7 | Score, level reached, coins, best score |
| Settings | CP14 | Sound and music switches, and a Haptics switch where the device can. A Game Center switch on Apple devices, and an iCloud sync switch on an Apple device with an iCloud account |
| About | CP15 | Build information, font licences, notices |
| Pause | CP16 | RESUME and QUIT |
| Parental gate | CP17 | A number in words that an adult types back. It comes before a link opens, Game Center or iCloud sync turns on, or the game removes a player |

Navigation: PLAY AGAIN on Game over starts level 1 directly, HOME returns to Title. Top 10, Settings, About and PLAYERS open from Title, and Top 10 also opens from Game over. Pause opens from Play.

- Two size classes: compact (phone portrait) and regular (tablets, desktop windows), matching CP9 and CP10. Phones are locked to portrait.
- Bangers and Lilita One ship as application resources and load with `FontLoader`, never from the network.
- Every button has an accessible name and role. Text keeps 4.5:1 contrast. No cue relies on colour alone. All sounds have a visual twin. Full screen-reader play of a timed game is out of scope for v1.

## Platform services

The platform layer holds everything that touches the operating system. Each service is an interface with a real implementation per platform and a null or in-memory one for tests. `GameController` receives the services at start-up. Screens never reach them directly.

| Service | Implementations | Notes |
|---|---|---|
| `SaveStore` | `FileSaveStore`, `WebSaveStore`, `MemorySaveStore` | See Persistence |
| `ScoreService` | `GameCenterScoreService` on iOS and iPadOS, `NullScoreService` elsewhere | Submits a finished score. The local top 10 does not depend on it |
| `AudioService` | `BackedAudioService` over Qt Multimedia, or over AVFoundation on iOS (`ClipAudioBackend`). `NullAudioService` for tests | Effects and music, with the two Settings switches |
| `HapticsService` | `BackedHapticsService` over a `HapticBackend` per platform (UIKit generators on iOS, `performHapticFeedback` on Android, `navigator.vibrate` in a browser). `NullHapticsService` on the desktop and for tests | Touch feedback for answers and presses, with its own Settings switch. See [Haptics](haptics.md) |
| `CloudStore` | The iCloud key-value store on iOS and iPadOS (`NSUbiquitousKeyValueStore`), `NullCloudStore` elsewhere | The family's own cloud copy of the shared save part, as one piece of text. Used only while the iCloud sync switch is on. See Cloud sync |
| `LinkOpener` | System browser | Reached only through the parental gate |
| `BuildInfo` | Generated at configure time | Version, build number, commit and Qt version |
| Notices | Generated at build time | Third-party licence texts for the About screen |

```cpp
class ScoreService
{
public:
    virtual ~ScoreService() = default;
    virtual bool available() const = 0;
    virtual void submit(std::int64_t score) = 0;
};

class AudioService
{
public:
    virtual ~AudioService() = default;
    virtual void play_effect(SoundId id) = 0;
    virtual void play_music(MusicId id) = 0;
    virtual void set_enabled(bool effects, bool music) = 0;
    virtual void suspend() = 0;
    virtual void resume() = 0;
};

class LinkOpener
{
public:
    virtual ~LinkOpener() = default;
    virtual void open(const std::string& url) = 0;
};
```

### Score service

The local top 10 is part of the save data and the core ranks it, so it works with the service absent. `GameController` calls `ScoreService::submit` once when a run ends, with the final score. The call returns nothing. A failure is logged and never shown to the child.

`GameCenterScoreService` holds the rules in plain C++ over a small `GameCenterBackend`. Only the GameKit calls are Objective-C++, compiled only for the iOS target (`src/platform/ios/`). Each platform directory returns its own service from `make_score_service()`. See [iOS, Game Center and iCloud sync](ios.md). It sends the score and nothing else, and never reads the player's alias, friends or avatar.

It stays idle until the Settings switch is on. The switch is off by default and sits behind the parental gate. The sign-in handler is installed only after the switch is turned on, so a default install never shows a Game Center sign-in sheet. If the player is not signed in, or Screen Time restricts Game Center, `submit` does nothing. Android uses `NullScoreService` in v1.

### Cloud sync

The family's own iCloud can keep the `shared` part of the save (the players and the top 10). Then all devices of one Apple Account have the same players and scores. The game has no account, sign-in or server of its own, and nothing goes to the developer. It is a Settings switch on Apple devices, off by default, behind the parental gate
(`SPEC.md`, Sync between a family's devices).

```cpp
class CloudStore
{
public:
    using ChangeHandler = std::function<void()>;
    virtual ~CloudStore() = default;
    virtual bool available() const = 0;
    virtual std::optional<std::string> read() = 0;
    virtual bool write(std::string_view text) = 0;
    virtual void set_change_handler(ChangeHandler handler) = 0;
};
```

The rules are plain C++ over that interface (`sync_with_cloud`, no Qt). They call the core's `serialise_shared`, `parse_shared`, `merge` and `adopt_shared`, so the app never calculates a merge. The controller decides when a sync can run and which signals the screens get. Only the Apple calls are Objective-C++ (`src/platform/ios/cloud_platform.mm`), and each
platform directory returns its own store from `make_cloud_store()`. A device with the switch off, or no store, never
reads, writes or listens to anything. [iOS, Game Center and iCloud sync](ios.md) has the store, the entitlement rule and
what is unconfirmed.

### Lifecycle and screen time

The app observes `QGuiApplication::applicationStateChanged`. When the state leaves Active, `GameController` calls `pause()`, stops the tick driver, suspends audio and haptics and writes the save. When the app is active again, a paused run opens the pause screen with RESUME and QUIT, and the tick driver stays stopped until RESUME.

The game has no code for screen-time settings. A Screen Time limit, Downtime, a Family Link lock or a Digital Wellbeing timer removes the app from the foreground. The game needs no other signal. Device tests confirm that each gives a state change in Qt.

Desktop windows pause when they lose focus. In the browser the same path runs from page visibility. Qt does not report a hidden tab, so the browser build listens for the page's `visibilitychange` and calls `on_application_state` itself (see [The browser build](web.md)).

### Audio

One table in the app layer maps core events to sounds, using the feedback table in `SPEC.md`. The core knows nothing about audio. Browsers block audio until the first tap, so on the web the first tap on Title starts the sound. Whether Qt Multimedia is enough on WebAssembly, and the audio format, are settled by the M2 spike.

The built service, its placeholder sounds and how to replace them are in [Audio](audio.md).

### Haptics

One table in the app layer (`event_haptics`) maps core events to haptics, one haptic per command. Button presses give a light tick through `GameController::tap()`. The core has no touch feedback.

The rules are plain C++ in `BackedHapticsService`, and each platform's `HapticBackend` only translates a beat. The rules are for the switch, the pause, the background, a minimum gap between beats, and the three beats of the win. The Settings switch is shown only where the device can make haptics. No platform needs a permission. The table of beats, the platform notes and the device checks are in [Haptics](haptics.md).

### Parental gate

This is one screen in the app layer. `GameController::requestLink(url)` opens the gate, and accepts only an https address. `submitGate(typed)` checks the number, and calls `LinkOpener::open` only when the number is correct.

The gate also protects the Developer page, the Game Center switch, the iCloud sync switch and removing a player. The only links v1 needs are the privacy policy and the source repository, both on About. The code has only one call that opens a URL, and a CI check fails if there is another.

The form is a number written in words that the adult types back. It is checked against the current Apple and Google rules for children's apps before release.

### Build information and notices

CMake makes `BuildInfo` from the project version and the CI environment. It holds the version, the build number from the CI run, the short commit hash and the Qt version. The Settings footer shows "Heart Boom Maths 1.0.0 (build 42)" and About shows the rest. Local builds show build 0 and "dev".

A CMake step puts all the licences into one notices file, which is a resource of the game. They are the licence file of each vcpkg dependency, the Qt notice and the OFL text for the two fonts. CI fails if a dependency has no licence file.

v1 ships no analytics, crash reporting or advertising code, and the app makes no network requests of its own. The release checklist includes a traffic capture on a device.

### As built (appcore)

Deviations from the sketches above, all small:

- `ScoreService` gets `set_enabled(bool)`, which the controller calls when the Game Center switch changes. So the controller always calls `submit` once, and the service stays idle while the switch is off. On a platform without a leaderboard, `available()` is false and the switch has no effect.
- `AudioService` gains `stop_effect(SoundId)` so the ticking can end when the timer leaves the alert zone, or the level stops running. `SoundId` and `MusicId` are in `services/audio_service.hpp`. `MusicId` is `NONE`, `MENU` and `PLAY` (a placeholder until music is selected).
- `AudioService` also gains `unlock()` (empty by default), called on the first tap so a browser lets sound start. The Qt Multimedia service is `BackedAudioService` over a thin `AudioBackend`. See [Audio](audio.md).
- `SaveStore` only loads and stores, so moving a damaged file aside is a second interface, `SaveQuarantine`, that `FileSaveStore` also implements. The controller moves a damaged file to `save.json.bad` before its first write, and writes nothing that session when the move fails. A newer file stays untouched because `SaveManager` refuses every save after it.
- The controller is built from `GameServices` (pointers) and `GameOptions` (tuning, session seed, gate seed source, build information). The clock is the `Clock` interface (`SteadyClock`, and `ManualClock` for tests), and `TickDriver` is plain C++ with integer arithmetic only.
- The gate asks for a three-digit number in English words (`parental_gate.hpp`). A wrong answer deals a new number. Only the two link purposes and the Game Center switch use it.

### As built (play screen)

- The screens are one static QML module, `HeartBoomMaths`, inside the `heart_boom_maths_app` library, so the program and the `ui` tests load the same QML. QML gets the controller as a typed `required property GameController game` on the main window. It is an initial property, not a context property, so `qmllint` and the QML compiler can check every binding. See `docs/ui-components.md`.
- The controller gets `ticksPerSecond`, `alertTicks` and `answered`. `alertTicks` is the alert zone, a different part of the fuse in endless levels. `answered` is the question at the time of the tap. The core deals the next question immediately. So the play screen draws `answered` for the second that `AnswerFeedback` holds a correct or wrong look. That never pauses or delays the core, and the screen ignores taps during the hold.
- `missedSums` holds the missed sums of the level on screen, at most three, as lists of parts with the answer in place. The controller fills it from the answer events. It is for the screen only: it is not saved and not hashed. `SumPicture` draws one sum.
- Navigation is in `AppShell.qml`. The play screen stays up after the last answer of a level or after the bomb until the hold ends.

### As built (title, settings, about and the gate)

- The controller gets `savedRun`, the level and whole seconds left of the saved run. It restores the snapshot into a scratch `GameSession` to read them, so only the core knows the layout of a snapshot.
- The controller gets `firstLevelQuestions` and `firstLevelSeconds`, the tagline's numbers from the tuning.
- The controller gets `gateUrl`, `gateDigits` and the command `gateMatches(typed)`. So the gate screen can turn OPEN on, and QML never gets the number.
- The two addresses About can open are written once in `apps/game/src/external_links.hpp` and reach QML as `privacyPolicyUrl` and `repositoryUrl`. Both go to `requestLink`. Nothing but `LinkOpener::open` opens one, and it runs only after the gate is passed.
- The gate takes digits from the on-screen keypad or a keyboard. Three digits that are not the number are immediately a wrong answer, with or without Return. The screen says so in words with a mark, and the controller deals a new number. Return on fewer digits does nothing.
- Settings, About and Top 10 are pages stacked over the screen the game state calls for (see `docs/ui-components.md`). Any change of state clears the stack.
### As built (result and score screens)

- `levelClear` carries more than the core's LEVEL_CLEARED event. The controller adds the answer points, answer coins and streak coins of the level from the answer events. It also gives `levelPoints`, `levelCoins`, `timeBonusPerSecond`, `nextUp` and `complete`. The words of `nextUp` come from `level_text.hpp` and the tuning table.
- The session snapshot does not hold those sums. So a level that CONTINUE brings back reports `complete` false, and the card does not show its sums. The same rule applies to `coinsEarned` of a resumed game (`coinsEarnedKnown`).
- `winBonus` is the coins of the last GAME_WON event (0 when the bonus was paid before). `campaignLevels` and `top10Size` come from the tuning. The command `canSaveName(typed)` says if the name has a letter. The core accepts a name of spaces only. The screen does not offer SAVE for one.
- SKIP also clears `newBest`, because a skipped score is not in the list.
- HOME on the game-over card is a shell overlay, not a core state (see `ui-components.md`).

### As built (journeys and lifecycle)

- [User journeys](user-journeys.md) has the screens, every way between them, the saved data at each step and the effect of an interruption. The open decisions for the owner are at its top.
- `continueGame()` first restores a saved run on a scratch session. It resumes the run only when it is a running or paused level, a level-clear card or a win. A finished game counts as a run that the game cannot restore. That run is spent, and the controller emits `continueFailed`.
- `on_application_state(false)` also closes the parental gate. `AnswerFeedback` ends its hold on any game over that is not the bomb.
- `AppShell.qml` handles the back key (a `Back` shortcut) for the screens that have no back button. `ScreenFrame` handles it for the pages and the gate. About is a focus scope, so the key goes to its frame or its text viewer.

### As built (players)

- Core: `set_current_player` (the last of the player helpers in `save_data.hpp`) makes an active player current and refuses a missing or removed one. `GameSession::set_wallet` and `set_won_once` are also accepted in the PAUSED state, so a restored run can take the player's wallet as it is now. The snapshot layout and the golden replays did not change.
- The controller gives `players` (id, name, displayName, named, best, coins, current), `playerName`, `playerId` and `maxPlayers` (from the tuning). It also gives `canChangePlayers`, `canAddPlayer`, `canRemovePlayer` and `gatePlayerName`. Its commands are `selectPlayer`, `addPlayer`, `renamePlayer` and `requestRemovePlayer`, and its signals are `playersChanged` and `scoreSavedAtOnce`. A player with no name shows as PLAYER and its place among the active players (P1). The controller builds that text, the core has no such rule.
- `canChangePlayers` is true only in the Idle and GameOver states, and not while the name screen of the last game shows. A switch, add or remove is refused otherwise (P5). `renamePlayer` works in any state. Adding retries a few times when the id source repeats itself. It is also refused when the list (removed players included) is full.
- A switch first calls `persist()`, so the wallet goes to the old player. Then it changes the current player and gives the session the new player's wallet and win-bonus mark. It signals the properties of the player (wallet, best, saved run). Removing the current player does the same for the first player left. The gate has a fourth purpose, `RemovePlayer`, which uses the existing challenge, retry and cancel rules. The gate closes when the app leaves the foreground, so nothing is removed then.
- The saved run (P4): `hasSavedRun`, `savedRun` and `continueGame()` need `device.run_player` to be the current player. A new game and a resume drop the run only when it is the current player's. A pause saves a run for the current player and replaces whoever's it was. A game over spends the player's own run. Removing a player drops that player's run. A run whose player is not active when the save loads is dropped. `continueGame()` gives the session the player's wallet and mark after the restore.
- The top 10 (SPEC, Leaderboard): a finished game can earn a place for a player with a name. Then `finish_game` saves it with that name, `scoreSavedAtOnce` follows `gameOver`, and no name screen shows. For a player with no name `saveName` names the player (`rename_player`) and saves the entry in one step, and SKIP drops the entry. Names are trimmed of spaces at both ends.
- Best and NEW BEST! (P3): every finished game calls `record_best` for the current player. `newBest` is true when the score is above 0 and above that player's best from before the game. SKIP does not clear it, because the best counts with or without the entry.
- Screens: the title's player card, `PlayersScreen` and `NameEntryScreen` in player mode (`docs/ui-components.md`). Journeys in [User journeys](user-journeys.md), journey 6.

### As built (sync)

- `GameServices::cloud` is optional. None is a `NullCloudStore`. `main.cpp` makes the store from `make_cloud_store()` (a smoke test run gets the null one) and it outlives the controller, whose destructor removes the change handler.
- The controller reads `cloudSyncEnabled` and `cloudSyncAvailable` (both notify with `settingsChanged`) and has `requestCloudSync(bool)`. `cloudSyncAvailable` asks the store, which reads no key. The controller reads it again when the app becomes active, because a person can sign in or out in that time.
- `cloudSyncEnabled` is the switch. It is false while sync cannot run: no account, no store, or a save from a newer build, which is never written. The save keeps the person's setting when iCloud is not available, and sync resumes when it comes back.
- To turn sync on, the controller opens the gate for the purpose `CloudSync`. The prompt is "To turn on iCloud sync, type this number:" and the button is TURN ON. `device.cloud_sync` is set only when the gate is passed. The switch goes off immediately and calls `set_change_handler({})`. The copy in iCloud does not change. With the switch off, the controller makes no `read`, `write` or handler call. Its one call is `available()`, which reads no key.
- A sync runs only while the switch is on, the store is available and `can_take_synced_wallet()` is true. That is when the core is idle or paused, or the game is over with no name to enter. These are the states that `GameSession::set_wallet` accepts.
- The triggers are the switch, the constructor (start-up after the save loads), `on_application_state(true)`, the store's change handler, and `persist()`. The save that ends a game is different. It runs the sync as its last step, so the rank on the screens is the rank in the list.
- A trigger at a different time leaves a sync owed (`m_CloudOwed`). The next trigger at a permitted time runs it. `skipName()` is one, because the title can then take a sync.
- A sync first records the session's wallet in the player (`record_session_in_save`), then runs `sync_with_cloud`. If the local data changed, the session takes the current player's wallet and win mark again (`take_current_player_into_session`). Then the controller writes the save and emits `walletChanged`, `topScoresChanged`, `savedRunChanged` and `playersChanged`.
- `record_wallet` records a decrease of the session's wallet as spent coins. So after a merge changes a wallet, the session must take it before the next save. The test is "Coins earned on another device are never booked as spent here".
- When the current player was removed on another device, `adopt_shared` makes another player current and drops the run of the removed one. A paused game on screen then continues under the new current player's wallet. If a merge leaves nobody active, it makes one player and sends that player too. The id comes from the controller's id source. So the devices do not each make their own.
- A refused sync, a payload of a later build and a write the store did not take are logged and never shown to the child. A payload that cannot be read is replaced and never damages the local save.
- Screens: the `cloudSyncRow` of `SettingsScreen` (`docs/ui-components.md`) and journey 7 in [User journeys](user-journeys.md).

## Tests

Nearly all behaviour lives in `libs/core`, so nearly all tests run there, without Qt, a window or a clock.

| Test | Covers | Runs |
|---|---|---|
| Core unit | Scoring, timer, levels, generator, PRNG, save serialisation | Tier 1 |
| Tuning | `Tuning::defaults()` equals the PRD tables | Tier 1 |
| Golden replay | Whole runs from a seed and a command list | Tier 1 on Linux. Tier 2 compares results on macOS, Windows and WebAssembly under Node |
| Property | Generator and session invariants over many seeds | Tier 1 with a fixed seed count. Tier 3 with many more |
| Sanitizers | ASan and UBSan on all tests, TSan on the app-layer tests | Tier 2 |
| Persistence | Round trip, migrations, damaged and newer files, each real store on its own OS | Tier 1 for the logic. Tier 2 for the stores |
| App layer | Each screen and view-model loads with no QML warnings, at both size classes | Tier 2, offscreen |
| Browser | Scripted run in the WebAssembly build, reload, save restored | Tier 3 |
| Device | The release checklist in `COMPLIANCE.md` and playtests | By hand before each release |

The test framework is selected in M0 and pinned in vcpkg. A coverage report for `libs/core` is published with each pull request. The threshold is set after the core exists.

### Golden replays

A replay is a seed, a tuning name and a list of commands with the tick each arrives on. The test plays it through a `GameSession` and compares the events and the final state hash with the stored expectation. The hash is a 64-bit FNV-1a over the serialised session, defined in `libs/core`.

```json
{
  "format": 1,
  "seed": 20261114,
  "tuning": "defaults",
  "commands": [
    { "tick": 0, "do": "start_game" },
    { "tick": 38, "do": "answer", "tile": 2 },
    { "tick": 91, "do": "pause" },
    { "tick": 91, "do": "resume" }
  ],
  "expect": { "events_hash": "<hash>", "final_hash": "<hash>", "score": 0 }
}
```

A command's `tick` is the number of `tick()` calls made before it, and the runner makes them between commands. A `start_game` can have a `level`, the start level, when it is not 1. It can have a `mode`, `calm` or `rush`, when it is not the normal game, and a `world` when it is not Sums. The optional fields are:

- `wallet` and `won_once`: the first save values.
- `end_tick`: the ticks continue to this number after the last command, so a run can end with the boom.
- `note` and `recipe`: for readers, and for the harness, which writes a file again from its recipe.

Hashes are 16 lowercase hex digits. The code is `replay.hpp` in `libs/core`.

The set covers a perfect level, a level with wrong answers and hints, and a time-out in the alert zone. It also covers the 12-level win and endless mode to level 20. A deliberate rule or tuning change regenerates the affected replays in the same commit, and the diff is reviewed. A replay that changes without a deliberate rule change is a bug.

### Property tests

Over many seeds and every level, including endless:

- Each question has exactly one correct tile, and the four tile values are distinct.
- The shown expression evaluates to the correct tile, and operands stay inside the level's range.
- No question repeats within a level, and levels 1 and 2 deal each of their 10 and 15 possibilities once before any repeat.
- Time left is never negative, never exceeds the cap, and the bomb pops when it reaches zero.
- Points and level counters never decrease, the wallet never goes negative, and a hint is refused when the wallet holds fewer than 2 coins.
- A random sequence of commands, including pause and resume at any tick and commands after game over, never crashes and never breaks the rules above.

There are no pixel comparisons in v1. Each milestone with screens is checked by hand against the boards in `private/design/boards/` (kept out of the public repository). Sound and feel are judged in playtests.

## Build, CI and release

Every target builds from one CMake project through presets. [Building](building.md) lists them. One versions file pins the Qt version and its Emscripten version. Both aqtinstall and vcpkg read that file. So a local build and a CI build use the same toolchain. GitHub Actions are pinned by commit SHA.

### CI tiers

| Tier | Runs on | Jobs |
|---|---|---|
| 1 | Every push | One Linux job: format check, and core build with no Qt on the include path. Core, tuning, replay, persistence and property tests with a fixed seed count |
| 2 | Every pull request | Desktop matrix on Linux (GCC and Clang), macOS and Windows (MSVC) with the full app. Replay hash comparison across platforms, file store tests and offscreen app tests. A Linux ASan and UBSan job and a TSan job. A WebAssembly build with the replays run under Node. Unsigned Android and iOS builds to catch breakage |
| 3 | Nightly on `develop`, and on a release tag | Long property runs, the browser test, and signed release builds of every platform |

`develop` is the fast trunk. `main` receives a merge at each release, and a version tag on `main` starts the release build. Pull requests from forks get no secrets. Signing keys are available only to the tag build.

### Release per platform

| Platform | Build host | Output | Distribution |
|---|---|---|---|
| iPhone and iPad | macOS runner with Xcode, Qt for iOS linked statically | Signed `.ipa` | TestFlight, then App Store |
| Android | Linux runner with the NDK, `arm64-v8a` and `x86_64` | Signed `.aab` | Play internal testing, then Google Play |
| Browser | Linux runner with Emscripten, single-threaded Qt build | Static `.html`, `.js` and gzipped `.wasm` files | The project's site, `/heart-boom-maths/app/` (`web.md`) |
| macOS | macOS runner | Signed and notarised `.dmg` | GitHub Release |
| Windows | Windows runner with MSVC and `windeployqt` | Zip archive | GitHub Release |
| Linux | Linux runner | AppImage | GitHub Release |

The browser build is single-threaded because a multi-threaded WebAssembly build needs cross-origin isolation headers from the host, and the core runs on one thread anyway. A Windows installer and code signing, Flatpak, and desktop store listings are for later.

The version is the CMake project version, for example 1.0.0. The build number is the CI run number, and it feeds the iOS build number and the Android version code, which only ever go up.

For v1, a person completes the store listings by hand. For Apple, that is the age rating questions and the App Privacy answers. For Google Play, it is the target-age declaration and the data safety form. Both need the privacy policy address and screenshots from the app.
