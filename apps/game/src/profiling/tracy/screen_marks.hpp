// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <QObject>
#include <QString>

namespace heart_boom_maths::game::profiling
{

/// Sends a message to the trace each time another screen or page shows ("screen.play", "screen.settings"), so that a
/// slow frame can be put down to what the player had just opened. It reads the two properties of AppShell.qml that say
/// what is on show, so the QML has no profiling in it. Installed by profile_window(), only while the profiler runs.
class ScreenMarks : public QObject
{
    Q_OBJECT

public:
    /// `shell` is the AppShell of the loaded scene. This is its child, so it goes with it.
    explicit ScreenMarks(QObject& shell);

    /// The screen of the last message.
    [[nodiscard]] const QString& shown() const noexcept
    {
        return m_Shown;
    }

private slots:
    void update();

private:
    QObject& m_Shell;
    QString m_Shown;
};

} // namespace heart_boom_maths::game::profiling
