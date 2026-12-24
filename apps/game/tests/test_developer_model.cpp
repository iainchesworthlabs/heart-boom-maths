// SPDX-License-Identifier: GPL-3.0-or-later
#include "developer_model.hpp"

#include <catch2/catch_test_macros.hpp>

#include <QFile>
#include <QStringList>
#include <QTemporaryDir>

using namespace heart_boom_maths::game;

namespace
{

/// A profiler that opens no port.
struct Recorder
{
    int starts = 0;
    int listens = 0;
    bool connected = false;
    QStringList found{QStringLiteral("192.0.2.7")};

    [[nodiscard]] ProfilerControl control()
    {
        return {.available = true,
                .loopback_only = false,
                .start = [this] { ++starts; },
                .started = [this] { return starts > 0; },
                .connected = [this] { return connected; },
                .listen_again = [this] { ++listens; },
                .addresses = [this] { return found; }};
    }
};

using Status = DeveloperModel::ProfilingStatus;

} // namespace

TEST_CASE("The switches of the Developer page are off until a person turns them on, and are kept", "[unit][developer]")
{
    const QTemporaryDir dir;
    REQUIRE(dir.isValid());
    const DeveloperSettings settings = DeveloperSettings::in_directory(dir.path());
    CHECK_FALSE(settings.profiling());
    CHECK_FALSE(settings.launch_wait());

    settings.set_profiling(true);
    settings.set_launch_wait(true);
    const DeveloperSettings next_launch = DeveloperSettings::in_directory(dir.path());
    CHECK(next_launch.profiling());

    // The wait is for one launch.
    CHECK(next_launch.take_launch_wait());
    CHECK_FALSE(next_launch.take_launch_wait());
    CHECK(next_launch.profiling());

    settings.set_profiling(false);
    CHECK_FALSE(next_launch.profiling());
}

TEST_CASE("Developer settings that are damaged or have no file are off", "[unit][developer]")
{
    const DeveloperSettings nowhere;
    nowhere.set_profiling(true);
    CHECK_FALSE(nowhere.profiling());

    const QTemporaryDir dir;
    REQUIRE(dir.isValid());
    QFile file(dir.filePath("developer.ini"));
    REQUIRE(file.open(QIODevice::WriteOnly));
    file.write("\x01[developer\nprofiling=perhaps");
    file.close();
    CHECK_FALSE(DeveloperSettings::in_directory(dir.path()).profiling());
}

TEST_CASE("The profiler starts once when it is switched on, and off is for the next launch", "[unit][developer]")
{
    const QTemporaryDir dir;
    REQUIRE(dir.isValid());
    Recorder profiler;
    DeveloperModel model(profiler.control(), DeveloperSettings::in_directory(dir.path()));
    CHECK(model.profiling_status() == Status::Off);
    CHECK(model.addresses().isEmpty());
    CHECK(profiler.starts == 0);

    model.setProfilingOn(true);
    CHECK(profiler.starts == 1);
    CHECK(model.profiling_status() == Status::Listening);
    CHECK(model.addresses() == profiler.found);

    model.setProfilingOn(false);
    CHECK(model.profiling_status() == Status::Stopping);
    model.setProfilingOn(true);
    CHECK(profiler.starts == 1);

    profiler.connected = true;
    CHECK(model.profiling_status() == Status::Connected);
}

TEST_CASE("Waiting for Tracy at the next launch starts nothing now", "[unit][developer]")
{
    const QTemporaryDir dir;
    REQUIRE(dir.isValid());
    Recorder profiler;
    DeveloperModel model(profiler.control(), DeveloperSettings::in_directory(dir.path()));
    model.setWaitNextLaunch(true);
    CHECK(model.wait_next_launch());
    CHECK(profiler.starts == 0);
}

TEST_CASE("The model says when a viewer connects or the network changes, and only then", "[unit][developer]")
{
    Recorder profiler;
    DeveloperModel model(profiler.control());
    model.setProfilingOn(true);
    model.refresh();
    int changes = 0;
    QObject::connect(&model, &DeveloperModel::changed, &model, [&changes] { ++changes; });
    model.refresh();
    CHECK(changes == 0);
    profiler.connected = true;
    model.refresh();
    CHECK(changes == 1);
    profiler.found.clear();
    model.refresh();
    CHECK(changes == 2);
}

TEST_CASE("The port opens again when the game comes back from the background", "[unit][developer]")
{
    Recorder profiler;
    DeveloperModel model(profiler.control());
    model.on_application_state(Qt::ApplicationSuspended);
    model.on_application_state(Qt::ApplicationActive);
    CHECK(profiler.listens == 0); // nothing runs

    model.setProfilingOn(true);
    model.on_application_state(Qt::ApplicationInactive);
    model.on_application_state(Qt::ApplicationActive);
    CHECK(profiler.listens == 0); // it was never suspended
    model.on_application_state(Qt::ApplicationSuspended);
    model.on_application_state(Qt::ApplicationInactive);
    model.on_application_state(Qt::ApplicationActive);
    CHECK(profiler.listens == 1);
}

TEST_CASE("A build with no profiler keeps no switch", "[unit][developer]")
{
    const QTemporaryDir dir;
    REQUIRE(dir.isValid());
    DeveloperModel model({}, DeveloperSettings::in_directory(dir.path()));
    CHECK_FALSE(model.profiling_available());
    model.setProfilingOn(true);
    model.setWaitNextLaunch(true);
    model.refresh();
    model.on_application_state(Qt::ApplicationSuspended);
    model.on_application_state(Qt::ApplicationActive);
    CHECK_FALSE(model.profiling_on());
    CHECK_FALSE(model.wait_next_launch());
    CHECK_FALSE(QFile::exists(dir.filePath("developer.ini")));
}
