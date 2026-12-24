// SPDX-License-Identifier: GPL-3.0-or-later
#include "heart_boom_maths/tuning.hpp"
#include "level_text.hpp"

#include <catch2/catch_test_macros.hpp>

#include <string>

using namespace heart_boom_maths;
using namespace heart_boom_maths::game;

TEST_CASE("Every campaign level has words for what it asks", "[unit][level_text]")
{
    const Tuning& t = Tuning::defaults();
    CHECK(level_blurb(t, 1) == "add numbers up to 5");
    CHECK(level_blurb(t, 2) == "subtract numbers up to 5");
    CHECK(level_blurb(t, 3) == "add and subtract numbers up to 10");
    CHECK(level_blurb(t, 5) == "find the missing number, up to 20");
    CHECK(level_blurb(t, 6) == "add 3 numbers");
    CHECK(level_blurb(t, 8) == "add and subtract 3 numbers");
    CHECK(level_blurb(t, 10) == "add and subtract 4 numbers");
    CHECK(level_blurb(t, 12) == "add and subtract numbers up to 1000");
    for (int level = 1; level <= t.campaign_levels; ++level)
    {
        INFO(level);
        CHECK_FALSE(level_blurb(t, level).empty());
    }
}

TEST_CASE("Every level of the other worlds has words of its own", "[unit][level_text][worlds]")
{
    const Tuning& t = Tuning::defaults();
    const auto words = [&t](World world, int level) { return level_blurb(t, level, true, world); };
    CHECK(words(World::NUMBER_BONDS, 1) == "make 5 and 6");
    CHECK(words(World::NUMBER_BONDS, 5) == "make 11 to 15");
    CHECK(words(World::NUMBER_BONDS, 8) == "make 100, in 5s");
    CHECK(words(World::NUMBER_BONDS, 10) == "make 100");
    CHECK(words(World::TIMES_TABLES, 1) == "multiply by 2");
    CHECK(words(World::TIMES_TABLES, 4) == "multiply by 2, 5 and 10");
    CHECK(words(World::TIMES_TABLES, 12) == "find the missing number, all tables");
    CHECK(words(World::SHARING, 10) == "share by 7 and 8");
    CHECK(words(World::SHARING, 13) == "endless mode, with less time");
    CHECK(level_blurb(t, 13, false, World::SHARING) == "endless mode");
}

TEST_CASE("Levels past the campaign read as endless", "[unit][level_text]")
{
    const Tuning& t = Tuning::defaults();
    CHECK(level_blurb(t, t.campaign_levels + 1) == "endless mode, with less time and more difficult sums");
    CHECK(level_blurb(t, 40) == level_blurb(t, 13));
}

TEST_CASE("The next-up line names the level and what it asks", "[unit][level_text]")
{
    const Tuning& t = Tuning::defaults();
    CHECK(next_up_text(t, 6) == "Next: level 6, add 3 numbers");
    CHECK(next_up_text(t, 13) == "Next: level 13, endless mode, with less time and more difficult sums");
}

TEST_CASE("An endless level says nothing of time in a game with no timer", "[unit][level_text]")
{
    const Tuning& t = Tuning::defaults();
    CHECK(level_blurb(t, 13, false) == "endless mode, with more difficult sums");
    CHECK(next_up_text(t, 13, false) == "Next: level 13, endless mode, with more difficult sums");
}

TEST_CASE("A level number below 1 is read as level 1", "[unit][level_text]")
{
    const Tuning& t = Tuning::defaults();
    CHECK(level_blurb(t, 0) == level_blurb(t, 1));
}
