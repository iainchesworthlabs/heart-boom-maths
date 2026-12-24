// SPDX-License-Identifier: GPL-3.0-or-later
#include "screen_marks.hpp"

#include "profiling.hpp"

#include <QByteArray>
#include <QMetaMethod>
#include <QMetaObject>
#include <QMetaProperty>
#include <QVariant>
#include <string_view>

namespace heart_boom_maths::game::profiling
{

ScreenMarks::ScreenMarks(QObject& shell) : QObject(&shell), m_Shell(shell)
{
    const QMetaMethod changed = metaObject()->method(metaObject()->indexOfSlot("update()"));
    for (const char* name : {"screen", "page"})
    {
        const QMetaProperty property = shell.metaObject()->property(shell.metaObject()->indexOfProperty(name));
        connect(&shell, property.notifySignal(), this, changed);
    }
    update();
}

void ScreenMarks::update()
{
    // A page lies over the screen, so it is what the player sees.
    const QString page = m_Shell.property("page").toString();
    const QString now = page.isEmpty() ? m_Shell.property("screen").toString() : page;
    if (now == m_Shown)
    {
        return;
    }
    m_Shown = now;
    const QByteArray text = "screen." + now.toUtf8();
    HBM_MESSAGE_DYNAMIC((std::string_view{text.constData(), static_cast<std::size_t>(text.size())}));
}

} // namespace heart_boom_maths::game::profiling
