# App Store listing (draft)

> **Filled in App Store Connect on 10 December 2026, not yet submitted.** Builds go up through TestFlight. Every line marked "verify" must be checked against Apple's current text on the day of submission. Rules in [Compliance](../COMPLIANCE.md) apply. The steps are in the [release checklist](../release-checklist.md).

Each block that follows a `store-field` comment is text to paste into App Store Connect. It is written to the [writing style](../writing-style.md). `python3 tools/ci/check_ste.py` checks the words and the limits, and `--counts` prints the length of each field. Do not paste a block that still holds an `[OPEN: ...]` marker.

## Before you submit

1. **Attach the final build** to version 1.0, and add the **Best score** leaderboard to the same submission.
2. **Test on a device.** Make sure that the iCloud sync switch shows in the build that you submit. If it does not, remove the iCloud sync parts from three places. These are the description (use the replacement below), the review notes and [the landing page](../site/landing.md).
3. **The Kids Category cannot be undone** once App Review approves the app ([Kids Category](#kids-category)).

## Name

<!-- store-field: name -->
```text
Heart Boom Maths
```

| Candidate | Note |
|---|---|
| Heart Boom Maths | The selected name. Availability in the trademark registers is **unchecked and is a human task** (an earlier name was taken) |
| Heart Boom Math | United States spelling, if the listing is localised for that store |
| Heart Boom Sums | Fallback if the first is unavailable |

The name under the icon comes from `HEART_BOOM_MATHS_DISPLAY_NAME`.

## Subtitle

<!-- store-field: subtitle -->
```text
Sums, times tables, division
```

## Promotional text

<!-- store-field: promotional-text -->
```text
Four worlds of mental arithmetic, from 2 + 3 to the 12 times table. Beat the timer, or play with no timer. The game is free, with no ads and no purchases.
```

## Description

<!-- store-field: description -->
```text
Heart Boom Maths is a mental arithmetic game for children. It has 4 worlds: Sums, Number Bonds, Times Tables and Sharing. In a normal game, you have 60 seconds to solve 10 sums. If the time gets to zero, the heart bomb pops into a star burst.

HOW TO PLAY

1. Read the sum, for example 12 + ? = 19.
2. Tap the correct answer.
3. Solve 10 sums to complete the level.

A correct answer gives you points, a coin and more time. A wrong answer removes 3 seconds.

THE 4 WORLDS

- Sums: add and subtract. Level 1 adds numbers up to 5. Level 12 uses numbers up to 1,000.
- Number Bonds: find the missing part of a total, for example 6 + ? = 10.
- Times Tables: multiply with the tables from 2 to 12.
- Sharing: divide by the numbers from 2 to 12.

Each world has 12 levels, and then endless mode. All the worlds are open from the start.

THE 3 MODES

- Bomb: solve 10 sums in each level before the time gets to zero.
- Calm: play with no timer, no bomb and no points. You get a coin for each correct answer.
- Rush: you have one timer of 60 seconds. Solve as many sums as you can.

When you complete a level, you can start a new game at that level.

POINTS AND HINTS

- If you give 3 correct answers in a row, you get 2 times the points.
- If you give 6 correct answers in a row, you get 3 times the points.
- A hint removes 2 wrong answers. It uses 2 coins.
- You get coins when you play. You cannot buy them.
- The game keeps a top 10 list for each world.
- If you complete all 12 levels of Sums in a Bomb game, you get 1,000 coins.

FOR PARENTS

- Your child can practise mental arithmetic.
- After a wrong answer, the game shows the correct answer.
- After a level, Look Again shows the last 3 missed sums, each with a picture.
- One level is approximately 1 minute.
- The game pauses and saves when your child leaves it.
- A maximum of 4 players can use one device.
- The game has no ads, no purchases, no accounts, no chat and no notifications.
- You can play without an internet connection.
- Each sound also has a picture on the screen.
- Colour is never the only signal.
- An adult must pass a parental gate before a link opens.

GAME CENTER

Game Center is optional, and it is off when you install the game. An adult can turn it on in Settings. An adult can turn it off again at any time. When it is on, the game sends your score in a Bomb game of Sums to the leaderboard Best score. Other players can see your Game Center nickname and your score. We can also see them.

ICLOUD SYNC

The game saves names and scores on your device. An adult can turn on iCloud sync, which is off when you install the game. It puts a copy of the players and the top 10 lists in your iCloud account. Then all your devices show the same data. We cannot see it.

OPEN SOURCE

You can read the source code of the game at github.com/iainchesworthlabs/heart-boom-maths.
```

If the release build has no iCloud sync, replace the `ICLOUD SYNC` heading and its paragraph with this:

<!-- store-field: no-icloud-replacement -->
```text
YOUR DATA

The game saves names and scores on your device.
```

## Keywords

<!-- store-field: keywords -->
```text
math,mental,arithmetic,addition,subtraction,multiplication,number,bonds,school,practice,quiz,kids
```

The words of the name and subtitle are not repeated, because Apple searches those already (verify).

## What's New (version 1.0)

It is possible that App Store Connect does not show this field for a first version (verify).

<!-- store-field: whats-new -->
```text
This is the first version of Heart Boom Maths.

- 4 worlds: Sums, Number Bonds, Times Tables and Sharing.
- 3 modes: Bomb, Calm and Rush.
- 12 levels in each world, then endless mode.
- Coins, hints and a top 10 list for each world.
- Pictures that help with missed sums.
- As many as 4 players on one device.
```

## Review notes

<!-- store-field: review-notes -->
```text
No sign-in is necessary, and there is no demo account.

Build number: [OPEN: the number of the build that you submit]

KIDS CATEGORY

The app is for the Kids Category, age band 6 to 8. It has no advertising, analytics or purchases. Each link out of the app is behind a parental gate.

HOW TO PLAY

1. Tap PLAY. The page NEW GAME opens.
2. Select SUMS, BOMB and level 1. Then tap START.
3. Tap the correct answer. Answer 10 sums to complete the level.
4. Tap the pause button to see RESUME and QUIT.
5. On the title screen, tap the gear button to open Settings.

PARENTAL GATE

The screen ASK AN ADULT shows a number in words, for example "three hundred and forty-two". Type it in digits (342). Then tap OPEN, TURN ON or REMOVE.

The gate protects these items:

- The links "Privacy policy" and "Source code" on the ABOUT screen, which you open from Settings.
- The Game Center switch in Settings.
- The iCloud sync switch in Settings.
- The Developer page, which is for developers only. See DEVELOPER TOOL below.
- The REMOVE button on the PLAYERS screen. To open that screen, tap the player card on the title screen.

NETWORK AND DATA

The game makes no network requests of its own. It has no ads, analytics, crash reports, purchases, accounts, chat or notifications.

DEVELOPER TOOL

The app includes Tracy, an open-source profiler for developers. It measures the speed of the app. It is off by default. When it is off, the app opens no network port.

To see it:

1. On the title screen, tap the gear button. Then tap ABOUT.
2. Tap the version number 5 times. The list then shows a Developer row.
3. Tap Developer and pass the parental gate.
4. Turn on Profiler.

The page then shows the address of the device on its network. The Tracy program on a computer on the same network can connect to that address. The app sends it times, the names of tasks and data about the device. It does not send the names of players.

The app only accepts this connection and makes none, so iOS shows no local network prompt. Nothing goes to the internet or to us. After you turn the switch off, the profiler stops when you close the app.

GAME CENTER

Game Center is off by default, behind the parental gate. An adult can turn it off again at any time, and no gate is necessary for that. When it is on, the game sends one number to the leaderboard Best score. This is the final score of a game with SUMS and BOMB, and no other score is sent.

The identifier is com.iainchesworthlabs.heartboommaths.leaderboard.highscore. The game does not read the name, picture or friends of the player. It has no chat, challenges or multiplayer.

The game does not show the leaderboard itself. To test it:

1. Open Settings, turn on Game Center and pass the gate.
2. Tap PLAY, select SUMS and BOMB, and tap START.
3. Answer some sums.
4. Tap the pause button, then QUIT. The game sends the score.
5. Open the Apple Games app to see the leaderboard.

ICLOUD SYNC

iCloud sync is off by default. It uses the iCloud key-value store of the Apple Account on the device, for the players and the top 10 lists. We cannot access this data. The switch shows only when the device is signed in to iCloud.

CONTENT

The bomb is a cartoon heart. When the timer gets to zero, it pops into a star burst. No person or animal gets hurt.
```

## Screenshot captions

One caption for each screen of the [shot list](#screenshots), in the same order.

<!-- store-field: screenshot-captions -->
```text
1. Answer before the heart bomb pops.
2. Select 1 of 4 worlds and 1 of 3 modes.
3. Practise the times tables from 2 to 12.
4. Correct answers in a row give more points.
5. In the last 10 seconds, the timer turns red.
6. See a picture of each sum that you missed.
7. Put your name in the top 10.
8. Up to 4 players can use one device.
```

## Categories

| | Suggestion | Note |
|---|---|---|
| Primary | Games | Owner decides between Games and Education |
| Secondary | Education | Owner decides |
| Kids Category | Yes, age band 6 to 8 | Decided on 10 December 2026. Set in the age rating, not here ([Kids Category](#kids-category)) |

## URLs and other fields

| Field | Value |
|---|---|
| Privacy policy URL | `https://iainchesworthlabs.com/heart-boom-maths/privacy/` (the [privacy policy](../privacy.md)) |
| Support URL | `https://iainchesworthlabs.com/heart-boom-maths/support/` (the [support page](../support.md)) |
| Marketing URL | Optional. `https://iainchesworthlabs.com/heart-boom-maths/` |
| Copyright line | Owner to supply (the repository files say "Iain Chesworth Labs contributors") |
| Price | Free |
| Apple Vision Pro availability | Off (Pricing and Availability). Apple does not offer a Kids Category app on visionOS |
| Game Center (on the version page) | Ticked, with the leaderboard added ([steps](../ios.md#the-leaderboard)) |
| Trader status | Apple asks developers who distribute in the European Union to declare whether they are a trader, and shows contact details publicly if so. Owner to decide and supply (verify) |

## Age rating questionnaire

The goal is the lowest rating, 4+. Apple's questionnaire and rating levels change from time to time, so treat the topics as a guide and answer the questions as they appear (verify).

| Topic | Answer | Why |
|---|---|---|
| Cartoon or fantasy violence | None | The bomb pops into a star burst. No character is harmed, and the game shows nothing that frightens a child. **This is the answer most likely to be challenged**, so the review notes describe the art. If Apple's questionnaire will not accept None, the 4+ target needs a decision from the owner |
| Realistic violence, weapons, blood | None | |
| Sexual content or nudity, profanity, horror, mature or suggestive themes | None | |
| Alcohol, tobacco, drugs | None | |
| Gambling and contests | None | Coins have no money value and cannot be bought |
| Medical or wellness content | None | |
| Messaging or chat, user-generated content | None | |
| Unrestricted web access | No | Links open only behind a parental gate |
| Advertising | None | |
| In-app purchases | None | |
| Parental controls or age assurance features inside the app | None | The game defers to Screen Time and the device |
| Age Categories and Override | **Made for Kids**, ages 6 to 8 | The calculated rating must be 4+ or 9+ |

## App Privacy ("nutrition label")

Filed and published as **Data Not Collected** on 10 December 2026 ([Decisions](../DECISIONS.md)). The game has no analytics, advertising or accounts, and the app makes no network requests of its own.

- Game Center. The game sends a score to Apple's own service, only when an adult turns the switch on. Apple says that a developer does not declare data that Apple collects. App Store Connect does show the developer the top scores with player nicknames, and Apple does not say whether that counts. If App Review asks for it, declare Gameplay Content, and make `PrivacyInfo.xcprivacy` and `verify_game_app.sh` say the same.
- The profiler of the Developer page. Its data goes only to a computer that connects on the same network, never to the developer.
- iCloud sync. The data stays in the person's own iCloud, where the developer cannot reach it, which on Apple's definition is not collected.

Tracking: No.

## Kids Category

The owner decided on 10 December 2026: the app goes in the Kids Category, age band **6 to 8**. In App Store Connect it is App Information, Age Ratings, Age Categories and Override, **Made for Kids**. Apple says that this cannot be changed after App Review approves the app, and that every later update must follow the Kids Category rules.

[Compliance](../COMPLIANCE.md#apple-kids-category) records the check of the app against guidelines 1.3 and 5.1.4, and what is still weak.

The copy can now say that the app is for children (guideline 2.3.8). No block gives an age range, because the store shows the band. The game's spec and the public pages say 5 to 12, which does not match the band ([Decisions](../DECISIONS.md)).

## Export compliance

Encryption: the game uses no encryption beyond what the operating system provides. `ITSAppUsesNonExemptEncryption` is `false` in the property list. Before you answer, make sure that the final binary links no TLS or crypto library of its own. For example, a Qt networking module can bring one in (verify).

## In-app purchases and advertising

None. There is no store code, no ad code, no subscription and no way to buy coins.

## Screenshots

Boards are named only by identifier. Use a made-up nickname such as ACE in any top 10 or player card shown, never a real name. Show a muted game at least once, to show the visual cues.

| Order | Screen | Board |
|---|---|---|
| 1 | Playing a question with the heart bomb and four tiles | One of CP2 to CP5 or CP13 |
| 2 | NEW GAME, with the worlds, the modes and the levels | None |
| 3 | A sum of Times Tables | None |
| 4 | A streak with the multiplier flame | One of CP2 to CP5 or CP13 |
| 5 | The last ten seconds, the alert state | One of CP2 to CP5 or CP13 |
| 6 | LOOK AGAIN, with a missed sum of Times Tables | None |
| 7 | The top 10 | CP12 |
| 8 | PLAYERS, with four made-up players | None |

The owner picks which of CP2 to CP5 and CP13 shows each play moment. The Settings screen (CP14) and the About screen (CP15) are not needed.

| Device | Size to supply | Note |
|---|---|---|
| iPhone | The largest required size, currently 6.9 inch (verify the pixel size) | Portrait |
| iPad | The 13 inch size (the app supports iPad) (verify) | Use the regular layout, boards CP9 and CP10 |

Screenshots come from the real app, not from the boards.
