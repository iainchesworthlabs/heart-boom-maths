// SPDX-License-Identifier: GPL-3.0-or-later
// What the trace says about the screen on show. Only a build with Tracy contains it.
#include "screen_marks.hpp"
#include "ui_support.hpp"

#include <catch2/catch_test_macros.hpp>

#include <QMetaObject>
#include <QQuickItem>
#include <QSize>
#include <QString>

using namespace hbm_test;
using heart_boom_maths::game::profiling::ScreenMarks;

TEST_CASE("The trace names the page on top, or the screen when there is no page", "[ui][profiling]")
{
    UiRig rig;
    const QmlHarness shell(&rig.controller, QStringLiteral("AppShell.qml"), QSize(390, 844));
    const auto* marks = new ScreenMarks(*shell.root()); // NOLINT(cppcoreguidelines-owning-memory): the shell owns it
    CHECK(marks->shown() == "title");

    REQUIRE(QMetaObject::invokeMethod(shell.root(), "showSettings"));
    CHECK(marks->shown() == "settings");
    REQUIRE(QMetaObject::invokeMethod(shell.root(), "showAbout"));
    CHECK(marks->shown() == "about");
    REQUIRE(QMetaObject::invokeMethod(shell.root(), "back"));
    REQUIRE(QMetaObject::invokeMethod(shell.root(), "back"));
    CHECK(marks->shown() == "title");

    rig.controller.startGame();
    CHECK(marks->shown() == "play");
}
