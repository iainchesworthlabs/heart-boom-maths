# Decisions, gaps and risks

## Accepted on 14 Nov 2026

Iain accepted all twelve proposals from the Implementation Plan. The PRD and the plan already reflect them.

| # | Item | Decided | Where it lands |
|---|---|---|---|
| 1 | Time added per right answer | Capped at the level time | Core scoring, M0 |
| 2 | Multiplier model | The run resets to 0 on a wrong answer and the step drops by one. A run of 3 sets the step to at least ×2, a run of 6 sets ×3 | Core scoring, M0 |
| 3 | QUIT on the pause screen | Ends the run as a game over. The score can enter the top 10 and coins stay | Pause screen, M0 |
| 4 | Minimum operand | 1 in the generator (the PRD range for intermediates and answers is 0 to the largest number) | Generator, M0 |
| 5 | Endless number range | The largest number stays at 1,000 | Generator, M0 |
| 6 | Game Center switch | In Settings on Apple devices only, off by default, behind the parental gate (board CP14) | Settings, services |
| 7 | Saved run | Save an interrupted run. CONTINUE resumes it once (boards CP18 and CP16) | Persistence, Title, Pause |
| 8 | Phone orientation | Portrait only | App layer |
| 9 | Desktop focus loss | Pause the run | Lifecycle |
| 10 | Distribution | `.dmg` (signed and notarised), zip and AppImage on GitHub Releases, and a static host for the web build | M7 |
| 11 | Repository | `iainchesworthlabs/heart-boom-maths` | M0 |
| 12 | Parental gate form | A number written in words, typed back (board CP17) | M4 |

## Confirmed at hand-over (14 Nov 2026)

| Item | Decided |
|---|---|
| Gaps G1 to G8 | All eight accepted as suggested below. M0 writes each into the PRD and pins it with a test |
| Repository layout | The organisation template's: `libs/core` for the rules and `apps/game` for the Qt and QML application, not the handover's five top-level folders |
| What is published | Neutral documentation is committed and published through GitHub Pages. The design spec, boards and handover notes stay local in `private/`, which Git ignores. The publishing part was replaced on 10 Dec 2026 (Hosting, below) |

## Approved differences from the design boards (15 Nov 2026)

The boards are the reference for every screen. After a side-by-side review of the built screens, the project owner approved these differences, so they are not defects:

| Screen | Difference | Decision |
|---|---|---|
| Game over | A HOME button beside TOP 10, which the board does not show | Keep. HOME returns to Title, as `game-architecture.md` says |
| About | A fourth row, "Source code", for the repository link | Keep |
| Play, last 10 seconds | The hint button stays on screen during the alert | Keep. A hint is allowed in the alert zone |
| Play, wrong answer | The dimmed tiles look khaki, where the board shows cream | Keep |
| All screens | The halftone dots are smaller than on the board | Keep |
| Title, Level clear, Win, Game over, Name entry, Pause | The star bursts are regular shapes, not the board's hand-drawn polygons | Keep |
| Win | Spacing inside the coin card | Keep |

Every other difference from a board is a defect, and we correct it. Examples are the width ratio of the gate and name-entry buttons, the height of the question digits and the layout of endless questions.

## Tracy in the core (15 Nov 2026)

The project owner permits Tracy in `libs/core`. The rule that the core includes only the C++ standard library has this one exception. The core uses Tracy only through `libs/core/include/heart_boom_maths/profile.hpp`. The macros of that header are empty unless profiling is built in. Tracy is a profiler and has no part in the rules: it does not change state, hashes or replays, and a test checks that.

Profiling is on in debug builds.

Desktop release builds (Windows, Linux, macOS) contain Tracy, but it is dormant, as the organisation standard permits. It listens on the loopback interface only, and collects nothing until a viewer connects. It starts only when a person asks for it at run time, with an environment variable or a command line option. So a person can profile a release without a new build.

The Android and WebAssembly builds are built without Tracy, so they have no profiler listener at all. The iOS build was the same until version 1.0.1 (see the next decision). Sanitizer, coverage and fuzz builds leave it off.

## Tracy in the iPhone and iPad app (24 Dec 2026)

The project owner decided that the App Store app contains Tracy from version 1.0.1, as Snake does. This replaces the rule of 15 November for iOS. The app has it dormant, and the only way to start it is a switch on the Developer page. That page is hidden, and the parental gate is in front of it.

Two things are different from Snake, because the app is Made for Kids:

- The profiler never starts by default, not even in a TestFlight build.
- The client does not announce itself on the network. Apple's [TN3179](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy) asks for a permission and an entitlement to send a broadcast, and for neither to accept a connection. So the app has no local network prompt. A person types the address that the page shows.

The privacy policy and the App Store text change with the release of 1.0.1, not before.

## Haptics (15 Nov 2026)

The project owner asked for a small quantity of touch feedback on phones, with a setting to turn it off. It occurs on a correct or a wrong answer and on some other actions. It is on by default. The Settings switch shows only where the device can make haptics. The save keeps it in the optional `haptics` field. An older save reads as on, and the schema version stays 1.

It is never the only cue: every haptic goes with a visual cue that already exists, and the game plays the same without it. It needs no permission and sends nothing anywhere (no `VIBRATE` on Android, no change to the privacy manifest). The feel (which beats, how long, how close together) is a first guess to be judged on a device. The events, the platform notes and the device checks are in `haptics.md`.

## After v1: players, sync and four stages (15 Nov 2026)

The project owner accepted a plan for the game after v1 and the twelve decisions below. The PRD is the owner's to edit and follows. Until it does, this table and `SPEC.md` are the record. Each stage's rules are written into `SPEC.md` when that stage starts.

Order of work:

1. The foundation: players, save version 2, the merge, iCloud sync.
2. Stage 2 (Dress up).
3. Stage 1 (It knows her).
4. Stage 3 (More maths).
5. Stage 4 (More ways to play).

| # | Part | Decided |
|---|---|---|
| 1 | Foundation | iCloud sync is permitted. A new rule replaces the rules about network calls, accounts, names and cloud sync. The new rule is: nothing leaves the family's own devices and iCloud account, and nothing reaches the developer. The switch is off by default, behind the parental gate |
| 2 | Foundation | Players and the top 10 sync. Settings switches and the saved run stay on each device |
| 3 | Foundation | Up to four players. Adding is free, removing is behind the gate. A top 10 entry takes the player's name |
| 4 | Stage 2 | The place where coins are spent is called DRESS UP. "No store" in `SPEC.md` becomes "nothing costs real money" |
| 5 | Stage 2 | Diamonds bring animal friends at set totals. There is no second price list |
| 6 | Stage 2 | One bonus question per level carries a diamond. A hint is allowed, and missing it costs nothing extra |
| 7 | Stage 2 | Costumes are vector redraws of the designer's drawings, not scans |
| 8 | Stage 1 | A game can start at any level that the player cleared before, and earns 300 points for each level skipped |
| 9 | Stage 1 | Look-again pictures of missed sums go on the level-clear and game-over cards, not into play. The clock rules do not change |
| 10 | Stage 3 | Worlds (Number Bonds, Times Tables, Sharing) are all open from the start, share coins, and each has its own top 10 |
| 11 | Stage 4 | Calm mode pays coins but has no points and no top 10 |
| 12 | Stage 4 | Two-player is for tablets and desktop. Most points in one level wins |

The mechanics of the party cat, the bonus animal and diamonds are new proposals: the PRD holds only their names.

Decision 1 is built (the cloud-sync branch). `COMPLIANCE.md` and the privacy policy are written. `ios.md` lists what Apple's documentation confirms and what it does not.

The owner must still do these items:

- The store forms and the App Privacy answers. Apple's definition of "collect" does not name iCloud, so the owner confirms the answer for data in the user's own iCloud.
- Turn on the iCloud capability for the App ID.
- The device tests.

### What moves into 1.0 (24 Dec 2026)

The project owner chose "Worlds and new modes" for 1.0:

- From the table above: the start level (8), look-again pictures (9), worlds (10) and Calm mode (11).
- New: Rush mode, one fuse with no fixed number of questions.
- After 1.0: Dress up, diamonds and animal friends (4 to 7), and two-player (12).

The game pays the points for skipped levels when the start level is complete, not at the start. If it paid them at the start, a game that starts at level 12 and stops at once enters the top 10 with 3,300 points. The owner accepted the feature set on 24 Dec 2026, with the level tables of the three new worlds and the rules of Rush. The review by the designer is still open.

Small choices made while building, which the designer can still review:

| Part | Built as |
|---|---|
| New game page | It has no board. It uses the existing components, and opens on the world, mode and level of the last game |
| PLAY AGAIN | Repeats the same world, mode and start level |
| Best score on the title | The best of all worlds. Each world keeps its own top 10 |
| Game Center | Only a normal game of Sums is sent, because the scores of the worlds do not compare |
| 1,000-coin win bonus | Paid once, for a normal game of Sums |
| Closed on a card | The run is saved when the app leaves the foreground on the level-clear card or the win screen, and CONTINUE opens that card (`user-journeys.md`, D1). The owner accepted this on 24 Dec 2026 |
| LOOK AGAIN | A button on the two cards that opens a page with at most three sums, because the cards have no room for the pictures |

### Gaps in the players rules (15 Nov 2026)

Small points the twelve decisions do not state. The owner accepted all eight answers on 15 Nov 2026.

| # | Gap | Decided |
|---|---|---|
| P1 | What does a player with no name show as? | PLAYER 1, PLAYER 2 and so on, by place in the list |
| P2 | Can a player be named without reaching the top 10? | Yes. The PLAYERS screen opens the name screen to name or rename a player at any time |
| P3 | What does NEW BEST! mean when players share one top 10? | The score beat the current player's own best. Every finished game counts towards it |
| P4 | A device has one saved run. What if another player plays? | The other player's run stays until the device has to save a run for the player now playing, which replaces it. Removing a player drops that player's run |
| P5 | When can the player be switched? | From the title only |
| P6 | Two devices each add players while apart, and the merge has more than four | All are kept. `max_players` limits adding only |
| P7 | A sync payload written by a later build | It is left alone and not merged, as a newer save file is |
| P8 | The PLAYERS screen and the title's player card have no board | Built from the existing components for the designer to review. A board follows |

### The questions felt too alike (15 Nov 2026)

The owner reported that the questions did not feel random. The generator had three causes. The owner decided to fix the dealing and the tiles, and to leave the small levels to stage 1.

| Cause | Detail | Decided |
|---|---|---|
| Small levels | Levels 1 and 2 have 10 and 15 possible sums, so every game opens with the same 25 | No change to the level table. Stage 1's start level lets a player skip them |
| Answer-first dealing | Larger levels selected the answer evenly and then split it, so sums with few splits came up far too often. On level 3, "1 + 1" was in about 4 games of 10, against 1 in 10 if every sum were equally likely | Every possible question of a kind has the same chance. The choice between kinds on a mixed level stays even |
| Tiles | The wrong tiles were mostly the answer ±1 and ±2, so the right answer was usually one of the middle values | The number of wrong tiles below the answer is selected evenly from what the range allows. So the answer's place in the order is not a clue |

The rules are in `SPEC.md`, Question generation. Every golden replay is regenerated with the change.

## Simplified Technical English (23 Dec 2026)

The project owner asked for all copy to follow the writing rules of ASD-STE100: the game, the App Store text, the website and these documents. [Writing style](writing-style.md) has the rules.

The words in the game changed. An older entry on this page can quote an old label:

| Old label | New label |
|---|---|
| WHO'S PLAYING | PLAYERS |
| KEEP GOING · ENDLESS | ENDLESS MODE |
| ASK A GROWN-UP | ASK AN ADULT |
| HURRY! 8 SECONDS LEFT! | BE FAST! 8 SECONDS! |
| NOT QUITE! IT'S 19 | THE ANSWER IS 19 |
| CLEAR! | COMPLETE! |
| BONUS WON BEFORE | BONUS PAID BEFORE |

The line "10 sums. 60 seconds. Beat the bomb!" did not change. It is the slogan of the game.

## Qt and GPL on the App Store (10 Dec 2026)

The game is GPL-3.0-or-later and links Qt statically. The project owner reports that they settled the question of its release on the App Store outside the repository, and that there is no problem. The question no longer stops the iOS release.

## App icon and store screenshots (10 Dec 2026)

The project owner selected the icon from three candidates: the smiling heart bomb on the game's yellow, drawn by `tools/icons/make_icons.py`. The App Store screenshots carry headline captions, whose words are in [the App Store listing](store/app-store.md).

## App Privacy label (10 Dec 2026)

The project owner filed the App Store privacy label as **Data Not Collected**. Apple says a developer does not declare data that Apple collects. The game sends one score, to Apple's Game Center only, and has no server of its own. The developer can see the top scores and nicknames in App Store Connect. Apple's page does not speak about that, so App Review can read it differently. The privacy policy says plainly that the developer can see them, and that Game Center is off by default and can be turned off.

## Earlier decisions (7 and 14 Nov)

- Alert is the last 10 s of the 60 and gives no extra time. Correct answers also add time during the alert.
- Coins survive the bomb. Wrong answers cost time with clear feedback.
- When the bomb pops the game is over, and a new game starts at level 1.
- There are 12 levels, then endless mode.
- Each level has four answer tiles, and a hint removes two wrong ones (one is the alternative to playtest).
- The look is Comic Pop.
- The name is Heart Boom Maths. The first name was Star Bomb. It changed because a product with the name Star Boom exists.
- The bomb is a pink heart (option A on the design canvas) and the explosion is a star burst.
- The game-over card shows a best score. A high score earns a typed name on a top 10 that stays on the device.
- Settings (sound, music) and About exist.
- Game Center is integrated on Apple devices, and we assume that this age rating permits it.
- The target age rating is the lowest in each store.
- Diamonds, characters and the bonus animal are parked. The ESP32-P4 handheld is v2.

## Kids Category and Game Center (10 Dec 2026)

The project owner made two release decisions.

| Item | Decided |
|---|---|
| Apple Kids Category | The app goes in it, age band 6 to 8. Apple does not let this be undone once the app is approved. The check against Apple's rules, and its weak points, are in [Compliance](COMPLIANCE.md#apple-kids-category) |
| Game Center | Ships in v1.0 with one leaderboard, **Best score**, `com.iainchesworthlabs.heartboommaths.leaderboard.highscore`: a whole number, highest first, the best score of each player. A workflow run by hand makes App Store Connect match the file in the repository ([iOS](ios.md#the-leaderboard)) |

The game is still described as for ages 5 to 12, which is wider than the band of 6 to 8. The App Store text gives no age range. The owner must decide about these places, which did not change:

- `SPEC.md`, `CLAUDE.md` and `README.md`.
- The privacy policy, and the landing page (`index.md`, `site/landing.md`, `mkdocs.yml`).
- The "Ages 5 to 12" line of the company site kit (`tools/docs/site-kit`), which comes from the company site's repository.
- The Google Play target age groups.

## Hosting (10 Dec 2026)

The project owner asked for a product site for the game, with the playable web version on it. The site has its own release, as the sites of the organisation's other apps do.

| Item | Decided |
|---|---|
| Address | `https://iainchesworthlabs.com/heart-boom-maths/`, with the privacy policy at `privacy/`, support at `support/` and the web version of the game at `app/`. `privacy/` and `support/` never move |
| Host | The company site (S3 and CloudFront, `icl-site`). GitHub Pages is no longer used |
| What is public | The landing, privacy and support pages. The developer documentation is read in the repository |
| When it changes | The branch `site` is what is live. A final release moves it. A change to the pages alone goes to it between releases after the owner approves it. The web game therefore stays at the last final release ([Continuous integration](ci.md#the-site)) |
| The web game's download | The module is stored gzipped and the page unpacks it, because CloudFront does not compress a file over 10 MB ([Browser build](web.md#size)) |

## App Store availability and release (16 Dec 2026)

The project owner decided, after a read-only look at App Store Connect:

| Item | Decided |
|---|---|
| Countries | All 175 stay, including South Korea, mainland China and Vietnam. App Store Connect can ask for a Korean rating classification number, a China ICP filing number or a Vietnam game licence before or after review. None is held. If Apple asks, the owner decides whether to supply it or to remove the country |
| Apple Silicon Macs | The iPhone and iPad app stays available on the Mac App Store |
| Release | Automatic after App Review approves it |
| Apple Vision Pro | Off, as the Kids Category needs (changed in App Store Connect the same day, at the owner's word) |
| Google Play | Parked (17 Dec 2026). v1.0 ships without Android and without a Play Console account. Nothing is filed, no money is spent, `SIGN_ANDROID_UPLOAD` stays unset, and the `android` job of `release.yml` stays off. The Play drafts, graphics and owner's list stay as they are for when the owner picks it up again. The Play target age groups and the "5 to 12" wording are not decided until then |

## Gaps found while writing this pack

These are small points the PRD and plan do not state. Settle each in M0 and write the answer into the PRD, then add a test. A suggested answer is given so work is not blocked.

| # | Gap | Suggested answer |
|---|---|---|
| G1 | Is the answer that completes a run of 3 or 6 scored at the new step or the old one? | New step. The flame badge grows and the flash plays on that same answer |
| G2 | Does the run (correct in a row) carry across levels? | Yes. It belongs to the game, and resets on a new game. The saved run already includes run and step |
| G3 | A wrong answer when time left is 3 s or less | Time clamps at 0 and the bomb pops at once. The wrong-answer feedback is skipped and the boom plays |
| G4 | What does FINISH on the win screen do? | Same as QUIT: the run ends, the score can enter the top 10 |
| G5 | In endless, how are the non-multi-term questions and the three- versus four-term questions split? | Even split inside each group. Record the numbers in `tuning.json` so they are not hidden in code |
| G6 | The plan's save table lacks a field for the Game Center switch | Add `game_center` (boolean, default false). Decision 6 needs it to persist |
| G7 | How many ticks does leftover time convert from? | Whole seconds left, rounded down, times 10 points |
| G8 | Does a hint change the streak? | No. A hint only costs coins and removes tiles |

The plan and canvas have two small drawing gaps. The navigation diagram has no Game over to Play edge, but the text covers PLAY AGAIN. The layers diagram does not list `LinkOpener` or the notices. Neither blocks the work.

## Open risks

| Risk | Response | Settled in |
|---|---|---|
| WebAssembly storage: the default file system is in memory, and the `QSettings` backend needs cookies and is limited to 5 MB | One `QSettings` key, proved in the web spike, with a small JavaScript storage bridge as the fallback | M2 |
| Cross-platform differences in the core | Integer-only state, the core's own PRNG, and the state hash compared on every platform in Tier 2 | M1, M3 |
| Game Center on a child account. Its behaviour, and how a child shows on global leaderboards, are not verified. No Apple text says that it suits the Kids Category | Switch off by default and behind the gate. If device tests are unsatisfactory or App Review objects, ship `NullScoreService` everywhere | M5, M7 |
| Screen-time signals: not yet confirmed that each limit moves the app out of the Active state | Device tests on child accounts. Add platform hooks if a case is missed | M5 |
| Audio: Qt Multimedia on the web is unconfirmed, and no sound assets exist yet | Web spike. Assets are original or licensed and are listed in the notices | M2, M4 |
| Parental gate form: Apple or Google can judge it too easy. Checked against Apple's rules on 10 Dec 2026: the form matches Apple's own example, but a child who reads number words can pass | A harder task if App Review objects. Google's rules are still to check | M7 |
| Store name: availability of "Heart Boom Maths" is unchecked, and an earlier name was taken | Search both stores and the trademark registers before reserving the name | Before M5 |
| Parental controls on Windows and Linux are not researched | Research and record. The pause path already covers the general case | M5 |
| Australian Children's Online Privacy Code: registration due by 10 Dec 2026 | Re-read the Code once registered and update the PRD | M7 |

## Spike questions

Web spike (M2): does a save written through `QSettings` survive a reload in Chrome, Safari and Firefox, and what happens with cookies blocked? Does Qt report a hidden tab as a state change? Does audio play after the first tap? How large is the release download, and how long does a mid-range phone take to show the first screen? It passes when the first three answers are yes with cookies allowed. Behaviour with storage blocked and a download size limit are decided from the results.

iOS spike (M2): does a release build with Qt linked statically run on a device? Can the Objective-C++ stub reach GameKit from the C++ layer with no sign-in sheet while the switch is off? Is GPL-3.0-or-later code with Qt acceptable on the App Store, according to written advice? It passes on yes to all three, and a no to the third changes the iOS plan.
