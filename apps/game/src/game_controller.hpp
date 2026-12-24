// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include "developer_model.hpp"
#include "heart_boom_maths/profile.hpp"
#include "heart_boom_maths/save_data.hpp"
#include "heart_boom_maths/save_manager.hpp"
#include "heart_boom_maths/save_store.hpp"
#include "heart_boom_maths/session.hpp"
#include "heart_boom_maths/tuning.hpp"
#include "parental_gate.hpp"
#include "services/audio_service.hpp"
#include "services/build_info.hpp"
#include "services/clock.hpp"
#include "services/cloud_store.hpp"
#include "services/haptics_service.hpp"
#include "services/link_opener.hpp"
#include "services/save_quarantine.hpp"
#include "services/score_service.hpp"
#include "tick_driver.hpp"

#include <QList>
#include <QObject>
#include <QString>
#include <QStringList>
#include <QTimer>
#include <QVariantList>
#include <QVariantMap>
#include <cstdint>
#include <functional>
#include <optional>
#include <string>

namespace heart_boom_maths::game
{

/// How often the tick driver looks at the clock while a level plays: half a tick at 20 ticks a second. The driver, not
/// this interval, decides how many ticks that is.
inline constexpr int TICK_POLL_INTERVAL_MS = 25;

/// A tap on an answer tile is ignored for this long after a level starts or the pause screen closes. The buttons that
/// start a level (PLAY AGAIN, NEXT LEVEL, RESUME) sit over the tile grid of the next screen, so a second tap meant for
/// the button would otherwise answer the first question wrong. An app-layer comfort value, not a game rule: the core
/// never sees it, and the clock keeps running. To be judged on a device and adjusted there.
inline constexpr std::int64_t TILE_GUARD_NS = 300'000'000;

/// How many missed sums the look-again page shows: as many as fit a phone with their pictures. The newest are kept.
inline constexpr qsizetype LOOK_AGAIN_SUMS = 3;

/// What the controller is handed. It uses them and owns none of them; they must outlive it.
struct GameServices
{
    SaveStore* store = nullptr;
    SaveQuarantine* quarantine = nullptr; // optional: without one a damaged save cannot be moved, so nothing is saved
    AudioService* audio = nullptr;
    ScoreService* scores = nullptr;
    HapticsService* haptics = nullptr; // optional: a null service is the same as a device that cannot
    LinkOpener* links = nullptr;
    Clock* clock = nullptr;
    CloudStore* cloud = nullptr;         // optional: none is the same as a device that cannot sync (NullCloudStore)
    DeveloperModel* developer = nullptr; // optional: without one there is no way in to the Developer page
};

struct GameOptions
{
    const Tuning* tuning = &Tuning::defaults();
    std::uint64_t session_seed = 1;

    /// Where the parental gate gets the seed of each challenge. Empty means the system random generator. Tests set it
    /// to a fixed list so the number to type back is known.
    std::function<std::uint64_t()> gate_seed_source;

    /// Where the 64 random bits come from that become this device's id, and the id of a player the save needs and does
    /// not have. Empty means the system random generator. Tests set it to a fixed value so the ids are known.
    std::function<std::uint64_t()> id_source;

    /// How long answer taps are ignored after a level starts or the pause screen closes. Tests that tap straight away
    /// set it to 0.
    std::int64_t tile_guard_ns = TILE_GUARD_NS;
    BuildInfo build_info = BuildInfo::current();

    /// Options with a random session seed, for the real app.
    [[nodiscard]] static GameOptions with_random_seed();
};

/// The one object the screens talk to. It owns the game session, the save data and the tick driver, and it is the only
/// holder of the clock. A screen reads properties and calls the invokable commands; it never works out a rule. The
/// controller draws nothing and loads no QML.
///
/// Every property mirrors session.view() or the save data. Each has its own change signal, emitted only when the value
/// changed. A signal per core event tells a screen what just happened (for the visual twin of a sound).
class GameController final : public QObject
{
    Q_OBJECT

    // The core's session state.
    Q_PROPERTY(State state READ state NOTIFY stateChanged FINAL)

    // How the game on screen is played, from the last start or CONTINUE. `timed` is false in Calm: a screen then draws
    // no timer, points or multiplier. startLevel is the level it began at, 0 before the first game.
    Q_PROPERTY(Mode mode READ mode NOTIFY levelChanged FINAL)
    Q_PROPERTY(World world READ world NOTIFY levelChanged FINAL)
    Q_PROPERTY(bool timed READ timed NOTIFY levelChanged FINAL)
    Q_PROPERTY(int startLevel READ start_level NOTIFY levelChanged FINAL)

    // The level on screen. questionsPerLevel is 0 in Rush, which has no fixed number.
    Q_PROPERTY(int level READ level NOTIFY levelChanged FINAL)
    Q_PROPERTY(bool endless READ endless NOTIFY levelChanged FINAL)
    Q_PROPERTY(int questionsPerLevel READ questions_per_level NOTIFY levelChanged FINAL)
    Q_PROPERTY(int ticksTotal READ ticks_total NOTIFY levelChanged FINAL)
    Q_PROPERTY(int ticksPerSecond READ ticks_per_second CONSTANT FINAL)
    Q_PROPERTY(int alertTicks READ alert_ticks NOTIFY levelChanged FINAL)
    Q_PROPERTY(int secondsPerRightAnswer READ seconds_per_right_answer NOTIFY levelChanged FINAL)
    Q_PROPERTY(int secondsPerWrongAnswer READ seconds_per_wrong_answer NOTIFY levelChanged FINAL)
    Q_PROPERTY(int correctAnswers READ correct_answers NOTIFY correctAnswersChanged FINAL)

    // The question on screen, as the child reads it.
    Q_PROPERTY(int questionNumber READ question_number NOTIFY questionChanged FINAL)
    Q_PROPERTY(QString questionText READ question_text NOTIFY questionChanged FINAL)
    Q_PROPERTY(QStringList questionParts READ question_parts NOTIFY questionChanged FINAL)
    Q_PROPERTY(QList<int> tiles READ tiles NOTIFY questionChanged FINAL)
    Q_PROPERTY(int removedTiles READ removed_tiles NOTIFY removedTilesChanged FINAL)
    Q_PROPERTY(bool hintUsed READ hint_used NOTIFY hintAvailableChanged FINAL)
    Q_PROPERTY(bool hintAvailable READ hint_available NOTIFY hintAvailableChanged FINAL)
    Q_PROPERTY(int hintCost READ hint_cost CONSTANT FINAL)

    // The question the last answer was given to, as it stood when the child tapped: the core deals the next question at
    // once, so a screen that holds the right or wrong feedback for a moment draws this and not the properties above.
    // Keys: questionNumber, parts, tiles, removedTiles (bit i set means tile i was gone), tile, correctTile, correct.
    // Empty before the first answer. Set before answerCorrect and answerWrong are emitted.
    Q_PROPERTY(QVariantMap answered READ answered NOTIFY answeredChanged FINAL)

    // The sums the child missed in the level on screen (in Rush, in the game), newest last and at most LOOK_AGAIN_SUMS:
    // each is a list of parts with the answer in its place, for example 7, +, 8, =, 15. For the look-again page.
    Q_PROPERTY(QVariantList missedSums READ missed_sums NOTIFY missedSumsChanged FINAL)

    // The timer.
    Q_PROPERTY(int ticksLeft READ ticks_left NOTIFY timeChanged FINAL)
    Q_PROPERTY(int secondsLeft READ seconds_left NOTIFY timeChanged FINAL)
    Q_PROPERTY(bool alert READ alert NOTIFY alertChanged FINAL)

    // The score.
    Q_PROPERTY(qint64 points READ points NOTIFY pointsChanged FINAL)
    Q_PROPERTY(qint64 wallet READ wallet NOTIFY walletChanged FINAL)
    Q_PROPERTY(int run READ run NOTIFY runChanged FINAL)
    Q_PROPERTY(int multiplier READ multiplier NOTIFY multiplierChanged FINAL)

    // The level-clear card: the numbers of the last LEVEL_CLEARED event, with the answer points and coins of that level
    // added up from the answer events (keys: level, correctAnswers, secondsLeft, timeBonusPoints, timeBonusPerSecond,
    // perfectBonusPoints, perfect, skippedLevels, skippedLevelPoints, points, coins, totalPoints, wallet, and
    // answerPoints, answerCoins, streakCoins, levelPoints, levelCoins, complete, nextUp). `complete` is false when the
    // level was resumed from a saved run part way: the answers before the pause are then not known, so levelPoints and
    // levelCoins are 0 and a screen leaves them out.
    // A card that CONTINUE brought back has only level, correctAnswers, totalPoints, wallet, complete (false) and
    // nextUp.
    Q_PROPERTY(QVariantMap levelClear READ level_clear NOTIFY levelClearChanged FINAL)

    // The win screen: the bonus the win paid (0 when it was paid in an earlier game) and the number of campaign levels.
    Q_PROPERTY(int winBonus READ win_bonus NOTIFY winBonusChanged FINAL)
    Q_PROPERTY(int campaignLevels READ campaign_levels CONSTANT FINAL)

    // What the current player has reached in each world, in the order of World: maps with the keys highestCleared (0
    // for none; a new game may start at any level up to it), best and rushBest. skippedLevelPoints is what each level
    // below the start level is worth once the start level is cleared.
    Q_PROPERTY(QVariantList worlds READ worlds NOTIFY playersChanged FINAL)
    Q_PROPERTY(int skippedLevelPoints READ skipped_level_points CONSTANT FINAL)

    // The end of a game and the name entry.
    Q_PROPERTY(EndReason endReason READ end_reason NOTIFY nameEntryChanged FINAL)
    Q_PROPERTY(qint64 finalScore READ final_score NOTIFY nameEntryChanged FINAL)
    Q_PROPERTY(int finalLevel READ final_level NOTIFY nameEntryChanged FINAL)
    Q_PROPERTY(bool newBest READ new_best NOTIFY nameEntryChanged FINAL)
    Q_PROPERTY(bool nameEntryPending READ name_entry_pending NOTIFY nameEntryChanged FINAL)
    Q_PROPERTY(int nameEntryRank READ name_entry_rank NOTIFY nameEntryChanged FINAL)
    Q_PROPERTY(int nameMaxLength READ name_max_length CONSTANT FINAL)
    Q_PROPERTY(int top10Size READ top10_size CONSTANT FINAL)

    // Coins earned in the game that just ended (answers, streak bonuses, perfect levels and the win bonus; hints are
    // not taken off). coinsEarnedKnown is false when the game was resumed from a saved run: the coins before the pause
    // are then not known and a screen leaves the line out.
    Q_PROPERTY(qint64 coinsEarned READ coins_earned NOTIFY nameEntryChanged FINAL)
    Q_PROPERTY(bool coinsEarnedKnown READ coins_earned_known NOTIFY nameEntryChanged FINAL)

    // The top 10 of one world, top10World, and the current player's best score in any world. A finished game turns the
    // list to its own world, and a screen may turn it to another. highlightRank is the place of the entry saved last, 0
    // when none or when the list is another world's.
    Q_PROPERTY(World top10World READ top10_world WRITE set_top10_world NOTIFY topScoresChanged FINAL)
    Q_PROPERTY(QVariantList top10 READ top10 NOTIFY topScoresChanged FINAL)
    Q_PROPERTY(qint64 bestScore READ best_score NOTIFY topScoresChanged FINAL)
    // The current player's best in the world and mode of the game on screen, for the game-over card.
    Q_PROPERTY(qint64 gameBest READ game_best NOTIFY topScoresChanged FINAL)
    Q_PROPERTY(int highlightRank READ highlight_rank NOTIFY topScoresChanged FINAL)

    // The saved run that CONTINUE offers on the title screen. A device keeps one run, with the player who paused it, so
    // both are false and empty while another player is the current one.
    Q_PROPERTY(bool hasSavedRun READ has_saved_run NOTIFY savedRunChanged FINAL)
    // What the saved run was when it was saved, for the caption under CONTINUE: keys level, secondsLeft, mode, world
    // and levelComplete (the run is the card after a level or after the win, not a level part way through). Empty when
    // there is no run, when it is another player's, or when it is not a state the core would restore.
    Q_PROPERTY(QVariantMap savedRun READ saved_run NOTIFY savedRunChanged FINAL)

    // The players. `players` lists the active ones in the order of the save; each map has id, name (empty until it is
    // typed), displayName (the name, or PLAYER 1, PLAYER 2 and so on by place in this list), best, coins, current and
    // named. `playerName` and `playerId` are the current player's. canChangePlayers is true only on the title (the core
    // idle, or over and dealt with): switching, adding and removing are refused in every other state. canAddPlayer is
    // false when the list is full (maxPlayers, from the tuning) and canRemovePlayer when only one player is left.
    Q_PROPERTY(QVariantList players READ players NOTIFY playersChanged FINAL)
    Q_PROPERTY(QString playerName READ player_name NOTIFY playersChanged FINAL)
    Q_PROPERTY(QString playerId READ player_id NOTIFY playersChanged FINAL)
    Q_PROPERTY(int maxPlayers READ max_players CONSTANT FINAL)
    Q_PROPERTY(bool canChangePlayers READ can_change_players NOTIFY playersChanged FINAL)
    Q_PROPERTY(bool canAddPlayer READ can_add_player NOTIFY playersChanged FINAL)
    Q_PROPERTY(bool canRemovePlayer READ can_remove_player NOTIFY playersChanged FINAL)

    // The numbers of the title screen's tagline, from the tuning: the questions of a level and the seconds of level 1.
    Q_PROPERTY(int firstLevelQuestions READ first_level_questions CONSTANT FINAL)
    Q_PROPERTY(int firstLevelSeconds READ first_level_seconds CONSTANT FINAL)
    Q_PROPERTY(int rushSeconds READ rush_seconds CONSTANT FINAL)

    // Settings.
    Q_PROPERTY(bool soundEnabled READ sound_enabled NOTIFY settingsChanged FINAL)
    Q_PROPERTY(bool musicEnabled READ music_enabled NOTIFY settingsChanged FINAL)
    Q_PROPERTY(bool gameCenterEnabled READ game_center_enabled NOTIFY settingsChanged FINAL)
    Q_PROPERTY(bool gameCenterAvailable READ game_center_available CONSTANT FINAL)
    // Touch feedback. hapticsAvailable is true only on a device that can do it, and Settings shows the switch only
    // then.
    Q_PROPERTY(bool hapticsEnabled READ haptics_enabled NOTIFY settingsChanged FINAL)
    Q_PROPERTY(bool hapticsAvailable READ haptics_available CONSTANT FINAL)
    // iCloud sync of the players and the top 10 (SPEC, Sync between a family's devices). cloudSyncAvailable is true
    // only on a device whose cloud store can sync and has an account signed in, and Settings shows the switch only
    // then; it is read again when the app becomes active, because a person can sign in or out meanwhile.
    // cloudSyncEnabled is the switch, and is false whenever sync cannot run.
    Q_PROPERTY(bool cloudSyncEnabled READ cloud_sync_enabled NOTIFY settingsChanged FINAL)
    Q_PROPERTY(bool cloudSyncAvailable READ cloud_sync_available NOTIFY settingsChanged FINAL)

    // What the Developer page shows (developer_model.hpp), or null. The controller only guards the way in.
    Q_PROPERTY(heart_boom_maths::game::DeveloperModel* developer READ developer CONSTANT FINAL)

    // The parental gate.
    Q_PROPERTY(bool gateActive READ gate_active NOTIFY gateChanged FINAL)
    Q_PROPERTY(GatePurpose gatePurpose READ gate_purpose NOTIFY gateChanged FINAL)
    Q_PROPERTY(QString gateWords READ gate_words NOTIFY gateChanged FINAL)
    // The address a Link gate is for, so the screen can say what it opens. Empty for any other purpose.
    Q_PROPERTY(QString gateUrl READ gate_url NOTIFY gateChanged FINAL)
    // How many digits the number has.
    Q_PROPERTY(int gateDigits READ gate_digits CONSTANT FINAL)
    // The display name of the player a RemovePlayer gate is for, so the screen can say who. Empty for any other
    // purpose.
    Q_PROPERTY(QString gatePlayerName READ gate_player_name NOTIFY gateChanged FINAL)

    // True when the save on disk came from a newer build, or is damaged and could not be moved aside: it is left alone,
    // and nothing of this session is saved.
    Q_PROPERTY(bool saveBlocked READ save_blocked CONSTANT FINAL)

    // About and Settings.
    Q_PROPERTY(QString versionText READ version_text CONSTANT FINAL)
    Q_PROPERTY(QVariantMap buildInfo READ build_info CONSTANT FINAL)
    Q_PROPERTY(QString noticesText READ notices CONSTANT FINAL)
    // The two addresses About can open (see external_links.hpp). Each goes to requestLink, never to the system.
    Q_PROPERTY(QString privacyPolicyUrl READ privacy_policy_url CONSTANT FINAL)
    Q_PROPERTY(QString repositoryUrl READ repository_url CONSTANT FINAL)

    // NOLINTBEGIN(readability-identifier-naming): QML sees these names, so signals, invokables, enumerators and signal
    // parameters are camelCase and PascalCase (CLAUDE.md, Conventions).
public:
    // The enumerators are PascalCase because QML requires a capital letter and these are the names it sees.
    enum class State
    {
        Idle,
        Playing,
        Paused,
        LevelClear,
        Won,
        GameOver,
    };
    Q_ENUM(State)

    // The order is the core's PlayMode.
    enum class Mode
    {
        Classic,
        Calm,
        Rush,
    };
    Q_ENUM(Mode)

    // The order is the core's World.
    enum class World
    {
        Sums,
        NumberBonds,
        TimesTables,
        Sharing,
    };
    Q_ENUM(World)

    enum class EndReason
    {
        Bomb,
        Quit,
        Finish,
    };
    Q_ENUM(EndReason)

    enum class GatePurpose
    {
        None,
        Link,
        GameCenter,
        RemovePlayer,
        CloudSync,
        Developer,
    };
    Q_ENUM(GatePurpose)

    /// Reads the save at once: the wallet, the settings and the top 10 are in the properties from the first read.
    /// Every pointer in `services` except `quarantine` must be set.
    GameController(GameServices services, GameOptions options = {}, QObject* parent = nullptr);
    ~GameController() override;
    Q_DISABLE_COPY_MOVE(GameController)

    // ---- Commands for QML ----------------------------------------------------------------------------------------

    /// Starts a new game. `level` is 1 or a level the current player has cleared in that world; any other level is
    /// refused and nothing changes.
    Q_INVOKABLE void startGame(int level = 1, heart_boom_maths::game::GameController::Mode mode = Mode::Classic,
                               heart_boom_maths::game::GameController::World world = World::Sums);

    /// PLAY AGAIN on the game-over card: a new game of the same world and mode at the same start level.
    Q_INVOKABLE void playAgain();

    /// What a level asks, in a few words: "add, up to 5".
    [[nodiscard]] Q_INVOKABLE QString levelText(heart_boom_maths::game::GameController::World world, int level) const;

    /// CONTINUE on the title screen: restores the saved run into the paused state. Returns false, and the game stays
    /// on the title screen without a saved run, when there is none or it cannot be restored.
    Q_INVOKABLE bool continueGame();

    Q_INVOKABLE void answer(int tile);
    Q_INVOKABLE void useHint();
    Q_INVOKABLE void pause();
    Q_INVOKABLE void resume();
    Q_INVOKABLE void quit();
    Q_INVOKABLE void nextLevel();
    Q_INVOKABLE void keepGoing();
    Q_INVOKABLE void finish();

    /// Name entry for a score that earned a place, for a player who has no name yet. The typed text is normalised
    /// (capitals, A to Z and spaces, at most nameMaxLength, no space at either end). It names the current player and
    /// saves the entry under that name. Returns the rank the entry took, or 0 when nothing was saved. A player who has
    /// a name gets no name screen: the entry is saved when the game ends (see scoreSavedAtOnce).
    Q_INVOKABLE int saveName(const QString& typed);
    /// SKIP drops the entry and leaves the player unnamed.
    Q_INVOKABLE void skipName();
    [[nodiscard]] Q_INVOKABLE QString normaliseName(const QString& typed) const;

    /// Whether SAVE may be offered for what is typed: the name has at least one letter once cut and normalised. The
    /// core also accepts a name of spaces only, but a score saved under a blank name would show as an empty row.
    [[nodiscard]] Q_INVOKABLE bool canSaveName(const QString& typed) const;

    // ---- The PLAYERS screen. Switching, adding and removing work only while canChangePlayers (the title).

    /// Makes a player the current one: the wallet is recorded for the old player first, and the session takes the new
    /// player's wallet and win-bonus mark. Returns true when that player is now current (also when it already was).
    Q_INVOKABLE bool selectPlayer(const QString& id);

    /// Adds an unnamed player and makes it the current one. Returns the new id, or an empty string when refused (the
    /// list is full, or the game is not on the title).
    Q_INVOKABLE QString addPlayer();

    /// Names a player, or renames one, in any state. The typed text is normalised as for a score. Returns false and
    /// changes nothing when no active player has that id or the name has no letter.
    Q_INVOKABLE bool renamePlayer(const QString& id, const QString& typed);

    /// Opens the parental gate to remove a player. The player goes, with a saved run that player paused, when the gate
    /// is passed. Returns false, and opens nothing, when removing is refused: no active player has that id, it is the
    /// last one, or the game is not on the title.
    Q_INVOKABLE bool requestRemovePlayer(const QString& id);

    Q_INVOKABLE void setSoundEnabled(bool enabled);
    Q_INVOKABLE void setMusicEnabled(bool enabled);
    Q_INVOKABLE void setHapticsEnabled(bool enabled);

    /// A light tick for a button, a key or a switch the player pressed. The screens call it, and the service drops it
    /// when haptics are off, paused, too soon after another or unavailable, so QML needs no rule of its own.
    Q_INVOKABLE void tap();

    /// Turning Game Center off is immediate. Turning it on opens the parental gate. Ignored where the platform has no
    /// leaderboard.
    Q_INVOKABLE void requestGameCenter(bool enabled);

    /// Turning iCloud sync off is immediate, and leaves the copy in the family's iCloud as it is. Turning it on opens
    /// the parental gate, and the switch is set only when the gate is passed. Ignored where the device cannot sync.
    Q_INVOKABLE void requestCloudSync(bool enabled);

    /// Opens the parental gate for the Developer page. The shell opens the page at gatePassed(). Ignored without a
    /// model.
    Q_INVOKABLE void requestDeveloper();

    /// Opens the parental gate for a web address. Only an https address is accepted: returns false for anything else.
    /// The address opens (through LinkOpener) only when submitGate() gets the right number.
    Q_INVOKABLE bool requestLink(const QString& url);

    /// The number the grown-up typed. Returns true when it was right: the pending action then runs. A wrong answer
    /// deals a new challenge, so one cannot be guessed at by trying again.
    Q_INVOKABLE bool submitGate(const QString& typed);
    Q_INVOKABLE void cancelGate();

    /// True when the typed text is the number now asked for. The screen enables OPEN with it, so the number itself
    /// never reaches QML. False when no gate is open.
    [[nodiscard]] Q_INVOKABLE bool gateMatches(const QString& typed) const;

    // ---- Hooks for the app and the tests ----------------------------------------------------------------------------

    /// Called when the application leaves or returns to the Active state (QGuiApplication::applicationStateChanged).
    /// Leaving pauses a running game, stops the tick driver, suspends audio and writes the save. Returning resumes
    /// audio only: a paused game stays on the pause screen until RESUME.
    void on_application_state(bool active);

    /// Plays the ticks the clock says are due. A QTimer calls it while a level plays; a test calls it after moving a
    /// ManualClock.
    void advance_time();

    [[nodiscard]] const SessionView& session_view() const noexcept
    {
        return m_Session.view();
    }

    // ---- Property getters
    // --------------------------------------------------------------------------------------------

    [[nodiscard]] State state() const;
    [[nodiscard]] Mode mode() const;
    [[nodiscard]] World world() const;
    [[nodiscard]] bool timed() const;
    [[nodiscard]] int start_level() const;
    [[nodiscard]] int level() const;
    [[nodiscard]] bool endless() const;
    [[nodiscard]] int questions_per_level() const;
    [[nodiscard]] int ticks_total() const;
    [[nodiscard]] int ticks_per_second() const;
    [[nodiscard]] int alert_ticks() const;
    [[nodiscard]] int seconds_per_right_answer() const;
    [[nodiscard]] int seconds_per_wrong_answer() const;
    [[nodiscard]] int correct_answers() const;
    [[nodiscard]] int question_number() const;
    /// The number in the view before the command or tick being processed. At `gameOver` it is the question that was on
    /// screen: the view of a finished game counts only the questions answered.
    [[nodiscard]] int question_number_before() const;
    [[nodiscard]] QString question_text() const;
    [[nodiscard]] QStringList question_parts() const;
    [[nodiscard]] QList<int> tiles() const;
    [[nodiscard]] int removed_tiles() const;
    [[nodiscard]] bool hint_used() const;
    [[nodiscard]] bool hint_available() const;
    [[nodiscard]] int hint_cost() const;
    [[nodiscard]] QVariantMap answered() const;
    [[nodiscard]] QVariantList missed_sums() const;
    [[nodiscard]] int ticks_left() const;
    [[nodiscard]] int seconds_left() const;
    [[nodiscard]] bool alert() const;
    [[nodiscard]] qint64 points() const;
    [[nodiscard]] qint64 wallet() const;
    [[nodiscard]] int run() const;
    [[nodiscard]] int multiplier() const;
    [[nodiscard]] QVariantMap level_clear() const;
    [[nodiscard]] int win_bonus() const;
    [[nodiscard]] int campaign_levels() const;
    [[nodiscard]] QVariantList worlds() const;
    [[nodiscard]] int skipped_level_points() const noexcept;
    [[nodiscard]] int top10_size() const;
    [[nodiscard]] qint64 coins_earned() const;
    [[nodiscard]] bool coins_earned_known() const;
    [[nodiscard]] EndReason end_reason() const;
    [[nodiscard]] qint64 final_score() const;
    [[nodiscard]] int final_level() const;
    [[nodiscard]] bool new_best() const;
    [[nodiscard]] bool name_entry_pending() const;
    [[nodiscard]] int name_entry_rank() const;
    [[nodiscard]] int name_max_length() const;
    [[nodiscard]] QVariantList top10() const;
    [[nodiscard]] qint64 best_score() const noexcept;
    [[nodiscard]] qint64 game_best() const noexcept;
    [[nodiscard]] World top10_world() const noexcept;
    void set_top10_world(World world);
    [[nodiscard]] int highlight_rank() const;
    [[nodiscard]] bool has_saved_run() const noexcept;
    [[nodiscard]] QVariantMap saved_run() const;
    [[nodiscard]] QVariantList players() const;
    [[nodiscard]] QString player_name() const;
    [[nodiscard]] QString player_id() const;
    [[nodiscard]] int max_players() const noexcept;
    [[nodiscard]] bool can_change_players() const noexcept;
    [[nodiscard]] bool can_add_player() const noexcept;
    [[nodiscard]] bool can_remove_player() const noexcept;
    [[nodiscard]] QString gate_player_name() const;
    [[nodiscard]] int first_level_questions() const;
    [[nodiscard]] int first_level_seconds() const;
    [[nodiscard]] int rush_seconds() const noexcept;
    [[nodiscard]] bool sound_enabled() const;
    [[nodiscard]] bool music_enabled() const;
    [[nodiscard]] bool game_center_enabled() const;
    [[nodiscard]] bool game_center_available() const;
    [[nodiscard]] bool haptics_enabled() const;
    [[nodiscard]] bool haptics_available() const;
    [[nodiscard]] bool cloud_sync_enabled() const;
    [[nodiscard]] bool cloud_sync_available() const;
    [[nodiscard]] DeveloperModel* developer() const;
    [[nodiscard]] bool gate_active() const;
    [[nodiscard]] GatePurpose gate_purpose() const;
    [[nodiscard]] QString gate_words() const;
    [[nodiscard]] QString gate_url() const;
    [[nodiscard]] int gate_digits() const;
    [[nodiscard]] bool save_blocked() const;
    [[nodiscard]] QString version_text() const;
    [[nodiscard]] QVariantMap build_info() const;
    [[nodiscard]] QString notices() const;
    [[nodiscard]] QString privacy_policy_url() const;
    [[nodiscard]] QString repository_url() const;

signals:
    // Property changes.
    void stateChanged();
    void levelChanged();
    void correctAnswersChanged();
    void questionChanged();
    void removedTilesChanged();
    void hintAvailableChanged();
    void answeredChanged();
    void missedSumsChanged();
    void timeChanged();
    void alertChanged();
    void pointsChanged();
    void walletChanged();
    void runChanged();
    void multiplierChanged();
    void levelClearChanged();
    void winBonusChanged();
    void nameEntryChanged();
    void topScoresChanged();
    void savedRunChanged();
    void playersChanged();
    void settingsChanged();
    void gateChanged();

    // One per core event, for the visual twin of each sound. Tile numbers are positions 0 to 3 in `tiles`.
    void levelStarted(int level);
    void questionShown(int questionNumber);
    void answerCorrect(int tile, int points, int coins, int streakBonusCoins, int run, int multiplier,
                       bool multiplierRose, int secondsAdded);
    void answerWrong(int tile, int correctTile, int secondsLost, int multiplier);
    void hintWasUsed(int removedTiles, int cost);
    void alertEntered();
    void levelCleared();
    void gameWon(int bonusCoins);
    // `rank` is the place the score took in the top 10 (saved at once for a player with a name, or waiting for the name
    // screen for one without), and 0 when it does not qualify.
    void gameOver(EndReason reason, qint64 score, bool newBest, int rank);
    // The finished game's score went into the top 10 under the current player's name with no name screen, as it would
    // after SAVE. Sent right after gameOver; the shell opens the Top 10 page with the entry marked.
    void scoreSavedAtOnce(int rank);

    // The grown-up's answer to the gate was right or wrong.
    void gatePassed(GatePurpose purpose);
    void gateFailed();

    // CONTINUE found a run it could not restore.
    void continueFailed();
    // NOLINTEND(readability-identifier-naming)

private:
    void process();
    void arm_tile_guard();
    void refresh_view();
    void handle_event(const Event& event);
    void remember_answer(const Event& event, bool correct);
    void finish_game(const Event& event);
    void sync_driver();
    void update_music();
    void record_session_in_save();
    void save_now();
    void persist();
    void apply_cloud_sync();
    void request_cloud_sync();
    void run_owed_cloud_sync();
    void sync_with_cloud_now();
    void announce_wallet();
    [[nodiscard]] bool cloud_sync_active() const;
    [[nodiscard]] bool can_take_synced_wallet() const noexcept;
    void begin_gate(GatePurpose purpose);
    void end_gate();
    void apply_settings() const;
    void sync_haptics();
    void play_haptic(HapticId id) const;
    /// Leaves the level-clear card or the win screen for a level: arms the tile guard and drops a run saved on the
    /// card.
    void leave_card(bool was_card);
    /// Fills the level-clear card and the win screen from a restored session.
    void restore_card();
    void remember_run();
    void forget_saved_run() noexcept;
    void forget_own_saved_run() noexcept;
    void assign_ids();
    void switch_to_player(const std::string& id);
    void take_current_player_into_session();
    void remove_player_now(const std::string& id);
    [[nodiscard]] bool run_is_current_players() const noexcept;
    [[nodiscard]] QString display_name_of(const std::string& id) const;
    [[nodiscard]] static std::string trimmed_name(const std::string& normalised);

    [[nodiscard]] static State to_state(SessionState state) noexcept;

    GameServices m_Services;
    NullCloudStore m_NullCloud;
    CloudStore* m_Cloud;
    const Tuning* m_Tuning;
    GameSession m_Session;
    SaveManager m_SaveManager;
    SaveData m_Save;
    bool m_SaveBlocked = false;

    TickDriver m_Driver;
    std::int64_t m_TileGuardNs = TILE_GUARD_NS;
    std::int64_t m_TileGuardUntilNs = 0; // answers are ignored until the clock reaches this
    QTimer m_Timer;
    bool m_Active = true;
    bool m_HapticsQuiet = false; // the service is suspended: the app is in the background or the game is paused

    // iCloud sync. The store is listened to only while the switch is on and the store can sync. A trigger at a moment
    // when the session could not take a changed wallet leaves a sync owed, which runs at the next moment that can.
    bool m_CloudWatching = false;
    bool m_CloudOwed = false;
    bool m_CloudSyncing = false;
    bool m_CloudAvailableShown = false;

    SessionView m_Shown;  // what the signals last reported
    SessionView m_Before; // the view before the command being processed: the question an answer was given to
    QVariantMap m_Answered;
    bool m_TickingPlaying = false;
    MusicId m_Music = MusicId::NONE;
    profile::SectionSpan m_PlaySection; // open while a level plays, in a build with Tracy

    QVariantMap m_LevelClear;
    // Added up from the answer events of the level on screen, for the level-clear card. Unknown (false) after CONTINUE
    // brought a level back part way through.
    int m_LevelAnswerPoints = 0;
    int m_LevelAnswerCoins = 0;
    int m_LevelStreakCoins = 0;
    bool m_LevelCountsKnown = true;
    int m_WinBonus = 0;
    std::int64_t m_CoinsEarned = 0;
    bool m_CoinsEarnedKnown = true;
    EndReason m_EndReason = EndReason::Bomb;
    std::int64_t m_FinalScore = 0;
    int m_FinalLevel = 0;
    QVariantList m_MissedSums;
    heart_boom_maths::World m_Top10World = heart_boom_maths::World::SUMS;
    bool m_NewBest = false;
    int m_NameRank = 0; // 0 when the score does not qualify, or the name is dealt with
    int m_HighlightRank = 0;
    bool m_ScoreSubmitted = false;

    std::function<std::uint64_t()> m_GateSeedSource;
    std::function<std::uint64_t()> m_IdSource;
    GatePurpose m_GatePurpose = GatePurpose::None;
    GateChallenge m_GateChallenge;
    std::string m_GateUrl;
    std::string m_GatePlayer; // the player a RemovePlayer gate is for

    BuildInfo m_BuildInfo;
};

} // namespace heart_boom_maths::game
