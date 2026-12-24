// SPDX-License-Identifier: GPL-3.0-or-later
// Plays the real game to each scene of the store listing and writes what the window shows to a PNG.
//
//   heart_boom_maths_store_screenshots <out-dir> <width> <height> <safe-top> <safe-bottom>
//
// Sizes are in points; QT_SCALE_FACTOR says how many pixels a point is. Run it through
// tools/store/make_screenshots.py, which builds it, sets the environment and finishes the pictures.
//
// Every scene is reached the way a player reaches it: the controller is given taps and a clock that moves only when
// told to, with a fixed seed, so a run gives the same pictures again. The only thing set up beforehand is the save
// file: made-up player names and scores.

#include "fakes.hpp"
#include "game_controller.hpp"
#include "heart_boom_maths/save_codec.hpp"
#include "heart_boom_maths/save_data.hpp"
#include "heart_boom_maths/save_store.hpp"
#include "services/clock.hpp"

#include <QByteArray>
#include <QCoreApplication>
#include <QDir>
#include <QElapsedTimer>
#include <QEventLoop>
#include <QFile>
#include <QGuiApplication>
#include <QImage>
#include <QQmlContext>
#include <QQmlError>
#include <QQuickItem>
#include <QQuickView>
#include <QTemporaryDir>
#include <QTimer>
#include <QUrl>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <set>
#include <string>
#include <vector>

using namespace heart_boom_maths;
using namespace heart_boom_maths::game;
using State = GameController::State;

namespace
{

struct Device
{
    QString out;
    QSize size;
    int safe_top = 0;
    int safe_bottom = 0;
};

[[noreturn]] void fail(const std::string& why)
{
    std::fprintf(stderr, "store screenshots: %s\n", why.c_str());
    std::exit(1);
}

void check(bool good, const char* what)
{
    if (!good)
    {
        fail(what);
    }
}

void wait_ms(int milliseconds)
{
    QEventLoop loop;
    QTimer::singleShot(milliseconds, &loop, &QEventLoop::quit);
    loop.exec();
    QCoreApplication::sendPostedEvents(nullptr, QEvent::DeferredDelete);
}

/// The save the pictures start from. Every name is made up.
std::string demo_save()
{
    SaveData data;
    std::vector<ScoreEntry> top10 = {
        {"ROCKET", 8240}, {"ZIGGY", 6910}, {"ACE", 5480},    {"COMET", 4720}, {"PIXEL", 3860},
        {"NOVA", 3150},   {"BOLT", 2420},  {"SPARKY", 1640}, {"PIP", 980},
    };
    hbm_test::give_top10(data, top10);
    Player& player = data.shared.players[0];
    player.name = "ACE";
    player.name_rev = 1;
    player.best = 5480;
    check(record_wallet(player, data.device.id, 61).has_value(), "the demo wallet was refused");

    // Three more players, which makes as many as one device takes. `player` is not used past this point, because
    // adding to the list can move it.
    struct Other
    {
        const char* id;
        const char* name;
        int best;
        int wallet;
    };
    for (const Other& other :
         {Other{"0001000000000001", "ZIGGY", 6910, 44}, Other{"0002000000000002", "COMET", 4720, 28},
          Other{"0003000000000003", "PIXEL", 3860, 15}})
    {
        check(add_player(data.shared, other.id).has_value(), "a demo player was refused");
        check(rename_player(data.shared, other.id, other.name).has_value(), "a demo name was refused");
        Player* added = find_player(data.shared, other.id);
        check(added != nullptr, "a demo player is missing");
        added->best = other.best;
        check(record_wallet(*added, data.device.id, other.wallet).has_value(), "a demo wallet was refused");
    }
    const auto text = serialise(data);
    check(text.has_value(), "the demo save is not a valid save");
    return *text;
}

/// A controller on silent stand-in services, and the application's window around it.
class Game
{
public:
    explicit Game(const Device& device)
        : m_Store(demo_save()), m_Controller(services(), options()), m_View(std::make_unique<QQuickView>())
    {
        m_View->setResizeMode(QQuickView::SizeRootObjectToView);
        m_View->rootContext()->setContextProperty(QStringLiteral("hostGame"), &m_Controller);
        m_View->resize(device.size);

        // AppRoot is what Main.qml shows. The safe-area margins are the ones the device would report.
        const QByteArray qml = QByteArrayLiteral("import QtQuick\n"
                                                 "import HeartBoomMaths\n"
                                                 "Item {\n"
                                                 "    AppRoot {\n"
                                                 "        anchors.fill: parent\n"
                                                 "        game: hostGame\n"
                                                 "        SafeArea.additionalMargins.top: %1\n"
                                                 "        SafeArea.additionalMargins.bottom: %2\n"
                                                 "    }\n"
                                                 "}\n")
                                   .replace("%1", QByteArray::number(device.safe_top))
                                   .replace("%2", QByteArray::number(device.safe_bottom));
        check(m_Dir.isValid(), "no temporary directory");
        QFile file(m_Dir.filePath(QStringLiteral("Shot.qml")));
        check(file.open(QIODevice::WriteOnly), "the window's QML could not be written");
        file.write(qml);
        file.close();
        m_View->setSource(QUrl::fromLocalFile(file.fileName()));
        if (m_View->status() != QQuickView::Ready)
        {
            for (const QQmlError& error : m_View->errors())
            {
                std::fprintf(stderr, "%s\n", error.toString().toLocal8Bit().constData());
            }
            fail("the application's window did not load");
        }
        m_View->show();
        settle();
    }

    ~Game()
    {
        m_View.reset(); // the screens bind to the controller, so they go first
    }

    GameController& controller()
    {
        return m_Controller;
    }

    QObject* find(const QString& name) const
    {
        std::vector<QObject*> queue{m_View->rootObject()};
        std::set<QObject*> seen;
        for (std::size_t next = 0; next < queue.size(); ++next)
        {
            QObject* object = queue[next];
            if (object == nullptr || !seen.insert(object).second)
            {
                continue;
            }
            if (object->objectName() == name)
            {
                return object;
            }
            for (QObject* child : object->children())
            {
                queue.push_back(child);
            }
            if (auto* item = qobject_cast<QQuickItem*>(object))
            {
                for (QQuickItem* child : item->childItems())
                {
                    queue.push_back(child);
                }
            }
        }
        return nullptr;
    }

    void settle()
    {
        QCoreApplication::processEvents();
        (void)m_View->grabWindow();
        wait_ms(20);
    }

    /// How long the screen holds the look of an answer, in milliseconds.
    void hold(int right_ms, int wrong_ms, int boom_ms)
    {
        QObject* feedback = find(QStringLiteral("answerFeedback"));
        check(feedback != nullptr, "no answerFeedback object");
        feedback->setProperty("rightHoldMs", right_ms);
        feedback->setProperty("wrongHoldMs", wrong_ms);
        feedback->setProperty("boomHoldMs", boom_ms);
    }

    /// Real time on the game's clock, one tick at a time.
    void pass_ms(int milliseconds)
    {
        for (int elapsed = 0; elapsed < milliseconds; elapsed += 50)
        {
            m_Clock.advance_ms(50);
            m_Controller.advance_time();
        }
    }

    void answer_right()
    {
        check(m_Controller.state() == State::Playing, "an answer outside play");
        m_Controller.answer(m_Controller.session_view().question.correct_tile);
        QCoreApplication::processEvents();
    }

    void answer_wrong()
    {
        const SessionView& view = m_Controller.session_view();
        for (int tile = 0; tile < 4; ++tile)
        {
            if (tile != view.question.correct_tile && ((view.removed_tiles >> tile) & 1) == 0)
            {
                m_Controller.answer(tile);
                QCoreApplication::processEvents();
                return;
            }
        }
    }

    /// Answers the rest of the level, taking `ms_each` of game time over each question.
    void clear_level(int ms_each)
    {
        while (m_Controller.state() == State::Playing)
        {
            pass_ms(ms_each);
            answer_right();
        }
        check(m_Controller.state() == State::LevelClear, "the level did not clear");
    }

    /// Starts a game and plays up to the first question of `level`.
    void play_to_level(int level)
    {
        hold(1, 1, 1);
        m_Controller.startGame();
        settle();
        while (m_Controller.level() < level)
        {
            clear_level(3000);
            wait_ms(30);
            m_Controller.nextLevel();
            wait_ms(30);
        }
        settle();
    }

    void grab(const Device& device, const char* name)
    {
        const QImage image = m_View->grabWindow();
        check(!image.isNull(), "the window could not be drawn");
        const QString path = QDir(device.out).filePath(QString::fromLatin1(name) + QStringLiteral(".png"));
        check(image.convertToFormat(QImage::Format_RGB32).save(path), "a picture could not be written");
        std::printf("%s (%d x %d)\n", path.toLocal8Bit().constData(), image.width(), image.height());
    }

private:
    GameServices services()
    {
        GameServices services;
        services.store = &m_Store;
        services.audio = &m_Audio;
        services.scores = &m_Scores;
        services.links = &m_Links;
        services.clock = &m_Clock;
        return services;
    }

    static GameOptions options()
    {
        GameOptions options;
        options.session_seed = 20261210;
        options.tile_guard_ns = 0;
        options.id_source = hbm_test::fixed_id_source();
        return options;
    }

    ManualClock m_Clock;
    hbm_test::RecordingAudio m_Audio;
    hbm_test::RecordingScores m_Scores{false};
    hbm_test::RecordingLinks m_Links;
    MemorySaveStore m_Store;
    GameController m_Controller;
    QTemporaryDir m_Dir;
    std::unique_ptr<QQuickView> m_View;
};

// ---- The scenes, in the order of the listing (docs/store/app-store.md) --------------------------------------------

/// A question with a missing number, part way through a level.
void scene_play(const Device& device)
{
    Game game(device);
    game.play_to_level(5);
    // Two wrong answers take the multiplier back to x1, so that this picture and the next one differ.
    game.pass_ms(2000);
    game.answer_wrong();
    game.pass_ms(2000);
    game.answer_wrong();
    game.pass_ms(3000);
    game.answer_right();
    game.pass_ms(3000);
    game.answer_right();
    game.pass_ms(5000);
    wait_ms(900);
    game.grab(device, "01-play");
}

/// A run of right answers: the multiplier badge is red, and the last answer is still shown with the time it added.
void scene_streak(const Device& device)
{
    Game game(device);
    game.play_to_level(3);
    for (int i = 0; i < 6; ++i)
    {
        game.pass_ms(3500);
        game.answer_right();
    }
    game.pass_ms(9000);
    wait_ms(900);
    game.hold(600000, 600000, 1);
    game.answer_right();
    wait_ms(1200); // the badge has grown and settled, and the white flash is over
    check(game.controller().multiplier() > 1, "no multiplier in the streak scene");
    game.grab(device, "02-streak");
}

/// The last ten seconds.
void scene_alert(const Device& device)
{
    Game game(device);
    game.play_to_level(7);
    for (int i = 0; i < 6; ++i)
    {
        game.pass_ms(2500);
        game.answer_right();
    }
    while (game.controller().seconds_left() > 8)
    {
        game.pass_ms(50);
    }
    wait_ms(900);
    // The red frame pulses; take the picture when it is near its strongest.
    const QObject* edge = game.find(QStringLiteral("alertEdge"));
    check(edge != nullptr, "no alert frame");
    QElapsedTimer limit;
    limit.start();
    while (edge->property("opacity").toDouble() < 0.95 && limit.elapsed() < 5000)
    {
        wait_ms(10);
    }
    check(game.controller().alert(), "the alert is not on");
    game.grab(device, "03-alert");
}

/// The card after a level.
void scene_level_clear(const Device& device)
{
    Game game(device);
    game.play_to_level(4);
    game.clear_level(3000);
    wait_ms(900);
    game.grab(device, "04-level-clear");
}

/// The top 10 after a game that earned a place.
void scene_top10(const Device& device)
{
    Game game(device);
    game.play_to_level(7);
    for (int i = 0; i < 4; ++i)
    {
        game.pass_ms(3000);
        game.answer_right();
    }
    game.pass_ms(90000); // the bomb goes off
    wait_ms(1200);
    check(game.controller().state() == State::GameOver, "the game did not end");
    check(game.find(QStringLiteral("top10Screen")) != nullptr, "the top 10 did not open");
    game.grab(device, "05-top10");
}

/// The PLAYERS screen with four players, opened by a tap on the player card of the title.
void scene_players(const Device& device)
{
    Game game(device);
    wait_ms(600);
    QObject* card = game.find(QStringLiteral("playerChip"));
    check(card != nullptr, "no player card on the title");
    check(QMetaObject::invokeMethod(card, "clicked"), "the player card could not be tapped");
    game.settle();
    wait_ms(900);
    check(game.find(QStringLiteral("playerCard3")) != nullptr, "the PLAYERS screen does not show four players");
    game.grab(device, "06-players");
}

/// The title screen. It is in the plain set only: the listing has no caption for it.
void scene_title(const Device& device)
{
    Game game(device);
    wait_ms(600);
    game.grab(device, "06-title");
}

/// The page that sets up a game: the worlds, the modes and the start levels. Plain set only, as the title.
void scene_new_game(const Device& device)
{
    Game game(device);
    wait_ms(600);
    QObject* play = game.find(QStringLiteral("playButton"));
    check(play != nullptr, "no PLAY on the title");
    check(QMetaObject::invokeMethod(play, "clicked"), "PLAY could not be tapped");
    game.settle();
    wait_ms(900);
    check(game.find(QStringLiteral("newGameScreen")) != nullptr, "the new game page did not open");
    game.grab(device, "07-new-game");
}

/// A sum of Times Tables, and the look-again page after a missed one. Plain set only.
void scene_worlds(const Device& device)
{
    Game game(device);
    game.hold(1, 1, 1);
    game.controller().startGame(1, GameController::Mode::Classic, GameController::World::TimesTables);
    game.settle();
    for (int i = 0; i < 3; ++i)
    {
        game.pass_ms(3000);
        game.answer_right();
    }
    wait_ms(900);
    game.grab(device, "08-times-tables");
    game.answer_wrong();
    wait_ms(30);
    game.answer_wrong();
    wait_ms(30);
    game.clear_level(3000);
    wait_ms(900);
    QObject* look = game.find(QStringLiteral("lookAgainButton"));
    check(look != nullptr, "no LOOK AGAIN on the card");
    check(QMetaObject::invokeMethod(look, "clicked"), "LOOK AGAIN could not be tapped");
    game.settle();
    wait_ms(900);
    check(game.find(QStringLiteral("lookAgainScreen")) != nullptr, "the look-again page did not open");
    game.grab(device, "09-look-again");
}

} // namespace

int main(int argc, char* argv[])
{
    QGuiApplication app(argc, argv);
    if (argc != 6)
    {
        fail("usage: <out-dir> <width> <height> <safe-top> <safe-bottom>");
    }
    Device device;
    device.out = QString::fromLocal8Bit(argv[1]);
    device.size = QSize(std::atoi(argv[2]), std::atoi(argv[3]));
    device.safe_top = std::atoi(argv[4]);
    device.safe_bottom = std::atoi(argv[5]);
    check(QDir().mkpath(device.out), "the output directory could not be made");

    scene_play(device);
    scene_streak(device);
    scene_alert(device);
    scene_level_clear(device);
    scene_top10(device);
    scene_players(device);
    scene_title(device);
    scene_new_game(device);
    scene_worlds(device);
    return 0;
}
