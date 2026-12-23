# Writing style

The public copy and the project documents follow the writing rules of ASD-STE100, Simplified Technical English, as far as this page says. It is not certified, and it is not proved to conform: the STE dictionary is a licensed document that is not in this repository. Get the current issue from [asd-ste100.org](https://www.asd-ste100.org/).

The rules and the checker come from `virtual-serial-studio`, with the semicolon and filler-word rules of `cubeulator`.

## Which text

| File | What is checked |
|---|---|
| [`privacy.md`](privacy.md) | The whole page |
| [`support.md`](support.md) | The whole page |
| [`site/landing.md`](site/landing.md) | The whole page |
| [`index.md`](index.md) | The whole page: the words of the landing page, as it is built, with the alt text of its pictures. Not its front matter |
| [`store/app-store.md`](store/app-store.md) | The blocks that go into App Store Connect (each follows a `store-field` comment), and the limits of the fields |
| The other documents: `*.md`, `docs/**/*.md` and `changelog.d/*.md` | The whole file. The words that only the public copy cannot use (`PUBLIC_ONLY` in the script) are permitted |
| `CHANGELOG.md` and this page | Nothing. The first comes from the fragments, and this page quotes the forbidden words |

The script does not check the text in the game (`apps/game/qml/` and `level_text.cpp`), but the same rules apply to it. A label can be a fragment. The slogan "10 sums. 60 seconds. Beat the bomb!" is an exception: it stays as it is.

## Checked by script

`python3 tools/ci/check_ste.py` (also part of `tools/ci/precheck.py`):

- A sentence has 25 words or fewer. A step (an item of a numbered list) has 20 words or fewer.
- A paragraph has 6 sentences or fewer.
- No contractions.
- No progressive tense ("is running") and no perfect tense ("has finished"). The script finds the usual forms only.
- No would, could, might, should, shall or may. Use must, can, will or an `if` clause.
- No e.g., i.e., etc., vs, via or and/or. No semicolon and no long dash.
- None of the words and phrases of `AVOID` in the script, which says what to write instead.
- App Store: each field is there and within its limit.

A label that the game shows, quoted exactly, goes in `tools/docs/ste_exceptions.json` with the reason. Sentence and paragraph length have no exceptions.

## Checked by a person

The script cannot test these. The writer and the reviewer do.

1. Use one word for one thing, with one meaning and one part of speech.
2. Use the active voice. In a step, always use it.
3. Write one instruction in each step, and start it with the verb. Put the condition first.
4. Write one topic in each paragraph, with the most important sentence first.
5. Use the articles a, an and the. Keep the word "that" in a relative clause.
6. Do not use an -ing word as a verb or a noun, except in a technical name.
7. Do not write a noun cluster of more than three words.
8. Do not use idioms, humour or figures of speech.
9. Write numbers as numerals.
10. Put a warning before the step that it applies to.
11. Every claim is true of the build that ships. Check it against [`SPEC.md`](SPEC.md) and the code.

## Not checked

Whether each word is in the STE dictionary, with the approved meaning and part of speech. Only a person with the dictionary, or a licensed STE checker, can do that.

## Technical names

These stay as they are, whether or not the dictionary has them.

- Products and platforms: Heart Boom Maths, Iain Chesworth Labs, App Store, iPhone, iPad, iOS, iPadOS, Apple Account, Apple Games, iCloud, iCloud Backup, Game Center, Android, GitHub, Chrome, Edge, Firefox, Safari, Screen Time, Downtime, Family Link, Digital Wellbeing, COPPA, GDPR, GPL-3.0-or-later.
- The game: Best score (the name of the Game Center leaderboard), heart bomb, star burst, burst of stars, timer, level, sum, answer, tile, coin, hint, points, endless mode, top 10, player, player card, parental gate, iCloud sync, haptics, title screen, gear button.
- Labels on screen, written as the game shows them: PLAY, NEW GAME, CONTINUE, RESUME, QUIT, ADD PLAYER, REMOVE, OPEN, TURN ON, ABOUT, Settings, Sound effects, Music, Privacy policy, Source code, ASK AN ADULT, PLAYERS, PLAY AGAIN, NEXT LEVEL, COMPLETE, BE FAST, THE ANSWER IS, ENDLESS MODE, BOOM, "10 sums. 60 seconds. Beat the bomb!" (the line on the title screen).
- Technical verbs: tap, add, subtract, solve, practise, pop (the heart bomb), download, install, upload, sync, delete, back up, sign in.

## Other choices

- Spelling is Australian English: colour, licence (noun), maths. The App Store keyword `math` is for searches from the United States.
- Say "adult", not "grown-up". Say "sum" for one question.
- The landing page sells a game. Keep it warm with short, full sentences, "you", real sums and questions to the reader. All the rules above apply.
- A label that the game shows can be a fragment or an idiom. Use it only as a quotation of the screen.
- Do not say who designed the game, and say nothing about any particular child.
