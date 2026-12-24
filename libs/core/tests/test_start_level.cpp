// SPDX-License-Identifier: GPL-3.0-or-later
#include "heart_boom_maths/replay.hpp"
#include "heart_boom_maths/save_codec.hpp"
#include "heart_boom_maths/save_data.hpp"
#include "heart_boom_maths/save_merge.hpp"
#include "heart_boom_maths/session.hpp"
#include "session_test_support.hpp"

#include <catch2/catch_test_macros.hpp>

#include <algorithm>
#include <string>
#include <vector>

using namespace heart_boom_maths;

namespace
{

constexpr std::uint64_t SEED = 7;

// Answers every question of the level on screen correctly and returns its LEVEL_CLEARED event.
Event clear_level(GameSession& s)
{
    while (s.view().state == SessionState::PLAYING)
    {
        s.answer(s.view().question.correct_tile);
    }
    const std::vector<Event> events = s.take_events();
    const auto cleared = std::ranges::find(events, EventKind::LEVEL_CLEARED, &Event::kind);
    REQUIRE(cleared != events.end());
    return *cleared;
}

} // namespace

TEST_CASE("The points for a skipped level match the decision", "[unit][tuning]")
{
    CHECK(Tuning::defaults().skipped_level_points == 300); // DECISIONS.md, "After v1", decision 8
}

TEST_CASE("A game that starts at a later level is paid for the skipped levels when it clears that level",
          "[unit][session]")
{
    GameSession s(Tuning::defaults(), SEED);
    s.start_game(5);
    CHECK(s.view().level == 5);
    CHECK(s.view().start_level == 5);
    CHECK(s.view().points == 0);
    CHECK(s.view().ticks_left == s.view().ticks_total);
    static_cast<void>(s.take_events());

    const Event first = clear_level(s);
    CHECK(first.skipped_level_points == 4 * 300);
    CHECK(first.points == first.time_bonus_points + first.perfect_bonus_points + first.skipped_level_points);
    CHECK(first.total_points == s.view().points);

    s.next_level();
    CHECK(clear_level(s).skipped_level_points == 0);
}

TEST_CASE("A game that starts high and stops at once scores nothing", "[unit][session]")
{
    GameSession s(Tuning::defaults(), SEED);
    s.start_game(12);
    s.pause();
    s.quit();
    CHECK(s.view().state == SessionState::GAME_OVER);
    CHECK(s.view().points == 0);
}

TEST_CASE("The start level is held to the campaign", "[unit][session]")
{
    for (const auto& [asked, given] : {std::pair{-3, 1}, std::pair{0, 1}, std::pair{12, 12}, std::pair{13, 12}})
    {
        GameSession s(Tuning::defaults(), SEED);
        s.start_game(asked);
        CHECK(s.view().level == given);
    }
}

TEST_CASE("A saved run keeps its start level, so the skipped levels are still paid", "[unit][session]")
{
    GameSession s(Tuning::defaults(), SEED);
    s.start_game(3);
    s.pause();
    const std::vector<std::int64_t> values = s.snapshot();

    GameSession back(Tuning::defaults(), SEED + 1);
    REQUIRE(back.restore(values));
    back.resume();
    CHECK(clear_level(back).skipped_level_points == 2 * 300);

    // A start level above the level on screen, or none, is not a state a game can be in.
    for (const std::int64_t wrong : {std::int64_t{0}, std::int64_t{4}, std::int64_t{-1}})
    {
        std::vector<std::int64_t> bad = values;
        bad[30] = wrong;
        CHECK_FALSE(back.restore(bad));
    }
}

TEST_CASE("A player may start at level 1 and at any level cleared", "[unit][save]")
{
    Player player;
    CHECK(can_start_at(player, 1));
    CHECK_FALSE(can_start_at(player, 2));
    CHECK_FALSE(can_start_at(player, 0));

    record_level_cleared(player, 4);
    record_level_cleared(player, 2);
    CHECK(player.cleared == 4);
    CHECK(can_start_at(player, 4));
    CHECK_FALSE(can_start_at(player, 5));

    record_level_cleared(player, 15);
    CHECK(player.cleared == 12);
    CHECK(can_start_at(player, 12));
    CHECK_FALSE(can_start_at(player, 13));
}

TEST_CASE("The cleared level is saved, checked and merged", "[unit][save][merge]")
{
    SaveData data;
    data.shared.players[0].cleared = 6;
    const auto text = serialise(data);
    REQUIRE(text.has_value());
    CHECK(parse_save(*text).data == data);

    data.shared.players[0].cleared = 13;
    CHECK(validate(data).error() == SaveError::COUNTER_OUT_OF_RANGE);
    data.shared.players[0].cleared = -1;
    CHECK(validate(data).error() == SaveError::COUNTER_OUT_OF_RANGE);

    SharedData a;
    SharedData b;
    a.players[0].cleared = 3;
    b.players[0].cleared = 8;
    CHECK(merge(a, b).value().players[0].cleared == 8);
    CHECK(merge(b, a).value().players[0].cleared == 8);
}

TEST_CASE("A save from before start levels reads the win mark as every level cleared", "[unit][save]")
{
    for (const bool won : {false, true})
    {
        SaveData data;
        data.shared.players[0].won_once = won;
        std::string text = serialise(data).value();
        const std::string field = R"("cleared":0,)";
        const auto at = text.find(field);
        REQUIRE(at != std::string::npos);
        text.erase(at, field.size());
        CHECK(parse_save(text).data.shared.players[0].cleared == (won ? 12 : 0));
    }
}

TEST_CASE("A replay carries the start level", "[unit][replay]")
{
    Replay replay;
    replay.seed = SEED;
    replay.commands = {{.tick = 0, .action = ReplayAction::START_GAME, .level = 4}};
    const std::string text = write_replay(replay);
    CHECK(text.find("\"level\": 4") != std::string::npos);
    const auto read = parse_replay(text);
    REQUIRE(read.has_value());
    CHECK(*read == replay);
    CHECK(run_replay(*read).value().level == 4);

    std::string bad = text;
    bad.replace(bad.find("\"level\": 4"), 10, "\"level\": 13");
    CHECK_FALSE(parse_replay(bad).has_value());
}
