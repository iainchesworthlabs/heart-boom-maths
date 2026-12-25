// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <QtCore/qnamespace.h>

#include <QObject>
#include <QString>
#include <QStringList>
#include <chrono>
#include <functional>

namespace heart_boom_maths::game
{

/// How long a launch waits for Tracy when the Developer page asked it to: long enough to press Connect on the computer,
/// and well inside the time iOS gives a launch before it ends the program.
inline constexpr std::chrono::seconds LAUNCH_WAIT{10};

/// The switches of the Developer page. They are in a small file of their own and not in the save: they are read before
/// the application object exists, so that a launch can be profiled, and they are never synchronised or merged. An empty
/// path keeps nothing.
class DeveloperSettings
{
public:
    explicit DeveloperSettings(QString path = {});

    /// The settings file in the folder of the save.
    [[nodiscard]] static DeveloperSettings in_directory(const QString& directory);

    [[nodiscard]] bool profiling() const;
    void set_profiling(bool on) const;

    /// Whether the next launch waits for Tracy.
    [[nodiscard]] bool launch_wait() const;
    void set_launch_wait(bool on) const;
    /// Reads it and removes it. It is for one launch, so a launch that ends badly does not leave every later one
    /// waiting.
    [[nodiscard]] bool take_launch_wait() const;

private:
    [[nodiscard]] bool read(const QString& key) const;
    void write(const QString& key, bool on) const;

    QString m_Path;
};

/// The profiler as the Developer page sees it. The default is a build that has none, and tests give one that opens no
/// port.
struct ProfilerControl
{
    bool available = false;
    /// Only a program on the same machine can connect. False on iPhone and iPad, where no viewer can run.
    bool loopback_only = true;
    std::function<void()> start;
    std::function<bool()> started;
    std::function<bool()> connected;
    std::function<void()> listen_again;
    /// The addresses at which a viewer reaches this device.
    std::function<QStringList()> addresses;
};

/// What the Developer page shows: the switch that starts Tracy's profiler, what the profiler does now, and the switch
/// that makes the next launch wait for a viewer. Nothing starts here unless a person turns a switch on.
class DeveloperModel : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool profilingAvailable READ profiling_available CONSTANT FINAL)
    Q_PROPERTY(bool loopbackOnly READ loopback_only CONSTANT FINAL)
    /// Whether the profiler starts with the game.
    Q_PROPERTY(bool profilingOn READ profiling_on NOTIFY changed FINAL)
    Q_PROPERTY(ProfilingStatus profilingStatus READ profiling_status NOTIFY changed FINAL)
    /// The addresses to type in Tracy while the profiler runs. Empty when it does not, or on no network.
    Q_PROPERTY(QStringList addresses READ addresses NOTIFY changed FINAL)
    Q_PROPERTY(bool waitNextLaunch READ wait_next_launch NOTIFY changed FINAL)
    Q_PROPERTY(int launchWaitSeconds READ launch_wait_seconds CONSTANT FINAL)

    // NOLINTBEGIN(readability-identifier-naming): QML sees these names, so enumerators are PascalCase and invokables
    // are camelCase (CLAUDE.md, Conventions).
public:
    enum class ProfilingStatus
    {
        Off,
        Listening,
        Connected,
        /// Switched off, and it runs until the game closes: Tracy cannot stop while the threads of the game use it.
        Stopping,
    };
    Q_ENUM(ProfilingStatus)

    explicit DeveloperModel(ProfilerControl profiler = {}, DeveloperSettings settings = DeveloperSettings(),
                            QObject* parent = nullptr);

    [[nodiscard]] bool profiling_available() const;
    [[nodiscard]] bool loopback_only() const;
    [[nodiscard]] bool profiling_on() const;
    [[nodiscard]] ProfilingStatus profiling_status() const;
    [[nodiscard]] QStringList addresses() const;
    [[nodiscard]] bool wait_next_launch() const;
    [[nodiscard]] static int launch_wait_seconds() noexcept;

    /// On starts the profiler now and at every launch. Off is for the next launch.
    Q_INVOKABLE void setProfilingOn(bool on);
    /// It starts nothing now.
    Q_INVOKABLE void setWaitNextLaunch(bool on);
    /// Looks at the profiler again. The page asks each second, because Tracy does not say when a viewer connects and
    /// the device can join another network.
    Q_INVOKABLE void refresh();
    // NOLINTEND(readability-identifier-naming)

    /// iOS takes the port from a program that it suspends, so the profiler opens it again when the game comes back.
    void on_application_state(Qt::ApplicationState state);

signals:
    void changed();

private:
    [[nodiscard]] bool started() const;

    ProfilerControl m_Profiler;
    DeveloperSettings m_Settings;
    ProfilingStatus m_SeenStatus = ProfilingStatus::Off;
    QStringList m_SeenAddresses;
    bool m_Suspended = false;
};

} // namespace heart_boom_maths::game
