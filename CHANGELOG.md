# Changelog

All notable changes are listed here. Each release section is assembled from the
fragments in `changelog.d/`.

## [1.0.0] - 2026-12-24

### Added

- **The About screen shows the support address.** An adult can read support@iainchesworthlabs.com there without the parental gate. It is text, not a link.

- **Android.** The game builds for Android phones and tablets (`arm64-v8a`, Android 9 and later) as an APK and an AAB, with the `android-arm64-release` and `android-arm64-debug` presets. The package asks for no permission at all, keeps its save out of Google's cloud backup, and is locked to portrait on phones. A separate, optional check (`android-build.yml`) builds both presets and fails if a package asks for any permission or a release is debuggable.

- **The app layer is built, without screens.** `GameController` turns real time into whole ticks and pauses and saves when the app leaves the foreground. It plays the sounds and saves the wallet, settings, top 10 and paused run. A parental gate (a number in words, typed back) protects every link and the Game Center switch. The game keeps a damaged save as `save.json.bad` and never overwrites a newer file. About shows the build number, commit, Qt version and all licences.

- **The game makes sound.** Each effect (chime, buzz, rising tone, ticking, pop, fanfare, whoosh) and two music beds play through Qt Multimedia. They obey the two Settings switches and stop when the app leaves the foreground. In a browser they start on the first tap. The sound files are placeholders that a script makes. A machine with no sound device stays silent.

- **The rules of two new modes, Calm and Rush.** Calm has no timer and no score, and pays the same coins for each answer. Rush is one 60 second fuse at one level, with as many sums as possible, and each player keeps a best Rush score. PLAY AGAIN starts the same mode at the same level. A saved run from an earlier test build cannot be continued. The golden replays are regenerated with the same scores, and each new mode has one.

- **A family's devices can share players and the top 10 with iCloud.** On an iPhone or iPad, an adult can turn on iCloud sync in Settings, behind the parental gate. Then the players and the top 10 stay the same on all devices of one Apple Account. The game adds the coins from two devices together. It is off by default. The game has no account or server of its own, and nothing goes to the developer.

- **A game closed on a card is kept.** If the app is closed while the level-clear card or the win screen shows, CONTINUE opens the same card with the score and the wallet.

- **The core has a random generator, a state hash and a question generator interface.** These are the shared pieces the game session, the question generator and the save logic are built against.

- **Tuning data is built into the core.** The release values of the game and the endless-mode ramp now come from `libs/core/data/tuning.json`, and a test keeps them equal to the PRD tables.

- **A Game Center leaderboard, Best score, on iPhone and iPad.** Game Center is off by default, behind the parental gate. When it is on, a finished game sends its score to the leaderboard `com.iainchesworthlabs.heartboommaths.leaderboard.highscore`. A manual workflow creates the leaderboard in App Store Connect from a file in the repository.

- **The game documentation and data are in the repository.** The docs have the rules, architecture, decisions, milestones and compliance notes. `libs/core` and `apps/game` have the release tuning values, the PRD tables and the Bangers and Lilita One fonts.

- **The game has haptics on phones.** There is a light tick for a button and a different beat for a correct answer, a wrong answer and a streak step. The alert, a completed level, the win and the bomb also have their own beats. They are never the only cue, and they stop on a pause or when the app leaves the foreground. A Haptics switch is in Settings, on by default. It shows only where the device can make haptics.

- **The game stays inside the iPhone's safe area, and the iOS app has Apple's privacy manifest.** The screens stay inside the cut-out, rounded corners and home indicator of a phone, and the system bars on Android. The page continues under them. The iOS bundle declares that the game tracks nothing and collects nothing. It also lists the system APIs that the game uses, as Apple's upload check requires.

- **The game builds for iPhone and iPad, with an optional Game Center score.** The `ios-game-release` preset links the game with the static Qt for iOS, and a macOS workflow compiles it and checks the bundle. On Apple devices, a Settings switch turns on Game Center. It is off by default, behind the parental gate. The game sends only the score of a finished game, and nothing else about the player.

- **iPhone and iPad have sound.** An AVFoundation backend plays the same effects and music beds as the other platforms, because Qt Multimedia cannot link into the static iOS build. The game follows the silent switch and does not stop the player's own music. It continues correctly after a phone call or Siri. The iOS bundle check now also requires AVFoundation and every sound file.

- **The game shows missed sums again.** After a level or a game with a wrong answer, a LOOK AGAIN button opens a page. The page shows the last three missed sums, each with its answer and a picture. Add and subtract sums have bars. Times Tables and Sharing sums have rows of dots.

- **A family can share the game, with a player each.** The title shows the current player, and a tap on it opens PLAYERS. That screen adds, names, selects and removes up to four players, and the parental gate protects the removal. Each player has their own coins, win bonus and best score, and only the owner of a saved game sees CONTINUE. The game asks a player for a name once, and then saves each top 10 score with that name. NEW BEST! now means a better score than that player's own best.

- **You can profile the game, also in a release.** The Windows, Linux and macOS builds contain Tracy, which does nothing until you start the game with `--profile` or `HBM_PROFILE=1`. Then it listens on the loopback interface only. The web, Android, iOS, sanitizer and coverage builds have no Tracy. `--profile-run <seconds>` plays scripted games and writes the frame statistics of each screen. `docs/profiling.md` has the details and the first results.

- **Project created from the ICL C++ template.** The repository starts with the shared build, test, CI and release setup for an app and game on iOS, Android, WebAssembly and desktop.

- **The project skeleton replaces the template's sample code.** `apps/game` is a Qt 6 Quick stub that builds when there is a Qt kit. The sample code is removed, and there is a new `wasm-release` preset. CI checks that `libs/core` includes only the standard library. It also checks that the game opens a URL in one place at most.

- **The question generator deals real questions.** Levels 1 to 12 follow the campaign table and endless levels mix shapes by the multi-term share. Every question is built from its result backwards, has four distinct near-miss tiles, and does not repeat within a level. A saved run restores the repeat-avoidance state exactly.

- **You can replay whole games, play them in a terminal and check them by hash.** The core reads a replay file (a seed and commands with their ticks) and runs it through the game session. It compares the events hash, the final state hash and the score. A text harness plays a full game from a seed, a script or a policy, and records replays. The repository has five golden replays, and property tests run the question generator at every level.

- **The core can read and write the save file.** It has a small JSON reader and writer for integers, with hard limits, and the save schema with validation and migrations. It also has the top 10 rank rules and a store interface. The save manager never overwrites a newer file, or a damaged file that it cannot move.

- **The game session is built.** `GameSession` plays all the rules in integers: the timer, the alert zone, scores, the multiplier, coins, hints and the end of a level. It also has the level 12 win and its single bonus, endless levels and game over. A snapshot and restore refuses bad data.

- **Heart Boom Maths has a website, with the game in it.** The site is `https://iainchesworthlabs.com/heart-boom-maths/`. It has the privacy policy, a support page and the web version of the game. The game's download is now compressed, about 9 MB in place of 27 MB. The Privacy policy button on the About screen opens the new address.

- **A new game can start at a level that the player completed before.** Each skipped level earns 300 points when the start level is complete, and the level-complete card shows them. The save keeps the highest completed level of each player, and iCloud sync keeps the larger. A saved run from an earlier test build cannot continue. Every golden replay is regenerated, with the same scores.

- **A second tap immediately after a level starts does not answer a question.** The game ignores answer taps for 0.3 seconds after PLAY AGAIN, NEXT LEVEL, ENDLESS MODE or RESUME. Those buttons are at the position of the tiles of the next screen. The time is a named constant, so it is easy to change after a test on a device.

- **The play screen and the design system.** The QML design system has the theme, button, card, badge, coin wallet, star burst, halftone page and heart bomb. The play screen shows the question, four tiles, the fuse bar, points, multiplier and hint button at phone, tablet and desktop sizes. It holds a correct or wrong answer on screen for a moment, and every colour has a shape or motion cue. There is a pause screen. You can play a game from the title to the game-over card.

- **The result and score screens.** Level complete shows the points, the new coins, the wallet and the next level. The win screen shows the 1,000-coin bonus only when it is paid. Game over shows BOOM! only when the bomb went off. A score that earns a place opens the name screen, with a hardware keyboard or an on-screen keyboard. The Top 10 marks the new entry with a NEW tag and a colour.

- **The title, Settings, About and parental gate screens.** The title shows the best score, the coins and PLAY, or CONTINUE and NEW GAME for a saved run. Settings has switches for sound effects, music and Game Center, which say ON or OFF in words. About shows the version, the licences, the privacy policy link and the source code link. Every link and the Game Center switch ask an adult first to type a number that shows in words. A wrong number gives a new one.

- **The game runs in a browser.** The `wasm-release` preset builds a static site with the game as one WebAssembly module, and a policy that permits only its own files. The save stays in the page's storage after a reload, and a hidden tab pauses and saves the run. If the browser blocks storage, the game keeps its save for the session only. A workflow checks the site, its size and a start in Chrome. It also replays the golden games in Node, to show that the rules are the same as on Linux.

- **The rules of three new worlds: Number Bonds, Times Tables and Sharing.** Each has 12 levels and an endless mode, the three modes, its own completed levels, best scores and top 10. A saved run from an earlier test build cannot be continued. The golden replays are regenerated with the same scores.

- **A page to set up a game.** PLAY opens a page to select the world, the mode and the start level. The three new worlds are now in the app. The Top 10 has a button that shows the next world.

### Changed

- **The app has its icon.** The heart bomb, with its face and lit fuse on the yellow page, is the icon on iPhone, iPad, Android and the website.

- **The 7 has a crossbar, so it does not look like a 1.** The game uses two modified copies of its fonts (HBM Display and HBM Body), with new names as the font licence requires. The change applies to every number in the game.

- **All questions have an equal chance, and the correct tile is not always in the middle.** Before, a sum such as 1 + 1 occurred much more often than the others. The correct answer is now the smallest, a middle or the largest tile with equal chance. A saved run still restores, and every golden replay is new.

- **CI and the vendored CMake modules move to icl-common-infra v0.1.46.** The workflows and `cmake/icl` are pinned to the newest tag, with `tools/ci/repin.py`. From this tag the build jobs run the tests: up to v0.1.35 they compiled and skipped them.

- **The release workflow builds the game for TestFlight.** The iOS job now compiles, signs and checks the whole game, not the one-screen stub, and Apple validates it. A tag, or a manual run with `upload_testflight`, sends it to TestFlight. The build asks for the Game Center entitlement only when the provisioning profile has it. So a signed build is possible before the capability is on.

- **Heart Boom Maths goes in the App Store Kids Category, ages 6 to 8.** The store listing now says that the game is for children and describes the optional Game Center leaderboard. The privacy and support pages say who can see a score and where it is.

- **The words in the game are simpler.** The game uses short, plain labels, with one word for each thing. For example, the parental gate says ASK AN ADULT, and the list of players is PLAYERS. After a wrong answer, the game says THE ANSWER IS and the number.

- **The privacy policy is final**, and the home page and store text are written in Simplified Technical English.

- **The save file is now version 2.** It holds a list of players. One part of the data stays on the device, and a family's devices can later share the other part. The game reads an older save and keeps its coins, scores and paused run. The game plays as before.

- **The website has a new home page.** It uses 5 pictures to show how to play a level. It also shows example sums, gives information for parents and answers their questions.

- **The title shows the current player on one card.** The card replaces the BEST pill, the coin pill and the player chip. It has the player's name and a down chevron, and below them their best score and their coins. The whole card opens PLAYERS. The heart bomb and the items below it did not move.

- **The toolchain and libraries move to their latest versions.** Qt 6.12.1, CMake 4.5.1, Tracy 0.15.0 (a trace needs a 0.15 viewer) and Catch2 3.16.1.

- **Version 1.0.0.** The first release of Heart Boom Maths.

- **The store text, the website and the support page describe the worlds and the modes.** They include Look Again and the start level. The privacy policy lists the completed levels and the scores of each world. The App Store set has eight pictures, with the page NEW GAME, a sum of Times Tables and LOOK AGAIN.

### Fixed

- **The red alert frame and the streak flash go to the edge of the screen.** On a phone they stopped at the safe area, so the frame was inside the screen. They now cover the whole window. The frame is one thin line at the screen edge, so the status bar and the home indicator stay readable. On a screen with a home indicator its corners are round, and on a desktop window they are square.

- **Several screens match their boards more closely.** The parental gate, the name screen, the question digits and the top 10 have the sizes and positions of their boards. An endless level puts its second line in the centre and keeps room below the fuse for the added time. The alert fits a tablet and a short phone, and no items overlap. About scrolls with a visible bar when a window is too short for it.

- **The question counter does not go down when the bomb pops.** When the time ran out, the counter at the top of the play screen went back by one. For example, it went from 8 / 10 to 7 / 10. It now stays on the question that was on screen.

- **The game does not overwrite a damaged save that it cannot move.** Before, if the move to `save.json.bad` failed, the next save replaced the file. It now runs on defaults for that session and saves nothing, as it does for a save from a newer version.

- **There is no black flash between screens on a phone, and the page fills the iPhone's screen.** The halftone dots are now a small repeated picture, so the yellow page is there from the first frame. The iOS window now goes under the cut-out and the home indicator. The content stays inside the safe area.

- **An iOS build with iCloud sync passes its package check.** The check read the signed entitlement in a way that always came back empty.

- **The back key works on every screen, and the game handles more interruptions.** On Android, the back key pauses and resumes a game, leaves the Top 10 and About, and goes home after a game over. On the other cards it does nothing, and it does not close the app. The parental gate closes when the app leaves the foreground. The Top 10 button says NEW GAME while there is a saved game. A new page, User journeys, shows every screen and the saved data at each step.

- **The nightly checks and the performance run work again.** The static analysis findings are fixed. The sanitizer runs ignore one leak in the system's font library, and the performance tests do not need a display. The game does not change.

- **A new player always comes last on the PLAYERS screen.** A player's id now starts with a creation counter. So a new player does not change the number of a player with no name. If two devices each add a player before a sync, they still have the same order after it.

