// SPDX-License-Identifier: GPL-3.0-or-later
#include "developer_model.hpp"

#include <QDir>
#include <QSettings>
#include <utility>

namespace heart_boom_maths::game
{

namespace
{

constexpr auto SETTINGS_FILE_NAME = "developer.ini";

QString profiling_key()
{
    return QStringLiteral("developer/profiling");
}

QString launch_wait_key()
{
    return QStringLiteral("developer/wait-next-launch");
}

} // namespace

DeveloperSettings::DeveloperSettings(QString path) : m_Path(std::move(path)) {}

DeveloperSettings DeveloperSettings::in_directory(const QString& directory)
{
    return DeveloperSettings(QDir(directory).filePath(QLatin1String(SETTINGS_FILE_NAME)));
}

bool DeveloperSettings::read(const QString& key) const
{
    return !m_Path.isEmpty() && QSettings(m_Path, QSettings::IniFormat).value(key, false).toBool();
}

void DeveloperSettings::write(const QString& key, bool on) const
{
    if (m_Path.isEmpty())
    {
        return;
    }
    QSettings settings(m_Path, QSettings::IniFormat);
    if (on)
    {
        settings.setValue(key, true);
    }
    else
    {
        settings.remove(key);
    }
}

bool DeveloperSettings::profiling() const
{
    return read(profiling_key());
}

void DeveloperSettings::set_profiling(bool on) const
{
    write(profiling_key(), on);
}

bool DeveloperSettings::launch_wait() const
{
    return read(launch_wait_key());
}

void DeveloperSettings::set_launch_wait(bool on) const
{
    write(launch_wait_key(), on);
}

bool DeveloperSettings::take_launch_wait() const
{
    const bool on = launch_wait();
    if (on)
    {
        set_launch_wait(false);
    }
    return on;
}

DeveloperModel::DeveloperModel(ProfilerControl profiler, DeveloperSettings settings, QObject* parent)
    : QObject(parent), m_Profiler(std::move(profiler)), m_Settings(std::move(settings))
{
}

bool DeveloperModel::profiling_available() const
{
    return m_Profiler.available;
}

bool DeveloperModel::loopback_only() const
{
    return m_Profiler.loopback_only;
}

bool DeveloperModel::started() const
{
    return m_Profiler.available && m_Profiler.started();
}

bool DeveloperModel::profiling_on() const
{
    return m_Profiler.available && m_Settings.profiling();
}

DeveloperModel::ProfilingStatus DeveloperModel::profiling_status() const
{
    if (!started())
    {
        return ProfilingStatus::Off;
    }
    if (m_Profiler.connected())
    {
        return ProfilingStatus::Connected;
    }
    return profiling_on() ? ProfilingStatus::Listening : ProfilingStatus::Stopping;
}

QStringList DeveloperModel::addresses() const
{
    return started() ? m_Profiler.addresses() : QStringList();
}

bool DeveloperModel::wait_next_launch() const
{
    return m_Profiler.available && m_Settings.launch_wait();
}

int DeveloperModel::launch_wait_seconds() noexcept
{
    return static_cast<int>(LAUNCH_WAIT.count());
}

void DeveloperModel::setProfilingOn(bool on)
{
    if (!m_Profiler.available)
    {
        return;
    }
    m_Settings.set_profiling(on);
    if (on && !started())
    {
        m_Profiler.start();
    }
    emit changed();
}

void DeveloperModel::setWaitNextLaunch(bool on)
{
    if (!m_Profiler.available)
    {
        return;
    }
    m_Settings.set_launch_wait(on);
    emit changed();
}

void DeveloperModel::refresh()
{
    const ProfilingStatus status = profiling_status();
    const QStringList found = addresses();
    if (status != m_SeenStatus || found != m_SeenAddresses)
    {
        m_SeenStatus = status;
        m_SeenAddresses = found;
        emit changed();
    }
}

void DeveloperModel::on_application_state(Qt::ApplicationState state)
{
    if (state == Qt::ApplicationSuspended)
    {
        m_Suspended = true;
    }
    else if (Qt::ApplicationStates(state).testFlag(Qt::ApplicationActive) && std::exchange(m_Suspended, false) &&
             started())
    {
        m_Profiler.listen_again();
    }
}

} // namespace heart_boom_maths::game
