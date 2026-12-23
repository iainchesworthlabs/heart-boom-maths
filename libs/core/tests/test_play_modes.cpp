// SPDX-License-Identifier: GPL-3.0-or-later
#include "heart_boom_maths/replay.hpp"
#include "heart_boom_maths/save_codec.hpp"
#include "heart_boom_maths/save_data.hpp"
#include "heart_boom_maths/save_merge.hpp"
#include "heart_boom_maths/session.hpp"

#include <catch2/catch_test_macros.hpp>

#include <algorithm>
#include <string>
#include <vector>

using namespace heart_boom_maths;

namespace
{

constexpr std::uint64_t SEED = 11;

const Tuning& tuning()
{
    return Tuning::defaults();
}

void answer(GameSession& s, bool correct)
{
    const int right = s.view().question.correct_tile;
    s.answer(correct ? right : (right + 1) % tuning().answer_tiles);
}

void answer_level(GameSession& s)
{
    while (s.view().state == SessionState::PLAYING)
    {
        answer(s, true);
    }
}

void tick(GameSession& s, int count)
{
    for (int i = 0; i < count; ++i)
    {
        s.tick();
    }
}

} // namespace

TEST_CASE("Calm has no timer", "[unit][session][modes]")
{
    GameSession s(tuning(), SEED);
    s.start_game(1, PlayMode::CALM);
    CHECK_FALSE(s.view().timed);
    const int before = s.view().ticks_left;
    tick(s, 100000);
    CHECK(s.view().state == SessionState::PLAYING);
    for (int i = 0; i < 9; ++i)
    {
        answer(s, false);
    }
    CHECK(s.view().state == SessionState::PLAYING);
    CHECK(s.view().ticks_left == before);
    CHECK_FALSE(s.view().alert);
    answer(s, false);
    CHECK(s.view().state == SessionState::LEVEL_CLEAR);
}

TEST_CASE("Calm pays the same coins as the normal game and no points", "[unit][session][modes]")
{
    GameSession calm(tuning(), SEED);
    GameSession classic(tuning(), SEED);
    calm.start_game(3, PlayMode::CALM);
    classic.start_game(3);
    answer_level(calm);
    answer_level(classic);
    CHECK(calm.view().wallet == classic.view().wallet);
    CHECK(calm.view().points == 0);
    CHECK(calm.view().multiplier == 1);
    CHECK(classic.view().points > 0);

    const std::vector<Event> events = calm.take_events();
    const auto cleared = std::ranges::find(events, EventKind::LEVEL_CLEARED, &Event::kind);
    REQUIRE(cleared != events.end());
    CHECK(cleared->perfect);
    CHECK(cleared->points == 0);
    CHECK(cleared->seconds_left == 0);
}

TEST_CASE("A Calm win leaves the win bonus to be won and goes on into endless", "[unit][session][modes]")
{
    GameSession s(tuning(), SEED);
    s.start_game(12, PlayMode::CALM);
    answer_level(s);
    REQUIRE(s.view().state == SessionState::WON);
    CHECK_FALSE(s.view().won_once);
    CHECK(s.view().wallet < tuning().win_bonus_coins);

    GameSession back(tuning(), SEED + 1);
    CHECK(back.restore(s.snapshot()));
    s.keep_going();
    CHECK(s.view().level == 13);
    s.pause();
    REQUIRE(back.restore(s.snapshot()));
    CHECK(back.view().mode == PlayMode::CALM);
    CHECK(back.state_hash() == s.state_hash());
}

TEST_CASE("Rush is one fuse that a right answer does not lengthen", "[unit][session][modes]")
{
    GameSession s(tuning(), SEED);
    s.start_game(4, PlayMode::RUSH);
    CHECK(s.view().questions_per_level == 0);
    CHECK(s.view().ticks_left == tuning().ticks(tuning().rush_seconds));
    tick(s, 100);
    const int before = s.view().ticks_left;
    answer(s, true);
    CHECK(s.view().ticks_left == before);
    CHECK(s.view().points == tuning().base_points);
    answer(s, false);
    CHECK(s.view().ticks_left == before - tuning().ticks(tuning().wrong_answer_seconds));

    tick(s, s.view().ticks_left - 1);
    CHECK(s.view().alert);
    CHECK(s.view().state == SessionState::PLAYING);
    s.tick();
    CHECK(s.view().state == SessionState::GAME_OVER);
    CHECK(s.view().game_over_reason == GameOverReason::BOMB);
}

TEST_CASE("Rush keeps dealing at every start level, with no repeat inside a set of ten", "[unit][session][modes]")
{
    for (int level = 1; level <= tuning().campaign_levels; ++level)
    {
        CAPTURE(level);
        GameSession s(tuning(), SEED);
        s.start_game(level, PlayMode::RUSH);
        std::vector<std::array<int, 4>> set;
        for (int i = 0; i < 200; ++i)
        {
            if (i % tuning().questions_per_level == 0)
            {
                set.clear();
            }
            const Question& q = s.view().question;
            // a + b and a - b share their terms, so the answer tells them apart.
            const std::array<int, 4> key{q.terms[0], q.terms[1], q.terms[2], q.answer};
            CHECK(std::ranges::find(set, key) == set.end());
            set.push_back(key);
            answer(s, true);
        }
        CHECK(s.view().state == SessionState::PLAYING);
        CHECK(s.view().level == level);
        CHECK(s.view().questions_answered == 200);

        s.pause();
        GameSession back(tuning(), SEED + 1);
        REQUIRE(back.restore(s.snapshot()));
        CHECK(back.state_hash() == s.state_hash());
    }
}

TEST_CASE("A snapshot that breaks the rules of its mode is refused", "[unit][session][modes]")
{
    const auto refused = [](const GameSession& s, std::size_t index, std::int64_t value)
    {
        std::vector<std::int64_t> values = s.snapshot();
        values.at(index) = value;
        GameSession back(tuning(), SEED);
        return !back.restore(values);
    };
    GameSession calm(tuning(), SEED);
    calm.start_game(2, PlayMode::CALM);
    calm.pause();
    CHECK(refused(calm, 6, 10));  // points
    CHECK(refused(calm, 9, 2));   // multiplier
    CHECK(refused(calm, 5, 100)); // a timer that moved
    CHECK(refused(calm, 31, 3));  // no such mode

    GameSession rush(tuning(), SEED);
    rush.start_game(2, PlayMode::RUSH);
    for (int i = 0; i < 12; ++i)
    {
        answer(rush, true);
    }
    rush.pause();
    CHECK(refused(rush, 2, 3));                                            // a level above the start level
    CHECK(refused(rush, 31, 0));                                           // twelve questions in a normal level
    CHECK(refused(rush, 1, static_cast<std::int64_t>(SessionState::WON))); // Rush has no win
}

TEST_CASE("The best Rush score is saved, merged and optional on reading", "[unit][save][merge][modes]")
{
    SaveData data;
    Player& player = data.shared.players[0];
    record_rush_best(player, 340);
    record_rush_best(player, 90);
    CHECK(player.rush_best == 340);
    CHECK(player.best == 0);

    std::string text = serialise(data).value();
    CHECK(parse_save(text).data == data);
    const std::string field = R"("rush_best":340,)";
    text.erase(text.find(field), field.size());
    CHECK(parse_save(text).data.shared.players[0].rush_best == 0);

    SharedData other;
    other.players[0].rush_best = 500;
    CHECK(merge(data.shared, other).value().players[0].rush_best == 500);
    CHECK(merge(other, data.shared).value().players[0].rush_best == 500);

    player.rush_best = -1;
    CHECK(validate(data).error() == SaveError::COUNTER_OUT_OF_RANGE);
}

TEST_CASE("A replay carries the mode", "[unit][replay][modes]")
{
    Replay replay;
    replay.seed = SEED;
    replay.commands = {{.action = ReplayAction::START_GAME, .level = 2, .mode = PlayMode::RUSH}};
    const std::string text = write_replay(replay);
    CHECK(parse_replay(text).value() == replay);
    std::string bad = text;
    bad.replace(bad.find("\"rush\""), 6, "\"fast\"");
    CHECK_FALSE(parse_replay(bad).has_value());
}
