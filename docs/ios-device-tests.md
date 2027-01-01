# iPhone and iPad test sheet

One page for the owner. It is [release checklist](release-checklist.md) section 2, in the order that is quickest to do on TestFlight, for the iOS devices only. Android, macOS, Windows, Linux and the browser come after these.

Use the newest processed TestFlight build (build 7 or later, it has the question-counter fix). Do the tests on an iPhone first and repeat the marked ones on an iPad. For each line write the date, the device, the build number and PASS or FAIL, and send the FAIL lines back. Nothing in the repository is ticked until a result is recorded.

Before you start, delete any older copy from the device, then install the build. The iPhone must have a child Apple Account in Family Sharing, with Screen Time on. Game Center is off on a fresh install.

## A. Fresh install, Game Center off (iPhone, iPad)

- [ ] **A1** The first start shows no sign-in sheet, no permission prompt and no banner from Game Center or iCloud.
- [ ] **A2** Traffic capture, with a Remote Virtual Interface on a Mac or with a router log. Start the game, play two levels, pause, go to the background and come back. Then finish a game, look at the top 10, and open Settings and About. The game makes no request of its own.
- [ ] **A3** The question counter on the boom screen counts 1 to 10 and never shows a wrong number (build 7 fix).

## B. Parental gate and links (iPhone, iPad)

- [ ] **B1** About, every link: the gate comes first. A wrong answer deals a new number and opens nothing. A right answer opens the link.
- [ ] **B2** Settings, the Game Center switch: it cannot be turned on without the gate. It can be turned off without it.
- [ ] **B3** No other control opens a web address.
- [ ] **B4** Is the gate hard enough for a child who reads well? Write what you saw. This is the owner's decision (see [Decisions](DECISIONS.md)).

## C. Screen Time (iPhone, child account)

- [ ] **C1** Set an app limit of 1 minute for the game, play until it runs out. The game pauses and saves. Ask for more time, or approve it: it resumes to the pause screen, the clock stays stopped until RESUME, and nothing is lost.
- [ ] **C2** The same with Downtime.
- [ ] **C3** The game shows no sign of the limit and has no ask-for-more-time button.

## D. Saved data (iPhone, iPad)

- [ ] **D1** Interrupt a game by the home gesture, the lock button, a phone call, and by killing the app. CONTINUE resumes it once, then it is gone.
- [ ] **D2** Coins, settings and the top 10 survive a restart. A name typed in the top 10 appears nowhere outside the game.
- [ ] **D3** Damaged save: in Files (On My iPhone, Heart Boom Maths) or with Xcode's Devices window, damage `save.json` (change a few characters), start the game. It starts on defaults without a crash, and the damaged file is now `save.json.bad`.
- [ ] **D4** Deleting the app removes the data.

## E. Game Center on (iPhone, iPad)

Needs the **Best score** leaderboard to exist in App Store Connect first (the owner and the assistant do that before this section).

- [ ] **E1** Settings, Game Center, pass the gate, turn it on. Neither GameKit's welcome banner nor its sign-in sheet leads out of the game without the gate. Tap the banner and note what happens.
- [ ] **E2** Play a game to the end. The score shows on the **Best score** leaderboard (Game Center app, or App Store Connect, Game Center, Leaderboards). This can take some minutes.
- [ ] **E3** With the switch off, play a game: nothing is sent (traffic capture as A2). With the switch on, the only extra traffic is Apple's.
- [ ] **E4** Child account, with Game Center multiplayer and friend requests blocked. Does the score still go? Write what happened.
- [ ] **E5** Start the game with the switch on and signed out of Game Center: what appears?
- [ ] **E6** How does a child's account appear on a global leaderboard? Write what you see (name shown, avatar).

## F. iCloud sync (two devices on one Apple Account, if you can)

- [ ] **F1** Sync is off by default. Turn it on behind the gate. On each device, add a player, earn coins, rename a player, remove a player and add top 10 entries. Both devices then show the same data, and the coins are the sum of the coins earned on each device.
- [ ] **F2** iCloud signed out, and iCloud Drive off while signed in: the row is hidden, nothing crashes. Signing back in resumes it.
- [ ] **F3** A child's Apple Account in Family Sharing: is the row offered, does it sync? Write what you see.

## G. Accessibility and look (iPhone, iPad)

- [ ] **G1** VoiceOver: every control is read with a name and role.
- [ ] **G2** Sound off: the game plays the same, every sound has a visual twin, no cue depends on colour alone.
- [ ] **G3** The iPhone is portrait only and does not rotate. The iPad uses the regular layout, in any orientation, full screen.
- [ ] **G4** Each screen looks like its board (the owner has the boards). Answer tiles are comfortable for a small child.

## H. The Developer page (iPhone, iPad, from version 1.0.1)

Needs a computer on the same Wi-Fi network with the Tracy 0.15.1 program. Refer to [Profiling](profiling.md).

- [ ] **H1** On a fresh install, About shows no Developer row. Five taps on the version show it, and the parental gate comes before the page.
- [ ] **H2** With the Profiler switch off, Tracy cannot connect to the device.
- [ ] **H3** Turn the switch on, and connect Tracy to the address on the page. A trace arrives, and iOS shows no local network prompt.
- [ ] **H4** Turn the switch off, close the app and start it again. Tracy cannot connect.

## Results

| Line | Date | Device | Build | PASS or FAIL | Note |
|---|---|---|---|---|---|
| | | | | | |
