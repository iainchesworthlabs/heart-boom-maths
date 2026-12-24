// SPDX-License-Identifier: GPL-3.0-or-later
// The Developer page, from the taps on the version to its switches.
#include "ui_support.hpp"

#include <catch2/catch_test_macros.hpp>

#include <QTest>

using namespace heart_boom_maths::game;
using namespace hbm_test;

namespace
{

constexpr QSize PHONE(390, 844);

struct DeveloperRig
{
    [[nodiscard]] bool visible(const char* name) const
    {
        const QQuickItem* item = h.find_item(QLatin1String(name));
        return item != nullptr && item->isVisible();
    }

    [[nodiscard]] QString text_of(const char* name) const
    {
        return property_of(h.find(QLatin1String(name)), "text").toString();
    }

    void tap(const char* name)
    {
        QQuickItem* item = h.find_item(QLatin1String(name));
        REQUIRE(item != nullptr);
        click(item);
        h.settle();
    }

    void open_about()
    {
        tap("settingsButton");
        tap("aboutButton");
        REQUIRE(visible("aboutScreen"));
    }

    void tap_version(int times)
    {
        for (int i = 0; i < times; ++i)
        {
            tap("aboutVersion");
        }
    }

    UiRig rig;
    QmlHarness h{&rig.controller, QStringLiteral("AppShell.qml"), PHONE};
};

} // namespace

TEST_CASE("Five taps on the version show the Developer row, and the gate is in front of its page",
          "[ui][developer][gate]")
{
    DeveloperRig s;
    s.open_about();
    CHECK_FALSE(s.visible("developerButton"));
    s.tap_version(4);
    CHECK_FALSE(s.visible("developerButton"));
    s.tap_version(1);
    REQUIRE(s.visible("developerButton"));

    // The list has gone to the new row, so a phone shows it whole.
    const QQuickItem* row = s.h.find_item(QStringLiteral("developerButton"));
    CHECK(row->mapToScene(QPointF(0, row->height())).y() <= PHONE.height());
    s.tap("developerButton");
    REQUIRE(s.rig.controller.gate_active());
    CHECK(s.rig.controller.gate_purpose() == GameController::GatePurpose::Developer);
    CHECK(s.text_of("gatePromptText") == "To open the developer page, type this number:");
    CHECK_FALSE(s.visible("developerScreen"));

    // CANCEL leaves the page closed.
    s.tap("cancelButton");
    CHECK_FALSE(s.visible("developerScreen"));
    s.tap("developerButton");
    REQUIRE(s.rig.controller.submitGate(QString::number(UiRig::gate_challenge(1).number)));
    s.h.settle();
    CHECK(s.visible("developerScreen"));
    CHECK(s.rig.links.opened.empty());
    CHECK(s.rig.profiler.starts == 0); // the page alone starts nothing

    // Back goes to About, and a new visit to About hides the row again.
    s.tap("backButton");
    CHECK_FALSE(s.visible("developerScreen"));
    CHECK(s.visible("aboutScreen"));
    CHECK_FALSE(s.visible("developerButton"));
}

TEST_CASE("The Developer page starts the profiler and shows where to connect", "[ui][developer]")
{
    DeveloperRig s;
    s.rig.controller.requestDeveloper();
    REQUIRE(s.rig.controller.submitGate(QString::number(UiRig::gate_challenge(0).number)));
    s.h.settle();
    REQUIRE(s.visible("developerScreen"));
    CHECK(s.text_of("profilingStatus") == "Off. No program can connect to the game.");
    CHECK_FALSE(s.visible("profilerAddresses"));

    s.tap("profilingSwitch");
    CHECK(s.rig.profiler.starts == 1);
    CHECK(s.text_of("profilerAddresses") == "192.0.2.7");
    CHECK(s.visible("profilerAddresses"));

    s.rig.profiler.connected = true;
    s.rig.developer.refresh();
    s.h.settle();
    CHECK(s.text_of("profilingStatus") == "Tracy is connected.");
    CHECK(s.visible("launchWaitSwitch"));
}
