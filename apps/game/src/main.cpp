// SPDX-License-Identifier: GPL-3.0-or-later
#include "developer_model.hpp"
#include "game_controller.hpp"
#include "heart_boom_maths/save_store.hpp"
#include "heart_boom_maths/version.hpp"
#include "platform/browser.hpp"
#include "platform/cloud_platform.hpp"
#include "platform/haptics_platform.hpp"
#include "platform/platform.hpp"
#include "platform/score_platform.hpp"
#include "profile_build.hpp"
#include "profiling.hpp"
#include "profiling/profile_switch.hpp"
#include "services/app_save_store.hpp"
#include "services/audio_factory.hpp"
#include "services/backed_haptics_service.hpp"
#include "services/clock.hpp"
#include "services/cloud_store.hpp"
#include "services/file_save_store.hpp"
#include "services/first_gesture_filter.hpp"
#include "services/haptic_backend.hpp"
#include "services/qt_haptic_timer.hpp"
#include "services/score_service.hpp"
#include "services/system_link_opener.hpp"

#include <QByteArray>
#include <QCoreApplication>
#include <QGuiApplication>
#include <QObject>
#include <QQmlApplicationEngine>
#include <QQuickWindow>
#include <QString>
#include <QSysInfo>
#include <QTimer>
#include <QVariant>
#include <QtLogging>
#include <algorithm>
#include <chrono>
#include <iostream>
#include <memory>
#include <span>
#include <string>
#include <string_view>
#include <vector>

namespace profiling = heart_boom_maths::game::profiling;

namespace
{

// A smoke test must end on its own even when no frame is ever drawn, or a broken build would hang the test run.
constexpr int SMOKE_TEST_LIMIT_MS = 30000;

constexpr bool has_argument(std::span<const std::string_view> arguments, std::string_view wanted) noexcept
{
    return std::ranges::find(arguments, wanted) != arguments.end();
}

/// The whole number after `name`, or 0.
int argument_value(std::span<const std::string_view> arguments, std::string_view name)
{
    for (std::size_t i = 0; i + 1 < arguments.size(); ++i)
    {
        if (arguments[i] == name)
        {
            const std::string_view value = arguments[i + 1];
            return std::max(0, QString::fromUtf8(value.data(), static_cast<qsizetype>(value.size())).toInt());
        }
    }
    return 0;
}

void wait_for_the_profiler(const profiling::Session& profiler, const profiling::StartupDecision& decision)
{
    static_cast<void>(
        std::fputs(profiling::LOOPBACK_ONLY
                       ? "Tracy profiler started: connect a Tracy 0.15.1 profiler to 127.0.0.1:8086\n"
                       : "Tracy profiler started: connect a Tracy 0.15.1 profiler to port 8086 of this device\n",
                   stderr));
    if (!decision.wait)
    {
        return;
    }
    // A person is never left with a window that does not open: the wait ends on its own.
    constexpr std::chrono::seconds WAIT_LIMIT(30);
    const std::chrono::seconds limit =
        decision.source == profiling::SwitchSource::DEVELOPER_PAGE ? heart_boom_maths::game::LAUNCH_WAIT : WAIT_LIMIT;
    const std::string waiting = "Waiting up to " + std::to_string(limit.count()) + " s for a profiler to connect\n";
    static_cast<void>(std::fputs(waiting.c_str(), stderr));
    // Static in a build without Tracy and a member in one with it, so it is called on the session.
    // NOLINTNEXTLINE(readability-static-accessed-through-instance)
    const bool connected = profiler.wait_for_profiler(limit);
    static_cast<void>(
        std::fputs(connected ? "A profiler connected\n" : "No profiler connected: starting anyway\n", stderr));
}

} // namespace

// Nothing could be done with an exception this late but to end the program, which letting it out does.
// NOLINTNEXTLINE(bugprone-exception-escape)
int main(int argc, char* argv[])
{
    profiling::note_main_started();
    const std::vector<std::string_view> arguments(argv + 1, argv + argc);
    // Answered before Qt starts, so it works with no window system.
    if (has_argument(arguments, "--version"))
    {
        // Not std::print: <print> is not in every standard library the game is built with.
        std::cout << "heart-boom-maths " << heart_boom_maths::VERSION_STRING << " ("
                  << heart_boom_maths::game::platform::platform_name() << ")\n";
        return 0;
    }
    const bool smoke_test = has_argument(arguments, "--smoke-test");
    // A scripted profiling run (profiling builds only) plays games that are nobody's: they must not reach the player's
    // save.
    bool scripted_run = false;
    if constexpr (profiling::ENABLED)
    {
        scripted_run = has_argument(arguments, profiling::RUN_FLAG);
    }

    // Static, so it can come before the application object: the folder of the save has the name in it, and the switches
    // of the Developer page are read from there now.
    QCoreApplication::setApplicationName(QStringLiteral("heart-boom-maths"));
    // A test run and a scripted run follow their command line alone.
    heart_boom_maths::game::DeveloperSettings developer_settings;
    profiling::SavedSwitches saved_switches;
    if constexpr (profiling::ENABLED)
    {
        if (!smoke_test && !scripted_run)
        {
            developer_settings = heart_boom_maths::game::DeveloperSettings::in_directory(
                heart_boom_maths::game::FileSaveStore::default_directory());
            saved_switches.profile = developer_settings.profiling();
            saved_switches.wait = developer_settings.take_launch_wait();
        }
    }

    // The profiler, if one is asked for, is the first thing started and the last stopped, so that it outlives every
    // thread that can be inside a zone. A build without Tracy has nothing to start, and this does nothing.
    const QByteArray profile_environment = qgetenv(std::string(profiling::ENVIRONMENT_VARIABLE).c_str());
    const profiling::StartupDecision profile_decision = profiling::decide_startup(
        profiling::AUTOSTART, profile_environment.isNull() ? nullptr : profile_environment.constData(), arguments,
        saved_switches);
    profiling::Session profiler(profile_decision);
    // NOLINTNEXTLINE(readability-static-accessed-through-instance): static only in a build without Tracy.
    if (profiler.running())
    {
        wait_for_the_profiler(profiler, profile_decision);
    }
    // The start-up is a section of the trace: from here to a loaded window.
    heart_boom_maths::profile::SectionSpan startup;
    startup.begin("startup");
    profiling::prepare_scene_graph_log(arguments);
    HBM_ZONE_FN();
    QGuiApplication app(argc, argv);
    QGuiApplication::setApplicationVersion(QString::fromUtf8(
        heart_boom_maths::VERSION_STRING.data(), static_cast<qsizetype>(heart_boom_maths::VERSION_STRING.size())));

    // The services outlive the controller and the engine. A smoke test must not touch the player's save, so it keeps
    // its save in memory.
    using namespace heart_boom_maths;
    game::SteadyClock clock;
    // Sound is started by the player's first touch or key press on the web, and never in a test run or without a
    // device.
    game::AudioOptions audio_options;
    audio_options.smoke_test = smoke_test;
    const std::string qt_platform = QGuiApplication::platformName().toStdString();
    audio_options.qt_platform = qt_platform;
    audio_options.requires_unlock = QSysInfo::productType() == QStringLiteral("wasm");
    const game::AudioSelection audio = game::make_audio_service(audio_options);
    qInfo("%s", std::string(game::describe(audio.choice)).c_str());
    game::FirstGestureFilter first_gesture(*audio.service);
    app.installEventFilter(&first_gesture);
    // The Game Center service on an Apple device, which stays idle until its Settings switch is on, and none elsewhere.
    const std::unique_ptr<game::ScoreService> scores = game::platform::make_score_service();
    // The family's iCloud copy of the players and the top 10 on an Apple device; none elsewhere or in a test run.
    // Making the store touches nothing: it is used only while the Settings switch for iCloud sync is on.
    const std::unique_ptr<game::CloudStore> cloud =
        smoke_test ? std::make_unique<game::NullCloudStore>() : game::platform::make_cloud_store();
    // Touch feedback: a phone's motor, or the browser's vibrate function. The desktop and a test run have none, and the
    // switch in Settings is then not shown.
    const std::unique_ptr<game::HapticBackend> haptic_backend =
        smoke_test ? std::make_unique<game::NullHapticBackend>() : game::platform::make_haptic_backend();
    game::QtHapticTimer haptic_timer(Qt::PreciseTimer);
    game::BackedHapticsService haptics(*haptic_backend, clock, haptic_timer);
    game::SystemLinkOpener links;
    // The platform chooses where the save lives: a file, or the page's storage in a browser (src/platform/<os>/).
    const game::platform::SaveStorage save_storage = game::platform::save_storage();
    std::unique_ptr<game::AppSaveStore> app_store;
    MemorySaveStore memory_store;
    if (!smoke_test && !scripted_run)
    {
        app_store = game::make_save_store(save_storage, game::FileSaveStore::default_directory());
    }
    SaveStore& store =
        smoke_test || scripted_run ? static_cast<SaveStore&>(memory_store) : static_cast<SaveStore&>(*app_store);
    // The Developer page starts the profiler later than the launch does, when the window is there already.
    QQuickWindow* window = nullptr;
    const auto start_profiler = [&profiler, &window]
    {
        profiler.start();
        if (window != nullptr)
        {
            profiling::profile_window(*window, profiling::Attach::LATER);
        }
    };
    game::DeveloperModel developer({.available = profiling::ENABLED,
                                    .loopback_only = profiling::LOOPBACK_ONLY,
                                    .start = start_profiler,
                                    .started = [] { return profile::active(); },
                                    .connected = [] { return profile::connected(); },
                                    .listen_again = [] { profile::listen_again(); },
                                    .addresses = [] { return profiling::viewer_addresses(); }},
                                   developer_settings);
    game::GameServices services;
    services.store = &store;
    services.quarantine = app_store.get();
    services.audio = audio.service.get();
    services.scores = scores.get();
    services.haptics = &haptics;
    services.links = &links;
    services.clock = &clock;
    services.cloud = cloud.get();
    services.developer = &developer;
    game::GameController controller(services, game::GameOptions::with_random_seed());
    // Leaving the Active state (background, lock screen, a window losing focus) pauses and saves.
    QObject::connect(
        &app, &QGuiApplication::applicationStateChanged, &controller, [&controller](Qt::ApplicationState state)
        { controller.on_application_state(Qt::ApplicationStates(state).testFlag(Qt::ApplicationActive)); });
    QObject::connect(&app, &QGuiApplication::applicationStateChanged, &developer,
                     &game::DeveloperModel::on_application_state);
    // Qt's browser platform does not report a hidden tab as a change of application state, so the page's visibility
    // takes the same path. It does nothing off the web.
    game::platform::watch_page_visibility([&controller](bool visible) { controller.on_application_state(visible); });

    QQmlApplicationEngine engine;
    // The window takes the controller as a required property, so qmllint and the QML compiler know its type.
    engine.setInitialProperties({{QStringLiteral("game"), QVariant::fromValue(&controller)}});
    QObject::connect(
        &engine, &QQmlApplicationEngine::objectCreationFailed, &app, [] { QCoreApplication::exit(1); },
        Qt::QueuedConnection);
    {
        HBM_ZONE("startup.load_qml");
        engine.loadFromModule("HeartBoomMaths", "Main");
    }

    const auto roots = engine.rootObjects();
    window = roots.isEmpty() ? nullptr : qobject_cast<QQuickWindow*>(roots.first());
    // NOLINTNEXTLINE(readability-static-accessed-through-instance): static only in a build without Tracy.
    if ((profiler.running() || scripted_run) && window != nullptr)
    {
        profiling::profile_window(*window, profiling::Attach::AT_LAUNCH);
    }
    startup.end();
    if constexpr (profiling::ENABLED)
    {
        if (scripted_run && (window == nullptr || !profiling::start_profile_run(controller, *window, arguments)))
        {
            static_cast<void>(std::fputs("--profile-run needs a profiling build and a window\n", stderr));
            return 2;
        }
    }
    else if (has_argument(arguments, profiling::RUN_FLAG))
    {
        static_cast<void>(std::fputs(
            "--profile-run needs a profiling build: configure a profile preset (docs/profiling.md)\n", stderr));
        return 2;
    }

    if (smoke_test)
    {
        if (window == nullptr)
        {
            return 1;
        }
        // The test that looks for an open socket asks the program to stay a while after its first frame
        // (--smoke-hold-ms).
        const int hold_ms = argument_value(arguments, "--smoke-hold-ms");
        QObject::connect(
            window, &QQuickWindow::frameSwapped, &app,
            [&app, hold_ms] { QTimer::singleShot(hold_ms, &app, &QCoreApplication::quit); }, Qt::SingleShotConnection);
        QTimer::singleShot(SMOKE_TEST_LIMIT_MS, &app, [] { QCoreApplication::exit(1); });
    }

    const int exit_code = QGuiApplication::exec();
    // The controller is about to go; a late visibility event must not reach it.
    game::platform::watch_page_visibility({});
    return exit_code;
}
