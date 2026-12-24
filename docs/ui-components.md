# UI components

The screens are QML in `apps/game/qml/`. They are one static QML module (`HeartBoomMaths`) in the `heart_boom_maths_app` library, so the program and the `ui` tests load the same files. The controller is the module's one C++ type that screens
read (`GameController`, uncreatable). A screen declares it as `required property GameController game` and the shell gives it to them. `AnswerFeedback` is the second C++ type. Navigation is in `AppShell.qml` only.

Every component below has an `objectName` on the parts a test reads. Sizes are in logical pixels. Colours, outline widths,
radii, the hard offset shadow and the two fonts come from the `Theme` singleton and nowhere else.

## Foundation

| Component | Properties | Notes |
|---|---|---|
| `Theme` (singleton) | Colours: `background`, `halftone`, `ink`, `red`, `blue`, `green`, `orange`, `heartPink`, `white`, `metal`, `rope`, `coin`, `disabledFill`, `disabledText`. Sizes and fonts: `outlineSmall`, `outlineLarge`, `radiusSmall`, `radiusLarge`, `shadowSmall`, `shadowLarge`, `displayFont`, `bodyFont`, `fontsReady`, `crossedSeven`, `compactMaxWidth` | `sizeClassFor(width)` returns `compact` below 600 and `regular` from 600. The text helpers are `formatTime`, `formatNumber`, `operatorGlyph` and `bitCount`. The fonts load from `qrc:/heart_boom_maths/fonts/`, and `fontsReady` reports it. If `crossedSeven` is true (the default is false), both fonts change to the HBM Display and HBM Body copies. Their 7 has a crossbar. The screens do not change |
| `HalftoneBackground` | `gridSize` (12), `dotRadius` (1.6) | The yellow page with its dots. Draws once per size |
| `ComicCard` | `fillColor`, `borderColor`, `borderWidth` (5), `radius` (22), `shadowOffset` (8, 0 for none), `dashed`. Children go inside the outline | White card with the ink outline and hard shadow |
| `DashedBox` | `lineColor`, `lineWidth`, `radius`, `fillColor`, `dashPattern` | Rounded box with a dashed outline inside its bounds. The `?` slot and a removed tile's ghost |
| `ComicButton` | `text`, `accessibleName`, `variant` (`primary` blue, `danger` red, `secondary` white), `pixelSize`, `letterSpacing`, `displayLabel`, `borderWidth`, `radius`, `shadowOffset`, `horizontalPadding`, `fillColor`, `textColor`. Signal `clicked`. Children are drawn inside (an icon) | Tap, click, Return, Enter and Space. Takes keyboard focus with a ring. Accessible role button with a name. Implicit size is never below 44. A disabled button turns grey. A press asks `Haptics.tap()` for a light tick unless `hapticTap` is false (the hint) |
| `Badge` | `text`, `fillColor`, `textColor`, `borderColor`, `borderWidth` (0 for none), `radius`, `dashed`, `shadowOffset`, `pixelSize`, `letterSpacing`, `horizontalPadding`, `verticalPadding`. Children are drawn inside | The multiplier, ENDLESS, `-3 s`, `+5 s` |
| `CoinWallet` | `value`, `delta` (signed, 0 hides it), `coinSize`, `pixelSize`, `deltaPixelSize`, `borderWidth`, `radius`, `plain` (false) | The coin count. A change shows beside it with its sign. `plain` leaves out the pill (fill and outline) for a card that has its own: the title's player card |
| `StarBurst` | `text`, `subText`, `outerColor`, `innerColor`, `textColor`, `subTextColor`, `textSize`, `subTextSize`, `letterSpacing`, `padding` (4), `spikes`, `valleyDepth`, `innerShare`. Read-only `fitScale`, `fitsInside` | Spiky outer polygon and white inner polygon. The text shrinks to stay inside the inner polygon with the padding and never grows past its nominal size |
| `SparkStar` | `fillColor`, `strokeColor`, `strokeWidth`, `width` | The star at the burning end of the fuse |
| `ArrowIcon`, `PauseIcon`, `GearIcon` | `color`, size | Drawn because the fonts have no such glyphs |

## Play

| Component | Properties | Notes |
|---|---|---|
| `HeartBomb` | `secondsLeft`, `alert`, `boom`, `size` (120). Read-only `stateName` | Calm: pink, black numerals. Alert: red, white numerals, tilt and shake, speed lines, bigger yellow spark. Boom: a star burst pops. Drawn on a 120 grid |
| `FuseBar` | `fraction`, `alertFraction`, `alert`, `lostFraction`, `secondsLeft`, `borderWidth`, `zoneBorderWidth`, `stripePeriod`, `starSize` | Shrinks with the time. The alert zone is striped. The alert turns it red. `alertFraction` comes from the controller's `alertTicks` and `ticksTotal`, so endless levels get their own share. Accessible progress bar |
| `QuestionCard` | `parts`, `slotValue`, `fontSize`, `multiLineFontSize`, `slotWidth`, `slotHeight`, `slotBorder`, `slotRadius`, `partSpacing`, `rowSpacing`. Read-only `multiLine`, `contentHeight`, `spoken` | Operators in blue, dashed red `?` slot. More than five parts read on two lines. A line that is too wide shrinks. `slotValue` fills the slot green |
| `AnswerTile` | `value`, `look` (`normal`, `wrong`, `right`, `dimmed`, `gone`), `interactive`, `fontSize`, `borderWidth`, `radius`, `shadowOffset`, `badgeSize`. Signal `tapped` | Wrong: red, tilted, shakes, cross badge. Right: green, bigger, pulses, tick badge. Gone: fades, drops, dashed ghost. Only `normal` takes taps |
| `AnswerGrid` | `values`, `looks`, `interactive`, `metrics`. Signal `answered(position)` | Four tiles in 2 by 2 or one row |
| `FeedbackTag` | `text`, `tone` (`wrong`, `right`, `alert`), `pixelSize`, `borderWidth`, `shadowOffset` | The tilted caption: THE ANSWER IS 19, +10, BE FAST |
| `PlayHeart`, `PlayFuse` | Heart and fuse with the `-3 s` flash and the `+5 s` tag | |
| `PlayStats` | `points`, `multiplier`, `multiplierBefore`, `wallet`, `walletDelta`, `plainPoints` | Points, multiplier badge (red `x2!`, plain `x1`, dashed `x2 -> x1` while falling) and wallet |
| `PlayTopBar` | `level`, `endless`, `questionNumber`, `questionsPerLevel`. Signal `pauseClicked` | |
| `PlayHint` | `cost`, `used`, `removedCount` | A `ComicButton` that reads `HINT - 2 COINS`, goes grey, and after use says `HINT USED - 2 TILES REMOVED` |
| `PlayMetrics` | `mode` (`compact`, `portrait`, `landscape`) | Every measurement of the three arrangements |
| `PlayScreen` | `game`, `feedback`. Read-only `mode`, `alertShown`. Signal `streakStepped` | The play screen. Draws held feedback from `AnswerFeedback` and everything else from the controller. It does not draw the red alert frame or the streak flash: it says `alertShown` and `streakStepped`, and `AlertFrame` draws them over the whole window |
| `AlertFrame` | `alert`, `unsafeBottom`. Read-only `roundedScreen`, `lineWidth`, `cornerRadius`. Function `flash()` | The red frame that pulses in the last 10 seconds (`alertEdge`). It is one transparent `Rectangle` with a border. Also the white flash of a multiplier step (`streakFlash`). It fills the window, outside the safe area. So on a phone both reach the real edge, but the play screen stays inside the safe area. The frame is one thin line with the same width on every side. Its outer edge is the window's edge, and it does not grow with the safe-area margins. Qt does not report a screen's corner radius, so the bottom margin sets the corners. With no bottom margin (a desktop window, a browser, a square screen), the corners are square, with the 8 pixel line of board CP3 (`Theme.alertLine`). With a bottom margin (the home indicator of a rounded screen), the outer corners are round. The radius is `Theme.alertCornerCompact` on a phone-sized window and `alertCornerRegular` on a tablet-sized one. The line is the wider `alertLineRounded`, so that the screen's own corners do not cut it. Neither item is enabled or takes a tap |
| `AppRoot` | `game` | What the window shows: `SafeAreaFrame` with `AppShell` inside, and `AlertFrame` over it. The shell's `alertShown` and `streakStepped` control the frame. `Main.qml` is only the `Window` around it, so the `ui` tests load the same composition. They use `app_root()` in `ui_support`, with `SafeArea.additionalMargins` in place of a phone's margins |
| `PauseOverlay` | `game`, `showSettings` (false). Signal `settingsRequested` | The pause screen over the play screen. The shell turns the gear on and opens Settings from it |
| `Placeholder` | `title`, `subtitle`. Children are the buttons | Marked in its own comment as a stand-in. Each real screen replaces its use in `AppShell.qml` |

## Title, Settings, About and the parental gate

A child or an adult uses these four screens around the game. Each shows only the data that it reads from the controller. The saved run's caption, the build line and the number of the gate all come from `GameController`.

| Component | Properties | Notes |
|---|---|---|
| `TitleScreen` | `game`. Signals `top10Requested`, `settingsRequested`, `playersRequested` | The player card, the heart bomb in its burst, the name card, the tagline, TOP 10 and the gear. Also PLAY, or CONTINUE and NEW GAME when `hasSavedRun`. The player card (`playerChip`) replaces board CP1's BEST and coin pills. It is one white button across the top, with the outline and hard shadow of the other cards. The first line has `playerName` and a down chevron. The second line has BEST with the best score (`bestScoreValue`) and the coins (`walletPill`, a plain `CoinWallet`). It emits `playersRequested`. Its accessible name gives the current player, the best score and the coins, and says that it changes the player. The card is 24 taller than the pills. The column takes that from its top margin and from the gap above the hero. So all the items below stay where board CP1 has them. The line under the buttons is one of three. It is the saved run (`Saved game: level 5, 0:31 left`, from `savedRun`), the calm line after a failed CONTINUE, or the usual promise. The tagline's numbers are `firstLevelQuestions` and `firstLevelSeconds` |
| `ScreenFrame` | `title`, `titleSize`, `titleSpacing`, `backName`, `designHeight`, `columnSpacing`, `escapeEnabled`. Read-only `unit`, `contentWidth`. Children go in the body. Signal `backClicked` | The page that opens over another: dotted background, back button with the title, body column. The back button, the Escape key and the Android back key all say `backClicked`. `unit` scales the boards' 342 wide column to the window (up to 480 wide) and shrinks it when the window is short |
| `SettingsScreen` | `game`. Signal `aboutRequested` | `SettingRow` for Sound effects and Music. Haptics only when `hapticsAvailable`. Game Center only when `gameCenterAvailable`. iCloud sync (`cloudSyncRow`, with the `CloudIcon`, under Game Center) only when `cloudSyncAvailable`. Its note has two lines, "Players on all devices" and "Ask an adult first". ABOUT. The build line (`versionText`). Its content height grows by a row for Haptics and one for iCloud sync, so a short window shrinks it |
| `CloudIcon` | (an icon, drawn on a 28 grid) | A blue cloud in the ink outline of the other Settings icons, the mark of the iCloud sync row |
| `SettingRow` | `title`, `hint`, `checked`, `switchObjectName`, `unit`. The icon is the child. Signal `toggleRequested` | A white card with an icon, a title, a line under it and a `ComicSwitch`. A note can use a second line, and is cut after that |
| `Haptics` (singleton) | `controller`. Function `tap()` | The controls' way to `GameController::tap()`. `AppShell` sets the controller. See [Haptics](haptics.md) |
| `HapticsIcon` | | A phone with a buzz on each side, the mark of the Haptics row |
| `ComicSwitch` | `checked`, `accessibleName`. Signal `clicked` | Shows the state three ways: the word ON or OFF, the side the knob is on, and the track colour. It does not flip itself: the screen decides, because Game Center waits for the gate. Accessible check box with its state. Space, Return and Enter work |
| `RowButton` | `label`, `hint`, `arrow`, `hintPixelSize`, `unit` (and the `ComicButton` properties) | A button with its label at the left and a small line or an arrow at the right |
| `AboutScreen` | `game`. Signal `backClicked` | Version, the support address (text, not a link), revision, branch, build date and the font licences. Four rows: Licence and Third-party notices open a `TextViewer` over About. Privacy policy and Source code call `requestLink` with `privacyPolicyUrl` and `repositoryUrl`, so the gate comes first. Five taps on the version show a fifth row, Developer, which calls `requestDeveloper` |
| `DeveloperScreen` | `developer` (the `DeveloperModel` of the controller). Signal `backClicked` | The switches of the profiler, its status and the address for a viewer ([Profiling](profiling.md#the-developer-page)) |
| `TextViewer` | `text` (a `ScreenFrame`) | A white card with a scrolling text: finger, wheel, arrow keys, Page Up and Down, Home and End. The bar shows where the reading is |
| `PlayersScreen` | `game`. Signal `nameRequested(playerId, isNew)`. (a `ScreenFrame`) | PLAYERS. One card per entry of `players`: a tick in a ring (empty for the others), the name, the best score and the coins. The current player has a blue card with a PLAYING tag. The card is a `ComicButton` that calls `selectPlayer`. NAME or RENAME (`nameRequested`) and REMOVE (`requestRemovePlayer`, hidden when `canRemovePlayer` is false) are drawn over its lower edge. ADD PLAYER (`addPlayer`, then `nameRequested`) shows while `canAddPlayer`. The layout is made for `maxPlayers` cards. Object names: `playerCard`, `playerSelect`, `playerTick`, `playerName`, `playingTag`, `playerBest`, `playerCoins`, `renameButton` and `removeButton`, each with the place in the list, and `addPlayerButton`. There is no board for it or for the chip (DECISIONS, P8) |
| `ParentalGateScreen` | `game`. (a `ScreenFrame`) | The number in words, a display, a keypad (1 to 9, 0, DEL), CANCEL and OPEN. OPEN is TURN ON for Game Center and for iCloud sync. It is REMOVE for a player, and the prompt gives the name from `gatePlayerName`. OPEN is grey until `gateMatches(typed)`. Three digits that are not the number are immediately a wrong answer, with or without Return. So nobody can find the number one digit at a time. A mark and the words `Not that number. Here is a new one.` show, and the controller deals a new number. Return on fewer digits does nothing. A hardware keyboard types, deletes (Backspace) and submits (Return) |

Navigation for these is in `AppShell.qml`: `pages` is a stack (`settings`, `about`, `top10`, `players`, `playerName`, `developer`). These functions change it: `showSettings()`, `showAbout()`, `showTop10()`, `showPlayers()`, `showPlayerName(id, isNew)` and `back()`. The shell adds `developer` when the gate for it is passed.

Any change of the game's state empties it, so a page never stays after its game. The pause screen's gear opens Settings and returns to the pause screen. The gate is on top of everything while `gateActive`. `top10Page` in the shell holds the place of the leaderboard screen.

`HeartBomb` has two more properties for these screens. `showSeconds` is false on the title and About, where the bomb is a picture. `face` is the eyes and smile of the title. `CoinWallet.displayNumerals` sets the count in the heading font.
## Result and score screens

All of them use `ScorePage`, whose content column is 342 wide at `unit` 1 (the phone boards). `unit` grows with the window up to a column of `maxWidth`, and becomes smaller when the window is short. Every size inside a screen is a number times `unit`, so nothing is cut off. None of them calculates a rule. They show what the controller gives.

| Component | Properties | Notes |
|---|---|---|
| `ScorePage` | `designHeight` (the content's height at unit 1), `maxWidth` (480), `topMax`, `reservedBottom`, `columnSpacing`. Read-only `unit`, `columnWidth`, `compact`. Children go in the column | Halftone page and one centred column. A phone's content starts `topMax` from the top, a wider window centres it |
| `StatRow` | `label`, `value`, `textColor`, `pixelSize`, `display` (Bangers for a total). Children sit between label and number | A line of a score card. Its two texts are `<objectName>Label` and `<objectName>Value` |
| `CoinCard` | `text`, `note`, `coinSize`, `pixelSize`, `notePixelSize`, `borderWidth`, `radius`, `shadowOffset`, `centered` | The white card with a coin: `+17 COINS` and the wallet, `+1,000 COINS`, `WALLET 61 saved` |
| `LevelClearScreen` | `game` | CP6. Rows from `game.levelClear`: answer points, a PERFECT LEVEL row only when perfect, time bonus, LEVEL POINTS. Then the coins card, NEXT LEVEL and the next-up line. `levelClear.complete` is false when the level came back from a saved run. Then the screen does not show the answer points, and the total row is SCORE |
| `WinScreen` | `game` | CP8. The bonus card reads `+1,000 COINS` from `game.winBonus`, or `BONUS PAID BEFORE` when the core paid nothing. ENDLESS MODE and FINISH |
| `GameOverScreen` | `game`. Signals `top10Requested`, `homeRequested` | CP7. The BOOM! burst shows only for `endReason` Bomb. NEW BEST! tags the best-score row after a saved best. NEW COINS is left out after CONTINUE. PLAY AGAIN calls `startGame()` |
| `NameEntryScreen` | `game`, `name`, `keyboardMode` (`auto`, `on`, `off`), `forPlayer`, `playerId`, `initialName`, `burstText`, `skipText`. Read-only `keyboardShown`, `canSave`. Signals `saveStarted`, `finished` | CP11. The same screen names a player (`forPlayer`, from PLAYERS, objectName `playerNameScreen` in the shell). Then it has no score card, and the field starts with `initialName`. SAVE calls `renamePlayer(playerId, name)`. The second button (`skipText`: SKIP or CANCEL) does not change the name. Both emit `finished` and the shell goes back. The field is drawn, and a hardware keyboard or `NameKeyboard` types in it. Every character goes through `game.normaliseName`, and SAVE through `game.canSaveName`. So the screen holds no letter set and no length. `auto` shows the keyboard in a compact window, on iOS and Android and after a touch |
| `NameKeyboard` | `lettersEnabled`, `rows`. Signals `letterTyped`, `deleteTyped` | A to Z, SPACE and DEL in the grey area the board reserves for a keyboard |
| `Top10Screen` | `game`, `highlightRank`, `playText`. Signals `backRequested`, `playRequested` | CP12. One `ScoreRow` per entry, an empty-list card, a back arrow and the play button |
| `ScoreRow` | `rank`, `name`, `scoreText`, `highlighted`, `unit` | Medal for the first three, a plain number after. The highlighted row is blue with white text and a NEW tag |
| `ChevronIcon` | `color`, `strokeWidth` | The back arrow, drawn |

`StarBurst` also takes `textRotation` (the lean of the title in degrees) and centres a title of more than one line.

### Navigation of these screens

`AppShell` shows the name screen when the core is in game over with `nameEntryPending`. After SAVE or SKIP, it shows the game-over card.

Two screens are not core states: the Top 10, and Title after HOME on the game-over card. So the shell keeps an `overlay`, and clears it when the core's state changes. The screens call `showTop10()`, `closeTop10()` and `showTitle()`. The Title's TOP 10 button, the game-over card and SAVE call the first.

The Top 10 marks the new entry only directly after the game that earned it. A player with a name has no name screen, so the controller saves the score immediately (`scoreSavedAtOnce`). Then the shell sets `top10Due`. It opens the Top 10 page when the game-over card is due, after the hold of the boom. SAVE goes to the same place.

## AnswerFeedback

The core deals the next question immediately after an answer, so the app layer holds the look of a correct or wrong answer.
`GameController.answered` keeps the question as it stood when the child tapped (parts, tiles, removed tiles, the tapped and the correct tile).

`AnswerFeedback` (`kind`: `None`, `Right`, `Wrong`, `Boom`) holds it for `rightHoldMs`, `wrongHoldMs` (1 s) or `boomHoldMs`. Then it clears. It never pauses the core, and the play screen ignores taps while a look is held. After the last answer of a level, or after the boom, the shell keeps the play screen until the hold ends.

## Size classes and arrangements

`compact` is a phone in portrait: a 2 by 2 grid of tiles at least 96 high. `regular` is wider than 600. Its `portrait` (a tablet) makes the same arrangement larger. Its `landscape` (width at least height) moves the stats into a left panel and puts the four tiles in one row. The class follows the window, so a desktop window with a new size changes the arrangement during play.
