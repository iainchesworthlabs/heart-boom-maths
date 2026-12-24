# Children's privacy, screen time and store rules

Source: PRD sections "Platform services and age rating" and "Screen time limits and children's privacy". They come from public platform and store pages, read on 14 Nov 2026. This is a summary for developers and not legal advice. Platform rules change, so re-read the linked pages before each store submission.

## What v1 must stay

Heart Boom Maths must have the lowest age rating in each store. That is 4+ on the App Store. On Google Play, it is the lowest rating that the questionnaire gives (PEGI 3, ESRB Everyone). These constraints keep it there, and each one is a code or release rule:

| Constraint | Consequence in the code |
|---|---|
| Cartoon content only | The bomb pops into a star burst. No frightening art or sound |
| No ads, no purchases | Coins are earned in play and have no money value. No store code |
| No chat, no accounts | There is no network code for them, no sign-in and no server. iCloud sync (below) uses the iCloud account that is already on the device |
| No third-party analytics or crash reporting | Do not add such a dependency. CI and the release traffic capture check this |
| No location | No location permission |
| No notifications | Never request notification permission |
| No links out except behind a parental gate | One call opens a URL (`LinkOpener::open`), reached only through the gate. CI fails if another appears |
| Typed names stay on the family's own devices | Names are in the save file. Only if an adult turns iCloud sync on do they also go to that family's iCloud account, and nowhere else. They never reach the developer |
| iCloud sync is off by default and behind the parental gate | A Settings switch on iPhone and iPad only. With it off, or on any other platform, the game touches no cloud API: nothing reads, writes or listens to the store. The one cloud API in the code base is `NSUbiquitousKeyValueStore`, in `src/platform/ios/cloud_platform.mm` |
| No permissions beyond what a store lists for a game with no data | Haptics use `performHapticFeedback` on Android, which needs none (never `Vibrator.vibrate()` and its VIBRATE permission), the UIKit feedback generators on iOS and `navigator.vibrate` in a browser. They collect and send nothing. See [Haptics](haptics.md) |
| No listening socket in a shipped build unless asked | The desktop release builds and the iPhone and iPad app carry the Tracy client dormant. On a desktop it starts for `--profile`, `HBM_PROFILE=1` or the switch of the Developer page, and it listens on the loopback interface only. On iPhone and iPad only that switch starts it. An adult must first find the hidden page and pass the parental gate. Then a computer on the same network can connect and read times and details of the device. It cannot read names, and the app never starts a connection. The web and Android builds have no Tracy, and CI checks that. See [Profiling](profiling.md) |

The iPhone and iPad app also goes in the App Store Kids Category ([below](#apple-kids-category)).

## Apple Kids Category

Decided on 10 December 2026: the Kids Category, age band 6 to 8. Apple does not let this be undone once the app is approved, and every later update must keep to the category's rules.

Checked that day against the [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/) (page dated 16 October 2026), Apple's [kids page](https://developer.apple.com/kids/) and the App Store Connect help. This is our reading, not Apple's approval.

| Rule | What it asks | Heart Boom Maths | State |
|---|---|---|---|
| 1.3 | No links out, purchases or distractions unless behind a parental gate | Two links (privacy policy, source code), both behind the gate. CI counts one URL call. No purchases | Meets |
| 1.3, 5.1.4(a) | No third-party analytics or advertising. No personal or device information to third parties | None. Game Center and iCloud are Apple's own services, off until an adult passes the gate | Meets (see Game Center below) |
| Kids page, parental gates | An "adult-level task" | A number from 100 to 999 in words, typed in digits. A wrong answer deals a new number. One of Apple's own pictures of a gate is "tap four, six, and three" | The form meets it (see below) |
| 5.1.4(b), 5.1.1(i) | A privacy policy, in the listing and in the app, that says what is collected, kept and deleted | Written, final, live at the address About opens, and the same address is in the listing. It applies from 10 December 2026 | Meets |
| 2.1(a) | Final text, no placeholders, working addresses | The product page, privacy policy, support page and web version answer 200. The icon is the heart on yellow ([iOS](ios.md)). The support address is support@iainchesworthlabs.com | Meets. Re-check on the day of submission |
| 1.5 | The app and its Support URL give an easy way to contact the developer | The support page and the privacy policy give an email address. The About screen shows the same address as text, with no link and no gate | Meets |
| 2.3.8 | "For kids" and "for children" only in the Kids Category | The listing says it is for children | Meets |
| 2.3.6 | Honest age rating, and Made for Kids needs 4+ or 9+ | 4+ expected | Meets |
| 4.5.3, 4.5.5 | Do not exploit or show Game Center player data | The game reads none | Meets |
| Game Center, iCloud | No guideline forbids either in the Kids Category | Both optional, off by default and gated | No rule against them found. Apple does not say directly that they are permitted |
| App Store Connect help | A Kids Category app is not offered on visionOS | | Owner turns Apple Vision Pro off |

App Review can object to these items:

- **The gate and a child who reads well.** A 7 or 8 year old who reads numbers in words can pass it, and this is a maths game. It matches Apple's own example, but Apple's words are "adult-level". A harder task changes a screen and the spec, so the owner decides.
- **Game Center and a child's information.** The score goes to Apple under the player's Game Center account, and other players can see the nickname. Apple's kids page has a rule about personally identifiable information. An app must not send it to third parties unless a parent explicitly consents. The page does not say that this rule covers Game Center. The gate is not consent under privacy law (5.1.4(b)). If App Review objects, remove score submission (`NullScoreService` on every platform) and keep the local top 10.
- **GameKit's own screens.** With the switch on and nobody signed in, Apple's sign-in sheet can appear at a later start with no gate. GameKit also shows its own welcome banner. Whether either leads out of the game is not tested on a device.

## Data

The game sends nothing to the developer. There are two optional data paths. Both are on Apple devices only, off by default and behind the parental gate. The first is the Game Center score, which is one number. The second is iCloud sync, which keeps the players and the top 10 in the family's own iCloud account.

A Game Center score goes to a leaderboard that other players can see. App Store Connect shows the developer the top 100 scores of that leaderboard, with player names.

| Topic | Platform behaviour for children | Heart Boom Maths |
|---|---|---|
| Public profile | On Game Center global leaderboards a player's nickname, avatar and score are visible to all users. Apple's page also says children's activity is shared only with friends, and does not say which applies to a leaderboard score | Submits a score only. Never reads or shows a nickname, avatar, player ID or friend list |
| Friends and multiplayer | Parents can block them, and the controls apply only to games using those features | None used, and no friends-list request |
| Chat | Children cannot send or receive typed text in Game Center, and in-game voice chat is off | No chat |
| Activity sharing | In the United States, under-13s share with friends only or nobody | Does not read or change it |
| Android | Supervised accounts have no Play Games followers feature. Games aimed at under-13s need not use Play Games Services | v1 Android does not use Play Games Services |

Game Center on Apple devices is a Settings switch, off by default, behind the parental gate. With the switch off the game never contacts Game Center and never shows a sign-in sheet. It ships in v1.0 with one leaderboard ([Apple Kids Category](#apple-kids-category)).

### iCloud sync

| Topic | Heart Boom Maths |
|---|---|
| What is stored | One piece of text under one key of the iCloud key-value store. It has the players (names, coins, win mark, best score) and the top 10 (names and scores). Not the Settings switches, the saved run or which player is current |
| Whose iCloud | The Apple Account signed in on the device, and only that one. The game has no account, sign-in or server of its own. Apple's iCloud moves the key between the devices on that account |
| Who can read it | The family's devices. Nothing is sent to the developer, and the developer has no way to read an iCloud account |
| When it is used | Only while the Settings switch is on. A default install never reads, writes or listens to the store. Turning it on needs the parental gate. Turning it off needs none and leaves the copy in iCloud as it is |
| Children | The names are the nicknames typed into the game (A to Z, 12 letters). Apple's page on the key-value store says it keeps values on disk unencrypted and advises against sensitive data. The game keeps nicknames and scores, no password, address or identifier. How the store behaves on a child's Apple Account in Family Sharing is not confirmed (below) |
| Apple's privacy answers | Apple's definition of "collect" is data that goes off the device to a place where the developer or its partners can access it. The developer cannot reach data in the person's own iCloud, so by that definition it is not collected. Apple's page does not name iCloud, so the owner confirms the App Privacy answers in App Store Connect (docs/ios.md) |
| Privacy manifest | `NSUbiquitousKeyValueStore` is not on Apple's list of required-reason APIs, so the manifest does not change (docs/ios.md) |

## Rules by region

| Rule | What it asks | Heart Boom Maths |
|---|---|---|
| COPPA (United States) | Verifiable parental consent before collecting personal information from a child under 13 | Collects none, so no consent flow |
| GDPR (EU) | Age of digital consent runs from 13 to 16 by country | Same |
| Google Play Families policy | Declare target age group, add a privacy policy, disclose personal data collected from children, use only certified ad SDKs | Declares the age groups covering 5 to 12, links a privacy policy, has no ads |
| Australia, Children's Online Privacy Code | Must be registered by 10 December 2026, with no commencement date published yet. Covers social media, relevant electronic services (including online games with chat) and designated internet services children are likely to use | Single player, no chat, no data collected, so probably outside it. Re-read when registered |

## Screen time

Parents set limits in the operating system. The game cannot see or change them. Its job is to survive an interruption with nothing lost.

| Platform | What a parent can set |
|---|---|
| iPhone and iPad | Screen Time limits per app or category, and Downtime. A child at a limit can ask for more time |
| Android | Family Link daily limit, which locks the device after a warning, with bonus time from the parent. Digital Wellbeing app timers pause an app for the rest of the day |
| macOS | Screen Time through Family Sharing |
| Windows, Linux, browser | Not researched yet |

Rules for every platform (full list in `SPEC.md`):

- Pause when the game loses focus or moves to the background, and save at the pause.
- Come back to the pause screen with RESUME and QUIT.
- Keep one saved run, which can resume one time.
- Never detect, warn about or go around the limits of the system.

## Check before release

Each item is a task for M5 or M7, and the result goes in the PRD.

- [ ] iPhone with a child Apple Account: set an app limit, let it run out, and confirm the game pauses, saves and resumes.
- [ ] The same iPhone, with Game Center multiplayer and friend requests blocked: confirm that the score submission still works.
- [ ] Android with Family Link: test a daily limit, an app limit and bedtime, and confirm the game pauses and saves each time.
- [ ] Find out how a child's account appears on a global leaderboard before score submission is turned on.
- [ ] With the Game Center switch on: tap GameKit's welcome banner, and start the game signed out of Game Center. Record whether either leads out of the game without the gate.
- [ ] Research Windows and Linux parental controls, and test the pause on focus loss.
- [x] Write the privacy policy: no data collected, no accounts, no ads. Link it from both stores and from About, behind the parental gate. (Written and live, the Google Play link is added when the listing is made.)
- [ ] Read the Children's Online Privacy Code once registered and confirm the game's scope.
- [ ] Traffic capture on a device. With the Game Center and iCloud sync switches off, the app makes no network requests of its own. With Game Center on, it makes only the Game Center call.
- [ ] Traffic capture on a device with iCloud sync on: the game process makes no connection of its own. The only traffic is the system's own iCloud traffic to Apple, and nothing goes to any other host.
- [ ] A fresh install with iCloud sync off: nothing reads, writes or listens to the store (no iCloud sign-in or permission prompt, no traffic).
- [ ] Two devices on one Apple Account with sync on. On each device, add a player, earn coins, rename a player, remove a player and add top 10 entries. Both devices then show the same data. The coins are the sum of the coins earned on each device, with none lost and none recorded as spent.
- [ ] A child's Apple Account in Family Sharing: is the switch offered, does the key sync, what does the parent see in the iCloud settings. Record the result here and in `ios.md`.
- [ ] iCloud signed out, and iCloud Drive off while signed in: the row is not offered, nothing crashes, and signing back in resumes sync.
- [ ] Find where a parent can delete the game's iCloud data in the iCloud settings, and write the exact path into the privacy policy.
- [ ] On a desktop release package, with no flag and no `HBM_PROFILE`, nothing listens on port 8086 (`netstat`). The notices list `TracyClient.dll` or the Tracy library.
- [ ] On an iPhone, install the game and do not open the Developer page. From a computer on the same network, a connection to port 8086 fails.
- [ ] On an iPhone, turn the profiler on, off, and start the game again. The game shows no permission prompt, and the port is open only while the switch permits it.
- [x] Parental gate form checked against Apple's current rules (10 December 2026, above).
- [ ] Parental gate form checked against Google's current rules for children's apps.

## References

- Apple, Kids category: https://developer.apple.com/kids/
- Apple, App Review Guidelines (1.3, 5.1.4): https://developer.apple.com/app-store/review/guidelines/
- Apple, setting an age rating and Made for Kids: https://developer.apple.com/help/app-store-connect/manage-app-information/set-an-app-age-rating/
- Google Play, Families policy: https://support.google.com/googleplay/android-developer/answer/9893335
- Google Play, target audience and content: https://support.google.com/googleplay/android-developer/answer/9867159
- Apple, Game Center and privacy: https://www.apple.com/legal/privacy/data/en/game-center/
- Apple, Game Center parental controls: https://support.apple.com/en-au/HT201304
- Apple, the iCloud key-value store: https://developer.apple.com/documentation/foundation/nsubiquitouskeyvaluestore
- Apple, App Privacy details ("collect"): https://developer.apple.com/app-store/app-privacy-details/
- Google, Play Games for supervised accounts: https://support.google.com/googleplay/answer/3129346
- Android games guidelines: https://developer.android.com/games/guidelines
- Google, Family Link daily limit: https://support.google.com/families/answer/7103340
- OAIC, Children's Online Privacy Code: https://www.oaic.gov.au/privacy/privacy-registers/privacy-codes/childrens-online-privacy-code
