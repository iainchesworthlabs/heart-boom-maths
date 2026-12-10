# App Store listing (draft)

> **Nothing here has been filed or submitted.** The app record exists in App Store Connect and builds have been uploaded to TestFlight. Every line marked "verify" must be checked against Apple's current text on the day of submission. Rules in [Compliance](../COMPLIANCE.md) apply; the steps are in the [release checklist](../release-checklist.md).

Each block that follows a `store-field` comment is text to paste into App Store Connect. It is written to the [writing style](../writing-style.md). `python3 tools/ci/check_ste.py` checks the words and the limits, and `--counts` prints the length of each field. Do not paste a block that still holds an `[OPEN: ...]` marker.

## Settle before pasting

1. **Game Center does not work yet.** `GAME_CENTER_LEADERBOARD_ID` is a placeholder, so every score submission fails, but the Settings switch still shows. Create the leaderboard and replace the identifier, or ship `NullScoreService`. Apple rejects placeholder content (guideline 2.1, verify). The description does not mention Game Center. If it ships and works, add the sentence under [Description](#description).
2. **iCloud sync is not yet proved in a signed build.** The profile used for the TestFlight build of 14 Nov had no iCloud entitlement, and the profile secret was replaced afterwards. If the release build shows no iCloud sync switch, delete the iCloud sync parts of the description (replace them as shown there), the review notes and [the landing page](../site/landing.md).
3. **Kids Category.** Apple allows words that say the main audience is children only in the Kids Category (guidelines 2.3.8 and 5.1.4, verify). So no block below says "kids", "children" or an age, and the checker enforces that outside the review notes. If the owner enters the Kids Category, add the sentence under [Kids Category](#kids-category-and-childrens-rules).
4. **The addresses are not live.** See [URLs](#urls-and-other-fields). The About screen of the app must open the same privacy address.

## Name

<!-- store-field: name -->
```text
Heart Boom Maths
```

| Candidate | Note |
|---|---|
| Heart Boom Maths | The chosen name. Availability in the trademark registers is **unchecked and is a human task** (an earlier name was taken) |
| Heart Boom Math | United States spelling, if the listing is localised for that store |
| Heart Boom Sums | Fallback if the first is unavailable |

The name under the icon comes from `HEART_BOOM_MATHS_DISPLAY_NAME`.

## Subtitle

<!-- store-field: subtitle -->
```text
Add and subtract with a timer
```

## Promotional text

<!-- store-field: promotional-text -->
```text
Answer the sum before the heart bomb pops into stars. A free mental arithmetic game with 12 levels and endless mode. No ads, no purchases and no accounts.
```

## Description

<!-- store-field: description -->
```text
Heart Boom Maths is a free mental arithmetic game. Add and subtract against a timer. If the time gets to zero, the heart bomb pops into a burst of stars.

HOW TO PLAY

1. Read the sum, for example 8 + ? = 13.
2. Tap the correct answer. There are 4 answers.
3. Answer 10 sums to complete the level.

A correct answer gives you points and a coin, and it adds time. A wrong answer removes 3 seconds, and the game shows you the correct answer.

THE GAME

- 12 levels. The first level adds numbers up to 5. The last level uses numbers up to 1,000.
- Addition, subtraction, missing numbers, and sums with 3 or 4 numbers.
- Endless mode after level 12.
- More points for correct answers one after the other.
- Hints. A hint costs 2 coins and removes 2 wrong answers. You get coins when you play. You cannot buy them.
- As many as 4 players on one device, each with their own coins and best score.
- A top 10 list of the best scores.
- The game pauses and saves when you leave it.

PLAY WITH THE SOUND OFF

Each sound also has a picture on the screen. Colour is never the only signal. You can turn off the sound effects and the music.

NO ADS AND NO PURCHASES

The game has no ads, no purchases, no accounts, no chat and no notifications. It sends no data to us. You can play without an internet connection. An adult must pass a parental gate before a link opens.

ICLOUD SYNC

The game saves names and scores on your device. An adult can turn on iCloud sync, which is off until then. It puts a copy of the players and the top 10 in your own iCloud account, so that your devices show the same data. We cannot see it.

OPEN SOURCE

You can read the source code of the game at github.com/iainchesworthlabs/heart-boom-maths.
```

If the release build has no iCloud sync, replace the `ICLOUD SYNC` heading and its paragraph with this:

<!-- store-field: no-icloud-replacement -->
```text
YOUR DATA

The game saves names and scores on your device.
```

Add this paragraph only if Game Center works in the release build and is allowed at the chosen rating:

<!-- store-field: game-center-addition -->
```text
GAME CENTER

An adult can turn on Game Center in Settings, which is off until then. The game then sends one number, your score, to a Game Center leaderboard.
```

## Keywords

<!-- store-field: keywords -->
```text
math,sums,mental,arithmetic,addition,subtraction,number,quiz,school,practice,numeracy,brain
```

The words of the name and subtitle are not repeated, because Apple searches those already (verify).

## What's New (version 1.0)

App Store Connect may not show this field for a first version (verify).

<!-- store-field: whats-new -->
```text
This is the first version of Heart Boom Maths.

- 12 levels of addition and subtraction, then endless mode.
- Coins, hints and a top 10 list.
- As many as 4 players on one device.
```

## Review notes

<!-- store-field: review-notes -->
```text
No sign-in is necessary, and there is no demo account.

Build number: [OPEN: the number of the build that you submit]

HOW TO PLAY

1. Tap PLAY. Level 1 starts.
2. Tap the correct answer. Answer 10 sums to complete the level.
3. Tap the pause button to see RESUME and QUIT.
4. On the title screen, tap the gear button to open Settings.

PARENTAL GATE

The screen ASK A GROWN-UP shows a number in words, for example "three hundred and forty-two". Type it in digits (342). Then tap OPEN, TURN ON or REMOVE.

The gate protects these items:

- The links "Privacy policy" and "Source code" on the ABOUT screen, which you open from Settings.
- The Game Center switch in Settings.
- The iCloud sync switch in Settings.
- The REMOVE button on the WHO'S PLAYING screen. To open that screen, tap the player card on the title screen.

NETWORK AND DATA

The game makes no network requests of its own. It has no ads, analytics, crash reports, purchases, accounts, chat or notifications.

GAME CENTER

Game Center is off by default. When it is on, the game sends one number, the final score. It does not read the name, picture or friends of the player.

[OPEN: the leaderboard identifier is a placeholder. Fix this before you submit, then delete this line.]

ICLOUD SYNC

iCloud sync is off by default. It uses the iCloud key-value store of the Apple Account on the device, for the players and the top 10. We cannot access this data. The switch shows only when the device is signed in to iCloud.

CONTENT

The bomb is a cartoon heart. When the timer gets to zero, it pops into a burst of stars. No person or animal gets hurt.
```

## Screenshot captions

One caption for each screen of the [shot list](#screenshots), in the same order.

<!-- store-field: screenshot-captions -->
```text
1. Answer before the heart bomb pops.
2. Correct answers in a row give more points.
3. In the last 10 seconds, the timer turns red.
4. The time that is left becomes points.
5. Put your name in the top 10.
6. Up to 4 players can use one device.
```

## Categories

| | Suggestion | Note |
|---|---|---|
| Primary | Games | Owner decides between Games and Education |
| Secondary | Education | Owner decides |

If the app enters the Kids Category, a Kids subcategory is also chosen.

## URLs and other fields

| Field | Value |
|---|---|
| Privacy policy URL | `https://iainchesworthlabs.com/heart-boom-maths/privacy/` (the [privacy policy](../privacy.md); not live yet) |
| Support URL | `https://iainchesworthlabs.com/heart-boom-maths/support/` (the [support page](../support.md); not live yet) |
| Marketing URL | Optional. `https://iainchesworthlabs.com/heart-boom-maths/` (not live yet) |
| Copyright line | Owner to supply (the repository files say "Iain Chesworth Labs contributors") |
| Price | Free |
| Trader status | Apple asks developers who distribute in the European Union to declare whether they are a trader, and shows contact details publicly if so. Owner to decide and supply (verify) |

## Age rating questionnaire

The goal is the lowest rating, 4+. Apple's questionnaire and rating levels change from time to time, so treat the topics as a guide and answer the questions as they appear (verify).

| Topic | Answer | Why |
|---|---|---|
| Cartoon or fantasy violence | None | The bomb pops into a star burst. No character is harmed and nothing is shown that is frightening. **This is the answer most likely to be challenged**, so the review notes describe the art. If Apple's questionnaire will not accept None, the 4+ target needs a decision from the owner |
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

## App Privacy ("nutrition label")

Answer **Data Not Collected**. The game has no analytics, advertising or accounts, and the app makes no network requests of its own, so no data is sent to the developer.

Check these points (verify):

- Game Center. The game sends a score to Apple's own service, only when a grown-up turns the switch on. Confirm with Apple's definition of "collect" that this need not be declared. If it must, the likely answer is Gameplay Content, not linked to the user, not used for tracking. If score submission is removed (`NullScoreService` everywhere), there is nothing to declare.
- iCloud sync. The data stays in the person's own iCloud, where the developer cannot reach it, which on Apple's definition is not collected. Apple's page does not name iCloud, so the owner confirms this ([iOS](../ios.md)).

Tracking: No. Required-reason APIs: confirm in the Xcode privacy report that the build, including Qt's own privacy manifest, lists no tracking domains (verify).

## Kids Category and children's rules

Entering the Kids Category is a separate decision (see [Compliance](../COMPLIANCE.md)). Points that apply if the owner enters it (verify against Apple's current Kids Category text):

- An age band is chosen at submission (Apple offers bands such as 5 and under, 6 to 8 and 9 to 11). The game is for 5 to 12, so the owner decides which band to declare.
- A parental gate in front of any link out, purchase or permission request. The game has one, on every link out, the Game Center switch, the iCloud sync switch and removing a player. Apple may judge the form too easy (risk in [Decisions](../DECISIONS.md)).
- No third-party analytics or advertising. The game has none.
- A privacy policy, linked from the listing and from the app.
- Confirm whether Game Center is allowed in the Kids Category. If not, remove score submission.

In the Kids Category only, this sentence goes after the first sentence of the description:

<!-- store-field: kids-category-addition -->
```text
It is for children from 5 to 12 years old.
```

## Export compliance

Encryption: the game uses no encryption beyond what the operating system provides. `ITSAppUsesNonExemptEncryption` is `false` in the property list. Before answering, confirm that the final binary links no TLS or crypto library of its own, such as one pulled in by a Qt networking module (verify).

## In-app purchases and advertising

None. There is no store code, no ad code, no subscription and no way to buy coins.

## Screenshots

Boards are named only by identifier. Use a made-up nickname such as ACE in any top 10 or player card shown, never a real name. Show a muted game at least once, to show the visual cues.

| Order | Screen | Board |
|---|---|---|
| 1 | Playing a question with the heart bomb and four tiles | One of CP2 to CP5 or CP13 |
| 2 | A streak with the multiplier flame | One of CP2 to CP5 or CP13 |
| 3 | The last ten seconds, the alert state | One of CP2 to CP5 or CP13 |
| 4 | Level complete with the points breakdown | CP6 |
| 5 | The top 10 | CP12 |
| 6 | The title screen, with the player card | CP1 |

The owner picks which of CP2 to CP5 and CP13 shows each play moment. The Settings screen (CP14) and the About screen (CP15) are not needed.

| Device | Size to supply | Note |
|---|---|---|
| iPhone | The largest required size, currently 6.9 inch (verify the pixel size) | Portrait |
| iPad | The 13 inch size (the app supports iPad) (verify) | Use the regular layout, boards CP9 and CP10 |

Screenshots come from the real app, not from the boards.
