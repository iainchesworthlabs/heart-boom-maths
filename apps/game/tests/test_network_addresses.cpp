// SPDX-License-Identifier: GPL-3.0-or-later
#include "network_addresses.hpp"
#include "profile_build.hpp"
#include "profiling.hpp"

#include <catch2/catch_test_macros.hpp>

using namespace heart_boom_maths::game::profiling;

namespace
{

constexpr auto RUNS = QNetworkInterface::IsUp | QNetworkInterface::IsRunning;

QHostAddress at(const char* address)
{
    return QHostAddress(QString::fromLatin1(address));
}

} // namespace

TEST_CASE("The addresses for a viewer are those of the networks the device is on", "[unit][profiling]")
{
    CHECK(reachable_addresses({}).isEmpty());
    CHECK(reachable_addresses({
              {.flags = RUNS | QNetworkInterface::IsLoopBack, .addresses = {at("127.0.0.1")}},
              {.flags = RUNS | QNetworkInterface::IsPointToPoint, .addresses = {at("10.20.0.4")}},
              {.flags = QNetworkInterface::IsUp, .addresses = {at("192.0.2.1")}},
              {.flags = RUNS, .addresses = {at("fe80::1"), at("2001:db8::7"), at("169.254.1.1"), at("192.0.2.7")}},
          }) == QStringList{"192.0.2.7"});
    CHECK(reachable_addresses({{.flags = RUNS, .addresses = {at("fe80::1"), at("2001:db8::7")}}}) ==
          QStringList{"2001:db8::7"});
}

TEST_CASE("A desktop build gives the loopback address only", "[unit][profiling]")
{
    STATIC_REQUIRE(LOOPBACK_ONLY);
    CHECK(viewer_addresses() == QStringList{"127.0.0.1"});
}
