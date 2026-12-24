# iOS, Game Center and iCloud sync

The game builds for iPhone and iPad from the same C++ core and QML as every other platform. This page describes the iOS build, the Game Center score and iCloud sync. It also lists the checks and the tasks that only the owner can do. It records the results of the iOS parts of M2 and M5 ([Milestones](MILESTONES.md)) and of the iCloud sync work.

## How it builds

| Preset | What it builds | Where |
|---|---|---|
| `ios-release` | `apps/ios`, a one-screen stub that shows the name and version. It is the template of the signing and TestFlight path, and is no longer released | `ios-build.yml` |
| `ios-game-release` | The whole game (`apps/game`), linked statically against Qt for iOS. Unsigned, unless given the signing variables | `ios-game-build.yml` (unsigned), and the `ios` job of `release.yml` (signed) |

`ios-game-release` is a cross-build, so it needs two Qt kits of the pinned version (the `qt` key of
`.github/toolchain-versions.json`):

- the **iOS kit**, without the `qtmultimedia` module (sound comes from AVFoundation, [Audio](audio.md)), named by `HEART_BOOM_MATHS_QT_IOS_ROOT`. Its `qt.toolchain.cmake` is the
  preset's toolchain file.
- the **macOS desktop kit**, named by `ICL_QT_ROOT`, which becomes `QT_HOST_PATH`: the tools that run on the Mac while
  building (`moc`, `rcc`, `qmlcachegen`, `qmlimportscanner`).

```bash
export HEART_BOOM_MATHS_QT_IOS_ROOT=~/Qt/6.12.1/ios_device
export ICL_QT_ROOT=~/Qt/6.12.1/macos
cmake --preset ios-game-release
cmake --build --preset ios-game-release
apps/game/ios/verify_game_app.sh build/ios-game-release/Release-iphoneos/heart-boom-maths.app \
    --bundle-id com.iainchesworthlabs.heartboommaths --executable heart-boom-maths \
    --entitlements build/ios-game-release/heart-boom-maths.entitlements
```

vcpkg builds one library for iOS, the Tracy client ([Profiling](profiling.md#iphone-and-ipad)). So the preset needs `VCPKG_ROOT`. Its toolchain file is vcpkg's, which loads Qt's. The
preset turns code signing off, so no Apple account is needed.

`ios-game-build.yml` does the same on a `macos-26` runner. It has the `setup-vcpkg` step, the two `setup-qt` steps, the configure and the build. Then it runs `apps/game/ios/verify_game_app.sh` on the `.app`. It reports the size of the bundle and the executable in the job summary. When it fails, it keeps the configure and build logs for a week. It is not a required check ([CI](ci.md)).

Run it by hand with `gh workflow run ios-game-build.yml --ref <branch>`.

### Signed, for TestFlight

The `ios` job of `release.yml` builds, signs and sends the **game**. The stub of `apps/ios` stays in the repository as a template and is not released. The job runs only when the repository variable `SIGN_IOS_UPLOAD` is `true`. Its steps are:

1. `import-ios-signing` puts the Apple Distribution certificate in a keychain made for the job. It puts the App Store provisioning profile where Xcode looks for it. It checks the identifier, and that the profile lists no device.
2. **Read the provisioning profile.** The job decodes the profile (`security cms -D`) and prints its name, application identifier, team and expiry. It also prints the number of devices and the names of the entitlements, but never a secret. It stops with a message if the application identifier is not `TEAMID.com.iainchesworthlabs.heartboommaths`. It also stops if the profile expires in less than 14 days.
3. vcpkg and the two Qt kits are installed exactly as in `ios-game-build.yml` (no Qt Multimedia).
4. `cmake --preset ios-game-release` gets the signing variables on the command line. They are the team, the profile name, the build number (the run number), and the Game Center and iCloud switches. Then `apps/game/ios/ios.cmake` signs only the application target, manually, with `Apple Distribution`. The preset's unsigned defaults stay for every other target.
5. `export-ios-ipa` archives the scheme `heart_boom_maths_game` and exports an App Store IPA.
6. `apps/game/ios/verify_game_app.sh --signed --store` opens the IPA as a device does. Then Apple validates it (`altool --validate-app`). A tag, or a manual run with `upload_testflight`, uploads it. Any other run stops after
   the validation. The IPA is the workflow artifact `ios-appstore` for 7 days and is never put on the release.

#### The Game Center rule

Xcode refuses to sign a bundle that asks for an entitlement its provisioning profile does not carry. So the Game Center
entitlement (`com.apple.developer.game-center`, in `heart-boom-maths.entitlements`) follows the profile. Step 2 passes `-DHEART_BOOM_MATHS_IOS_GAME_CENTER=ON` to CMake only when the profile's entitlements contain it. If not, it passes `OFF`. It prints the value in the log and the job summary.

`OFF` removes only the entitlement. The GameKit code is still there, and `Info.plist` still lists `gamekit`. The sign-in to Game Center then fails. `GameCenterScoreService` handles that as a player who is not signed in, and sends no score. `verify_game_app.sh --game-center on|off` checks the selected state against the signature and reports it. With `on`, the signature must carry the entitlement, and with `off` it must not.

When the owner turns the capability on for the App ID and makes the profile again, the next run has Game Center on. The workflow does not change. Locally the option is `-DHEART_BOOM_MATHS_IOS_GAME_CENTER=OFF` (default ON).

iCloud sync follows the same rule with `HEART_BOOM_MATHS_IOS_ICLOUD` (see [iCloud sync](#icloud-sync)), and the job
reads the profile for both in the same step. The entitlements file is no longer a fixed file: CMake writes it for the two
options, and `verify_game_app.sh` is given the written file.

#### Running it

The release workflow runs from any branch by hand. It needs the secrets and the variable of [Releasing](releasing.md):

```bash
# Build, sign, check, and have Apple validate the IPA. Nothing is uploaded.
gh workflow run release.yml --ref <branch>

# The same, and upload the build to TestFlight.
gh workflow run release.yml --ref <branch> -f upload_testflight=true
```

A tag does the second without the flag. Apple processes an uploaded build for a few minutes before it shows in the
TestFlight app. The workflow also runs the other release jobs (the desktop packages, and Android when its variable is
set). Open the `Package (iOS)` job.

### The bundle

The files are in `apps/game/ios/`, applied by `ios.cmake` to the game target.

| File | What it holds |
|---|---|
| `Info.plist.in` | The identifier `com.iainchesworthlabs.heartboommaths`, and the icon and launch colour. Portrait only on a phone, and all orientations on a tablet (full screen, no split view). `arm64` and `gamekit` are required capabilities. There is no status bar, and `ITSAppUsesNonExemptEncryption` is false. There is **no usage text for any permission**, because the game asks for none |
| `heart-boom-maths.entitlements.in` | The template of the entitlements file, which CMake writes to the build directory with `com.apple.developer.game-center` and `com.apple.developer.ubiquity-kvstore-identifier` each only when its option is ON. An unsigned build does not embed it |
| `Assets.xcassets` | The launch colour and the app icon |
| `verify_game_app.sh` | The check of the built bundle (see above) |

The **app icon** is the heart bomb with its face on the yellow page. `tools/icons/make_icons.py` draws it from the game's
own art and writes `AppIcon-1024.png` (1024 x 1024, no transparency), along with the Android and website icons. CI does
not run the script, because it needs Python packages that CI does not install. After a change to the character, the
colours or the script, run it and commit the files. `python3 tools/icons/make_icons.py --check` says whether they match.

## What the spike found

- **Qt for iOS is static only.** There are no dynamic Qt libraries on iOS. The game, Qt, the QML module and the plugins end
  up in one executable. `qt_add_executable` makes the target an iOS bundle, and the static
  QML and platform plugins are imported by Qt's own finalisation (`qmlimportscanner`, from the host kit).
- **The game is GPL-3.0-or-later**, and Qt is available under the GPL, the LGPL and a commercial licence. The About screen
  already carries the Qt notice and the source address.
- **The App Store licence question is resolved.** The project owner settled it outside the repository
  ([Decisions](DECISIONS.md), 10 December 2026).

## Safe area and the privacy manifest

- **Safe area.** Qt 6.9 and later keep an iOS window inside the safe area unless it asks for the full screen. So `Main.qml` sets `Qt.ExpandedClientAreaHint` on iOS. Without it, the cut-out and home-indicator bars stay black. With it, the application must keep the cut-out, the rounded corners and the home indicator clear. `apps/game/qml/SafeAreaFrame.qml` reads `SafeArea.margins` and puts the application shell inside them. `AppRoot.qml` uses it, and `Main.qml` shows that. The yellow halftone page runs under the unsafe edges,
  with its dots in step with the page inside. Desktop windows report zero margins. The tests simulate a phone's margins with `SafeArea.additionalMargins`.
- **Alert frame.** The red alert frame and the white streak flash ignore the safe area. `AlertFrame.qml` covers the whole window from `AppRoot.qml`. The frame is one thin line at the window edge, with the same width on every side. So the status bar and the home indicator stay readable. Qt does not report the screen's corner radius. So a bottom safe-area margin above zero (the home indicator) means a rounded screen, and the frame's outer corners are round. The radius is `Theme.alertCornerCompact`, 48. Real corners are between about 39 and 62 points. With no bottom margin the corners are square. You need a device to see that.
- **The halftone page** is a repeated picture of one dot (`apps/game/images/halftone/`, drawn by
  `tools/assets/make_halftone_tiles.py`), not a Canvas. A Canvas fills in after the screen appears, and on a phone that was
  a flash of black on every screen change.
- **Privacy manifest.** `apps/game/ios/PrivacyInfo.xcprivacy` goes into the root of the bundle. It says that the game does not track, has no tracking domains and collects no data type. It also declares the required-reason APIs that the game and the static Qt call. They are UserDefaults (CA92.1), FileTimestamp (C617.1), SystemBootTime (35F9.1) and DiskSpace (E174.1).
  `verify_game_app.sh` refuses a bundle without it, and one that says it tracks or collects. If Apple's upload check names
  another required-reason API after a Qt update or a new feature, add its category and reason to the file.

## Sound

The iPhone and iPad build has sound, from AVFoundation and not from Qt Multimedia, whose FFmpeg backend cannot link into
the static kit. `src/platform/ios/avf_audio_backend.mm` is a thin shim over `AVAudioSession` and `AVAudioPlayer`. The rules are plain C++ in `ClipAudioBackend`, and every desktop tests them. They control the loads, the activation of the session and the interruptions.

The category is Ambient. The game follows the silent switch, does not stop the player's own music and records nothing. So Info.plist holds no usage text. [Audio](audio.md) has the detail.

The sound files are Qt resources inside the executable. `verify_game_app.sh` checks that the executable links
AVFoundation and that the name of every file of `apps/game/audio` is in its resource table.

## Game Center

Game Center sends one number, the score of a finished game, to a leaderboard. It is on Apple devices only, behind the
Settings switch (off by default) and the parental gate. With the switch off the game never contacts Game Center and never
shows a sign-in sheet ([Compliance](COMPLIANCE.md)).

The code is in three layers. So every desktop can test the rules, and the part that needs an Apple device is small:

| Layer | File | Holds |
|---|---|---|
| The interface | `src/services/score_service.hpp` | `ScoreService`: `available()`, `set_enabled()`, `submit()`. The controller calls `submit` once per finished game |
| The rules | `src/services/game_center_score_service.{hpp,cpp}` | `GameCenterScoreService`, plain C++ over a `GameCenterBackend` |
| The GameKit shim | `src/platform/ios/score_platform.mm` | `GameKitBackend`: three GameKit calls, no decisions |

`src/platform/score_platform.hpp` declares `make_score_service()`, and every directory under `src/platform/<os>/` defines
it: the iOS one returns `GameCenterScoreService` over `GameKitBackend`, every other one returns `NullScoreService`. CMake
compiles the directory of the target, so no `#if` is involved.

What `GameCenterScoreService` does:

- `available()` is true, so the Settings row shows (the row is also guarded by the gate in the controller). On every other
  platform `NullScoreService::available()` is false and the row is not there.
- It is idle until `set_enabled(true)`. Nothing is installed or contacted at start-up with the switch off.
- `set_enabled(true)` installs the sign-in handler (`GKLocalPlayer.authenticateHandler`) **only then**, once.
  `set_enabled(false)` removes it, and a status the platform reports late is ignored (each position of the switch has its
  own generation).
- `submit(score)` sends the score only when the switch is on, a player is signed in and the account is not restricted.
  Otherwise the score is dropped, not queued: it must not leave the device later than its game. It does not filter
  repeats, because two games can end on the same score, and the controller already submits exactly once per game.
- The backend sends with `+[GKLeaderboard submitScore:context:player:leaderboardIDs:completionHandler:]`, shows nothing
  when it finishes, and only logs the error code of a failure.
- "Restricted" is an authentication error of `GKErrorParentalControlsBlocked`. The game reads no other property of the
  player: no alias, no friends, no avatar, no player identifier. If GameKit hands the handler a sign-in sheet, it is
  presented, which is possible only while the switch is on.

### The leaderboard

There is one: **Best score**, `com.iainchesworthlabs.heartboommaths.leaderboard.highscore`, a whole number, highest
first, keeping each player's best score. `apps/game/ios/game-center/leaderboards.json` is the record of it, and
`GAME_CENTER_LEADERBOARD_ID` in `game_center_score_service.hpp` names the same identifier (a test compares them). An
identifier can never be changed once it is in App Store Connect.

`tools/game-center/sync_app_store_connect.py` makes App Store Connect match the file, with the organisation's API key
(`APPSTORE_API_KEY_ID`, `APPSTORE_API_ISSUER_ID`, `APPSTORE_API_PRIVATE_KEY`). It turns Game Center on for the app if it
is off, creates the leaderboard and its English name, and changes what differs. It never deletes. Without `--apply` it only lists the changes, and `--self-test` runs its tests against a substitute for Apple. The script ran. On 16 December 2026 App Store Connect holds the leaderboard **Best score**, with this identifier, in the state Prepare for Submission.

Until the leaderboard exists, a submission fails at Apple's end and is logged and swallowed.

What the owner does, once, after the workflow is on `develop`:

1. Run `gh workflow run game-center.yml` and read the summary of the run. It must list one new leaderboard and its name.
2. Run `gh workflow run game-center.yml -f apply=true`. It runs in the environment `game-center`, which takes only `develop`.
3. In App Store Connect, open version 1.0 of the app and select **Game Center**. Add the leaderboard **Best score** to the version
   ([Apple](https://developer.apple.com/help/app-store-connect/configure-game-center/manage-an-app-version-for-game-center)).
4. In the Game Center section, select the leaderboard and then **Add for Review**. Add it to the **same draft submission** as version 1.0. Apple asks for this for an app's first Game Center component
   ([Apple](https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/submit-game-center-components)).
   You cannot delete a leaderboard after you submit it.
5. On a TestFlight build, turn Game Center on, finish a game and find the score in the Apple Games app. The game shows no
   leaderboard of its own.

## iCloud sync

iCloud sync keeps the players and the top 10 (the `shared` part of the save, `game-architecture.md`) the same on all devices of one Apple Account. It is on Apple devices only, behind the Settings switch (off by default) and the parental gate. The game has no account, sign-in or server of its own. It uses only the iCloud key-value store of the device's own Apple Account. With the switch off the game never reads, writes or listens to the store
([Compliance](COMPLIANCE.md)).

| Layer | File | Holds |
|---|---|---|
| The interface | `src/services/cloud_store.hpp` | `CloudStore`: `available()`, `read()`, `write()`, `set_change_handler()`. `NullCloudStore` is never available |
| The rules | `src/services/cloud_sync.{hpp,cpp}` | `sync_with_cloud`, plain C++ over a `CloudStore`: read, `parse_shared`, `merge`, `adopt_shared`, write back only when the text differs |
| The controller | `src/game_controller.cpp` | The switch and its gate, the times when a sync can run, and the signals to the screens |
| The shim | `src/platform/ios/cloud_platform.mm` | `NSUbiquitousKeyValueStore`: one key, one notification, no decisions |

`src/platform/cloud_platform.hpp` declares `make_cloud_store()`, and every directory under `src/platform/<os>/` defines
it: the iOS one returns the key-value store, every other one `NullCloudStore`. CMake compiles the directory of the target,
so no `#if` is involved. `NSUbiquitousKeyValueStore` is in Foundation, so no framework is added.

### How the store is used

- **One key**, `hbm.shared.v2`, holds the text `serialise_shared` writes (`{"version": 2, "shared": {...}}`). A few
  kilobytes for a family. The game refuses to write more than 900,000 bytes (`CLOUD_PAYLOAD_LIMIT_BYTES`).
- **Nothing is touched until the game asks.** Making the store, and `available()`, read no key. `available()` is true when
  the bundle was built with the entitlement (`HBM_ICLOUD_ENTITLED`, from `HEART_BOOM_MATHS_IOS_ICLOUD`) and
  `NSFileManager.ubiquityIdentityToken` is not nil (an iCloud account is signed in). `read()`, `write()` and the first
  non-empty `set_change_handler()` are called only while the switch is on. The handler registration adds the
  `NSUbiquitousKeyValueStoreDidChangeExternallyNotification` observer and calls `synchronize` once, as Apple's guide
  advises at launch.
- **The notice reaches the main thread.** The observer is added with the main operation queue, so the handler runs on the
  application's main (GUI) thread whatever thread iCloud's notice comes from. A server change, the first sync and a change
  of account all call it. A quota violation is only logged. Nothing blocks: the store keeps values in memory and iCloud
  uploads them later.
- **The rules never trust the cloud copy.** A payload of a later version is left alone (decision P7). One that cannot be
  read is replaced by this device's part. If a merge breaks a format limit, the game keeps the local data and writes nothing. Data in the cloud never damages the local save.

### When a sync runs

The controller syncs only while the switch is on and the store is available, and only on the title or the pause screen. On the title, the core is idle, or the game is over with no name to enter. `GameSession::set_wallet` accepts a wallet only at those times.

The triggers are:

- The player turns the switch on.
- The start-up, after the save loads.
- The app becomes active.
- The store's change handler.
- A save.

A trigger at a different time (during play, on the level-clear or win card, on the name screen) only marks a sync as owed. The sync then runs at the next permitted time. If a sync changed the local data, the session takes the player's wallet and win mark again, and the screens get a signal.

Because of this, `record_wallet` does not destroy coins. It counts a decrease of the session's wallet as spent coins. Without the rule, the session keeps the old wallet after a merge, and the next save records the other device's coins as spent. The test is `Coins earned on another device are never booked as spent here` (`test_cloud_controller.cpp`).

### The entitlement rule

The key-value store needs the entitlement `com.apple.developer.ubiquity-kvstore-identifier` (type string). The app asks for
the full value, `$(TeamIdentifierPrefix)$(CFBundleIdentifier)`, which is `TEAMID.com.iainchesworthlabs.heartboommaths`, with
no wildcard. The provisioning profile normally holds the key with the team id and a wildcard, `TEAMID.*`
([TN2415](https://developer.apple.com/library/ios/technotes/tn2415/_index.html)), and the wildcard covers the full value.


The entitlement follows the profile, as in the Game Center rule above. Apple says that an app must request it to use the store. The pages that we read do not describe the store without it, so the game does not offer the switch without it. Xcode also refuses to sign a bundle that asks for an entitlement that is not in the profile. So these are the rules:

1. `ios.cmake` writes `heart-boom-maths.entitlements` in the build directory from `heart-boom-maths.entitlements.in`. `HEART_BOOM_MATHS_IOS_GAME_CENTER` adds the Game Center entry, and `HEART_BOOM_MATHS_IOS_ICLOUD` adds the key-value store entry. Both default to ON locally. With both OFF no entitlements file is given to Xcode.
2. Step 2 of the signed build reads the profile and passes `-DHEART_BOOM_MATHS_IOS_ICLOUD=ON` only when the key has a correct value. The correct values are `TEAMID.*` (the usual form) and `TEAMID.com.iainchesworthlabs.heartboommaths`. If there is no key, or it is for another team or bundle, it passes `OFF`. It prints the result and the profile's value in the log and the job summary. The entitlements file of the signed app holds the full value in both cases.
3. `OFF` removes the entitlement, and the target is built with `HBM_ICLOUD_ENTITLED=0`. So `available()` is false and there is no Settings row. Nothing else changes. The unsigned build (`ios-game-build.yml`) works with either.
4. `verify_game_app.sh --icloud on|off` checks that the generated file holds only the entries of that state. For a signed bundle, it also checks the signature. With `on`, the key must have the value `<team>.<bundle id>`. With `off`, the key must not be there. The script also fails on a `CloudKit` framework, because `NSUbiquitousKeyValueStore` is the only cloud API.

When the owner turns the iCloud capability on for the App ID and makes the profile again, the next run has sync on. The workflow does not change.

### Compiled and run on a Mac, not yet on a device

`cloud_platform.mm` was written on a Windows machine with Apple's documentation open and no SDK. After that, the signed release job ran on a macOS runner on 10 December 2026. It archived and exported the IPA. `verify_game_app.sh --signed --store` passed, Apple's validation passed and the build went to TestFlight. The Game Center entitlement and the iCloud key-value entitlement (the profile's key `TEAMID.*`) were both on.

The behaviour of a signed build on a device is unconfirmed until the owner records the device tests ([release checklist](release-checklist.md)). Everything above the shim (the rules, the controller, the Settings row) is compiled and tested on
every desktop.

### What Apple's documentation says, and what is unconfirmed

Read on 15 Nov 2026. A script builds Apple's documentation site. So for the pages marked (data), we read the JSON that the page loads (`developer.apple.com/tutorials/data/documentation/...`). It holds the same text.

| Question | Answer | Page |
|---|---|---|
| Limits of the store | At most 1,024 keys. 1 MB of storage for all values. 1 MB for one value (a 1 MB value uses the whole quota). A key of at most 128 characters in UTF-16, which does not count against the quota. A write over a limit fails and posts the change notification with the quota-violation reason. A key that is too long raises an exception. The older design guide says a key is at most 64 bytes in UTF-8: the game's key is 13 bytes, which meets both | [NSUbiquitousKeyValueStore](https://developer.apple.com/documentation/foundation/nsubiquitouskeyvaluestore) (data). [Design for key-value data in iCloud](https://developer.apple.com/library/archive/documentation/General/Conceptual/iCloudDesignGuide/Chapters/DesigningForKey-ValueDataIniCloud.html) |
| The notification | `NSUbiquitousKeyValueStoreDidChangeExternallyNotification`. Register shortly after launch with the default store as the object. Reasons: server change, initial sync, quota violation, account change | [didChangeExternallyNotification](https://developer.apple.com/documentation/foundation/nsubiquitouskeyvaluestore/didchangeexternallynotification) (data). The design guide |
| `synchronize` | The guide registers the observer and calls `synchronize` once at launch. It says that another call is necessary only for the fastest possible upload. It does not say if the call can block | The design guide |
| No account | Without an active Apple account, the changes stay only on the current device. iCloud joins them at sign-in | NSUbiquitousKeyValueStore (data) |
| The entitlement | `com.apple.developer.ubiquity-kvstore-identifier`, a string, added by enabling the iCloud capability and the "Key-value storage" service | [iCloud Key-Value Store Entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.ubiquity-kvstore-identifier) (data). [iCloud fundamentals](https://developer.apple.com/library/archive/documentation/General/Conceptual/iCloudDesignGuide/Chapters/iCloudFundametals.html) (name only) |
| Privacy manifest | `NSUbiquitousKeyValueStore` is not on the required-reason list. The categories are file timestamp, system boot time, disk space, active keyboards and user defaults. The user-defaults category lists only `UserDefaults`. The manifest is unchanged | [NSPrivacyAccessedAPIType](https://developer.apple.com/documentation/bundleresources/app-privacy-configuration/nsprivacyaccessedapitypes/nsprivacyaccessedapitype) (data). [Describing use of required reason API](https://developer.apple.com/documentation/bundleresources/describing-use-of-required-reason-api) (data) |
| Signed in | `ubiquityIdentityToken` is an opaque token for "the current user's iCloud Drive Documents identity", nil when iCloud is unavailable or no user is logged in. It is fast to read, and the main thread can read it | [ubiquityIdentityToken](https://developer.apple.com/documentation/foundation/filemanager/ubiquityidentitytoken) (data) |
| What "collect" means | Transmitting data off the device where you or your partners can access it. Data processed only on the device is not collected. iCloud and the key-value store are not named | [App Privacy details](https://developer.apple.com/app-store/app-privacy-details/) |
| Sensitive data | The store's page says it keeps information on disk unencrypted and advises the Keychain for sensitive information | NSUbiquitousKeyValueStore (data) |

**Unconfirmed**, to settle on a device or with Apple:

- The **value** of the entitlement. The profile holds the key as `TEAMID.*` and the app asks for the full
  `TEAMID.com.iainchesworthlabs.heartboommaths` . The source is Apple's [TN2415](https://developer.apple.com/library/ios/technotes/tn2415/_index.html), and developer forum threads agree with it. The pages of the entitlement do not give the value. The release job accepts a profile key of `TEAMID.*` or the full value, and `verify_game_app.sh` checks that the signed value is the full one. The signed release run of 10 December 2026 passed. The device test must show if iCloud accepts the value.
- Whether **`ubiquityIdentityToken` is nil with iCloud Drive off** while an account is signed in. The page ties the token
  to iCloud Drive, and the store itself works with no Drive. If it is nil there, the row is hidden for those people (a
  safe failure). No better public way to ask "is an account signed in" without CloudKit was found, and CloudKit is not
  used.
- The behaviour of the store for a **child's Apple Account in Family Sharing**. We do not know if iCloud and the key-value store are on, if a parent can turn them off, or what a parent sees. Apple's Family Sharing pages
  ([How Family Sharing works](https://support.apple.com/en-us/105062), [parental controls overview](https://support.apple.com/en-us/119854))
  say nothing about iCloud for a child.
- The game's key in **Settings, your name, iCloud, Manage Account Storage**. We do not know if it shows there and if a person can delete it. Apple's page ([Manage your iCloud storage](https://support.apple.com/en-us/108922)) shows the path and a "Delete Data from iCloud" button for some apps. It does not say if the list has third-party key-value stores.
- Whether the **store is thread-safe** and whether `synchronize` can block: the pages are silent. The game uses the store
  from the main thread only and calls `synchronize` once.
- Whether Apple's **App Privacy answers** count data in the person's own iCloud as collected. By Apple's definition it is
  not (the developer cannot access it), but the page does not say so. The owner decides the answers.

## What is checked, and where

| What | Where | How |
|---|---|---|
| The Game Center rules. The service is idle until the switch, and installs the handler once and only then. It sends nothing when signed out or restricted, ignores a late answer, and passes the identifier | Every desktop, in CI | `game.*` tests in `tests/test_game_center.cpp`, over a fake backend |
| The Settings path: the gate must be passed before the service is enabled, and a finished game then sends one score | Every desktop, in CI | The same tests, with the real `GameController` |
| `NullScoreService` elsewhere, the Settings row hidden | Every desktop, in CI | Existing controller and UI tests |
| The leaderboard record, the identifier in the code, and the sync script (a dry run writes nothing, nothing is deleted) | Linux, in CI | `tools/tests/test_game_center_sync.py`, over a stand-in for App Store Connect |
| The iCloud sync rules: no payload, a later version, an unreadable payload, a refused merge, a refused write and an invented player. Two devices must also get the same data (players, coins, a rename, a removal, top 10 entries) | Every desktop, in CI | `game.*` tests in `tests/test_cloud_sync.cpp`, over a fake store |
| The sync in the controller. A gate turns it on, no gate turns it off, and there is no store call while the switch is off. Each trigger, an owed sync at the next permitted time, and a name to enter. A current player that another device removed. Another device's coins, which are never recorded as spent | Every desktop, in CI | `game.*` tests in `tests/test_cloud_controller.cpp` |
| The Settings row of iCloud sync and its gate, at both size classes | Every desktop, in CI | `ui.*` tests in `tests/test_ui_cloud.cpp` |
| The icon files equal the drawing | By hand, not in CI | `python3 tools/icons/make_icons.py --check` |
| The game compiles and links for a device against static Qt. The bundle has the correct keys, entitlement file and GameKit, and no forbidden framework | A `macos-26` runner | `ios-game-build.yml` |
| The sound rules: the clips at start-up, volumes and loops. The activation of the session by the first sound, interruption, reset, and a clip that does not load | Every desktop, in CI | `game.*` tests in `tests/test_clip_audio.cpp`, over a fake host and fake players |
| The sound files are in the executable, and AVFoundation is linked | A `macos-26` runner | `verify_game_app.sh` |
| The Objective-C++ shims (GameKit, AVFoundation, UIKit and CoreHaptics for [haptics](haptics.md), and the iCloud key-value store) | A `macos-26` runner (compile only) | `ios-game-build.yml`. No test runs them |
| The signed IPA: the signature, an App Store profile for the identifier, and Apple's own validation. The Game Center and iCloud entitlements, in the state that the profile permits | A `macos-26` runner, with the signing secrets | The `ios` job of `release.yml`. Only the runner can show it: nothing of Xcode runs on a Windows or Linux machine |
| The game makes sound on a device, goes quiet with the silent switch, and recovers after a phone call, Siri and a Screen Time lock | **Not done**: needs a device | Owner |
| The game starts on a device, plays, and pauses and saves when it leaves the foreground | **Not done**: needs a device | Owner |
| The Developer page: its switches, the gate in front of it and the port after the background | Every desktop, in CI | `game.*` tests in `tests/test_developer_model.cpp` and `ui.*` tests in `tests/test_ui_developer.cpp`, over a fake profiler |
| A trace from a device, and no local network prompt | **Not done**: needs a device | Owner |
| Game Center sign-in, a real submission, a child account, Screen Time | **Not done**: needs a device and the leaderboard | Owner (below) |
| iCloud sync between two devices, a child's account, signed out, iCloud Drive off, the traffic capture | **Not done**: needs two devices and an Apple Account | Owner (below) |

## What remains for the owner

1. The **Game Center capability** is done. The release log of 14 Nov shows the profile with the Game Center entitlement. If the profile is ever made again, keep the capability on the App ID. The signing secrets and the variable
   `SIGN_IOS_UPLOAD` are in [Releasing](releasing.md).
2. The **leaderboard**: create it with the workflow and add it to version 1.0 ([The leaderboard](#the-leaderboard)).
3. A **privacy policy URL** for App Store Connect (the game collects nothing, and the page says so:
   [Compliance](COMPLIANCE.md)).
4. For **iCloud sync**, turn the **iCloud capability with Key-value storage** on for the same App ID. One profile can hold Game Center and iCloud, so turn both on first. Then make the App Store profile again and set the secret again. Until then, builds have no entitlement and no Settings row.
   - **Review the App Privacy answers** in App Store Connect (see "Unconfirmed" above) and the iCloud words of the [privacy policy](privacy.md). The game keeps the players and the top 10 only in the family's own iCloud, which the developer cannot read.
   - Decide if it is acceptable to keep nicknames in the key-value store without encryption. Apple's page advises against sensitive data there.
   - Run the **device tests** of the iCloud items in [Compliance](COMPLIANCE.md). Use two devices on one account, a child's account, iCloud signed out and iCloud Drive off. Capture the traffic with the switch on and off. Record the results there, and answer each "Unconfirmed" item above.
5. **Device tests** from [Compliance](COMPLIANCE.md), with the results recorded there:
   - the app limit and Downtime on an iPhone with a child Apple Account: the game pauses, saves and resumes.
   - Game Center multiplayer and the addition of friends set to Don't Allow. See if the game still sends a score. The game accepts only `GKErrorParentalControlsBlocked` as a restriction, and this test confirms or changes that.
   - A new install with the switch off shows **no sign-in sheet** and makes **no network request** (traffic capture). With the switch on, only Game Center's own traffic shows.
   - how a child's account appears on a global leaderboard, before score submission is turned on.
   - what the sign-in sheet looks like when the switch is turned on while signed out.
6. In App Store Connect, give the answers of the [App Store draft](store/app-store.md). They are for the **age rating** (Made for Kids, ages 6 to 8), privacy, Game Center and iCloud.

## Where a macOS run can fail

The signed release job and `ios-game-build.yml` passed on 10 December 2026. After the next change to the Apple side, look at these items first if a run fails:

- Qt's own handling of the launch screen when the target has its own `Info.plist.in`. The property list gives `UILaunchScreen` itself.
- The static plugin import of `qmlimportscanner`.
- The toolchain of vcpkg, which loads the one of Qt, and the build of the Tracy client for `arm64-ios`.
- The Objective-C++ of the shims. In `cloud_platform.mm`, look at the block that captures a `std::shared_ptr`, the `id<NSObject>` member under ARC and the `HBM_ICLOUD_ENTITLED` definition.
- The entitlements file that CMake writes. Xcode must expand its `$(TeamIdentifierPrefix)$(CFBundleIdentifier)`.
- The profile test of the release job. It expects the value `TEAMID.*` or `TEAMID.com.iainchesworthlabs.heartboommaths`.
- The name search of `verify_game_app.sh` for the sound files in the executable.
- In the signed release job, the archive of a CMake project with many static-library targets, and the scheme name.
- Apple's validation of the property list and the privacy declarations.

The workflow first prints the kits that it found and the errors of the build, so that you can read them quickly.
