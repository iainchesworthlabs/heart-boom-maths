// SPDX-License-Identifier: GPL-3.0-or-later
#include "heart_boom_maths/question_generator.hpp"
#include "heart_boom_maths/replay.hpp"
#include "heart_boom_maths/save_codec.hpp"
#include "heart_boom_maths/save_data.hpp"
#include "heart_boom_maths/save_merge.hpp"
#include "heart_boom_maths/session.hpp"

#include <catch2/catch_test_macros.hpp>
#include <catch2/generators/catch_generators.hpp>

#include <algorithm>
#include <array>
#include <set>
#include <string>
#include <vector>

using namespace heart_boom_maths;

namespace
{

constexpr std::uint64_t SEED = 23;
constexpr std::array<World, 3> NEW_WORLDS{World::NUMBER_BONDS, World::TIMES_TABLES, World::SHARING};

const Tuning& tuning()
{
    return Tuning::defaults();
}

int apply(Operator op, int a, int b)
{
    switch (op)
    {
    case Operator::ADD:
        return a + b;
    case Operator::SUBTRACT:
        return a - b;
    case Operator::MULTIPLY:
        return a * b;
    case Operator::DIVIDE:
        REQUIRE(b != 0);
        REQUIRE(a % b == 0);
        return a / b;
    }
    return 0;
}

/// Puts the answer in the sentence and checks that it is true.
void check_true(const Question& q)
{
    const Operator op = q.operators[0];
    switch (q.shape)
    {
    case QuestionShape::TWO_TERM:
        CHECK(apply(op, q.terms[0], q.terms[1]) == q.answer);
        break;
    case QuestionShape::MISSING_ADDEND:
        CHECK(apply(op, q.terms[0], q.answer) == q.terms[1]);
        break;
    case QuestionShape::MISSING_FIRST:
        CHECK(apply(op, q.answer, q.terms[0]) == q.terms[1]);
        break;
    default:
        FAIL("a shape that no new world deals");
    }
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

std::vector<int> tables_of(int level)
{
    const TableLevel& row = tuning().tables_levels[static_cast<std::size_t>(level) - 1];
    std::vector<int> tables;
    for (int table = 0; table < 31; ++table)
    {
        if (row.has(table))
        {
            tables.push_back(table);
        }
    }
    return tables;
}

} // namespace

TEST_CASE("The ladders of the new worlds are the ones in the spec", "[unit][worlds][tuning]")
{
    const std::vector<std::vector<int>> ladder{{2},
                                               {10},
                                               {5},
                                               {2, 5, 10},
                                               {3},
                                               {4},
                                               {2, 3, 4, 5, 10},
                                               {6},
                                               {9},
                                               {7, 8},
                                               {11, 12},
                                               {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}};
    for (int level = 1; level <= tuning().campaign_levels; ++level)
    {
        CAPTURE(level);
        CHECK(tables_of(level) == ladder[static_cast<std::size_t>(level) - 1]);
        CHECK(tuning().tables_levels[static_cast<std::size_t>(level) - 1].missing_number == (level == 12));
        const BondLevel& bond = tuning().number_bonds_levels[static_cast<std::size_t>(level) - 1];
        CHECK(bond.smallest_total <= bond.largest_total);
        CHECK(bond.smallest_total % bond.part_step == 0);
    }
    CHECK(tuning().largest_factor == 12);
}

TEST_CASE("Every question of a new world is true, different and enough for a level", "[unit][worlds][generator]")
{
    for (const World world : NEW_WORLDS)
    {
        for (int level = 1; level <= tuning().campaign_levels; ++level)
        {
            CAPTURE(world_name(world), level);
            const std::vector<Question> all = list_world_level(tuning(), world, level);
            CHECK(all.size() >= static_cast<std::size_t>(tuning().questions_per_level));
            std::set<std::array<int, 4>> seen;
            for (const Question& q : all)
            {
                check_true(q);
                CHECK(q.answer >= 1);
                CHECK(seen.insert({static_cast<int>(q.shape), static_cast<int>(q.operators[0]), q.terms[0], q.terms[1]})
                          .second);
            }
        }
    }
    CHECK(list_world_level(tuning(), World::SUMS, 1).empty());
}

TEST_CASE("Each world deals its own operation from the tables of the level", "[unit][worlds][generator]")
{
    for (int level = 1; level <= tuning().campaign_levels; ++level)
    {
        CAPTURE(level);
        const std::vector<int> tables = tables_of(level);
        const auto listed = [&](int n) { return std::ranges::find(tables, n) != tables.end(); };
        for (const Question& q : list_world_level(tuning(), World::NUMBER_BONDS, level))
        {
            CHECK(q.operators[0] == Operator::ADD);
            CHECK(q.answer + q.terms[0] == q.terms[1]);
        }
        for (const Question& q : list_world_level(tuning(), World::TIMES_TABLES, level))
        {
            CHECK(q.operators[0] == Operator::MULTIPLY);
            CHECK((q.shape == QuestionShape::MISSING_ADDEND) == (level == 12));
            const int other = level == 12 ? q.answer : q.terms[1];
            CHECK((listed(q.terms[0]) || listed(other)));
        }
        for (const Question& q : list_world_level(tuning(), World::SHARING, level))
        {
            CHECK(q.operators[0] == Operator::DIVIDE);
            CHECK(listed(level == 12 ? q.answer : q.terms[1]));
        }
    }
    // Both ways round, and the square once.
    CHECK(list_world_level(tuning(), World::TIMES_TABLES, 1).size() == 23);
    CHECK(list_world_level(tuning(), World::SHARING, 1).size() == 12);
}

TEST_CASE("The tiles of a new world are four different numbers the answer hides among", "[unit][worlds][generator]")
{
    for (const World world : NEW_WORLDS)
    {
        for (int level = 1; level <= tuning().campaign_levels; ++level)
        {
            CAPTURE(world_name(world), level);
            const int step = world == World::NUMBER_BONDS
                                 ? tuning().number_bonds_levels[static_cast<std::size_t>(level) - 1].part_step
                                 : 1;
            QuestionGenerator generator(tuning());
            Rng rng(SEED);
            int smallest = 0;
            int largest = 0;
            for (int round = 0; round < 40; ++round)
            {
                generator.begin_level(level, rng, world);
                std::set<std::pair<int, std::pair<int, int>>> dealt;
                for (int i = 0; i < tuning().questions_per_level; ++i)
                {
                    const Question q = generator.next(rng);
                    check_true(q);
                    CHECK(dealt.insert({static_cast<int>(q.shape), {q.terms[0], q.terms[1]}}).second);
                    CHECK(q.tiles[static_cast<std::size_t>(q.correct_tile)] == q.answer);
                    CHECK(std::set<int>(q.tiles.begin(), q.tiles.end()).size() == q.tiles.size());
                    for (const int tile : q.tiles)
                    {
                        CHECK(tile >= 0);
                        // A tile that is not a multiple of the step would give itself away.
                        CHECK(tile % step == 0);
                        if (world == World::NUMBER_BONDS)
                        {
                            CHECK(tile <= q.terms[1]);
                        }
                    }
                    smallest += *std::ranges::min_element(q.tiles) == q.answer ? 1 : 0;
                    largest += *std::ranges::max_element(q.tiles) == q.answer ? 1 : 0;
                }
            }
            // 400 questions: always taking the smallest or the largest tile must not beat the game.
            CHECK(smallest < 200);
            CHECK(largest < 200);
        }
    }
}

TEST_CASE("A saved generator of a new world deals the same questions", "[unit][worlds][generator]")
{
    const World world = GENERATE(World::NUMBER_BONDS, World::TIMES_TABLES, World::SHARING);
    const int level = GENERATE(1, 11, 12, 20);
    CAPTURE(world_name(world), level);
    QuestionGenerator generator(tuning());
    Rng rng(SEED);
    generator.begin_level(level, rng, world);
    static_cast<void>(generator.next(rng));
    const std::vector<std::int64_t> good = generator.snapshot();
    QuestionGenerator back(tuning());
    REQUIRE(back.restore(good));
    CHECK(back.world() == world);
    CHECK(back.snapshot() == good);
    Rng other(SEED);
    other.set_state(rng.state());
    // Past the end of the list too, where it is dealt afresh.
    for (int i = 0; i < 70; ++i)
    {
        const Question a = generator.next(rng);
        const Question b = back.next(other);
        CHECK(a.terms == b.terms);
        CHECK(a.tiles == b.tiles);
    }

    const auto refused = [&](std::size_t index, std::int64_t value)
    {
        std::vector<std::int64_t> bad = good;
        bad.at(index) = value;
        return !back.restore(bad);
    };
    CHECK(refused(1, 1));       // these worlds are never redrawn
    CHECK(refused(3, 0));       // the same places are not questions of Sums
    CHECK(refused(4, -1));      // no such place
    CHECK(refused(4, 100000));  // past the end of the level
    CHECK(refused(4, good[5])); // twice
}

TEST_CASE("A game in a new world plays to its win and leaves the win bonus", "[unit][worlds][session]")
{
    const World world = GENERATE(World::NUMBER_BONDS, World::TIMES_TABLES, World::SHARING);
    CAPTURE(world_name(world));
    GameSession s(tuning(), SEED);
    s.start_game(1, PlayMode::CLASSIC, world);
    for (int level = 1; level < tuning().campaign_levels; ++level)
    {
        answer_level(s);
        REQUIRE(s.view().state == SessionState::LEVEL_CLEAR);
        s.next_level();
    }
    answer_level(s);
    REQUIRE(s.view().state == SessionState::WON);
    CHECK(s.view().points > 0);
    CHECK(s.view().wallet < tuning().win_bonus_coins);
    CHECK_FALSE(s.view().won_once);

    GameSession back(tuning(), SEED + 1);
    REQUIRE(back.restore(s.snapshot()));
    s.keep_going();
    CHECK(s.view().endless);
    CHECK(s.view().ticks_total == tuning().ticks(endless_level_seconds(tuning().endless, 1)));
    answer(s, true);
    s.pause();
    REQUIRE(back.restore(s.snapshot()));
    CHECK(back.view().world == world);
    CHECK(back.state_hash() == s.state_hash());

    std::vector<std::int64_t> bad = s.snapshot();
    bad.at(32) = static_cast<std::int64_t>(World::SUMS); // the generator is in another world
    CHECK_FALSE(back.restore(bad));
    bad.at(32) = WORLD_COUNT;
    CHECK_FALSE(back.restore(bad));
}

TEST_CASE("Calm and Rush play in every world", "[unit][worlds][session][modes]")
{
    for (const World world : NEW_WORLDS)
    {
        CAPTURE(world_name(world));
        GameSession calm(tuning(), SEED);
        calm.start_game(1, PlayMode::CALM, world);
        answer_level(calm);
        CHECK(calm.view().state == SessionState::LEVEL_CLEAR);
        CHECK(calm.view().points == 0);

        GameSession rush(tuning(), SEED);
        rush.start_game(1, PlayMode::RUSH, world);
        for (int i = 0; i < 100; ++i)
        {
            answer(rush, true);
        }
        CHECK(rush.view().questions_answered == 100);
        CHECK(rush.view().level == 1);
    }
}

TEST_CASE("Each world keeps its own progress and its own top 10", "[unit][worlds][save]")
{
    SaveData data;
    Player& player = data.shared.players[0];
    record_level_cleared(player, 4, tuning(), World::TIMES_TABLES);
    record_rush_best(player, 90, World::SHARING);
    CHECK(can_start_at(player, 4, tuning(), World::TIMES_TABLES));
    CHECK_FALSE(can_start_at(player, 2, tuning(), World::SHARING));
    CHECK_FALSE(can_start_at(player, 2));

    CHECK(record_score(data, FIRST_PLAYER_ID, "ADA", 700, tuning(), World::TIMES_TABLES).value() == 1);
    CHECK(record_score(data, FIRST_PLAYER_ID, "ADA", 50).value() == 1);
    CHECK(data.shared.top10.size() == 1);
    CHECK(top10_of(data.shared, World::TIMES_TABLES).size() == 1);
    CHECK(progress_of(data.shared.players[0], World::TIMES_TABLES) == WorldProgress{700, 4, 0});
    CHECK(progress_of(data.shared.players[0], World::SUMS).best == 50);

    const std::string text = serialise(data).value();
    CHECK(parse_save(text).data == data);
    // The writer keeps the keys in the order json::write would.
    CHECK(json::write(json::parse(text, json::Limits{}).value()) == text);

    // An empty device id is replaced in every list, and an id in use in any list is refused.
    const std::string id = hex_id(5);
    REQUIRE(assign_device_id(data, id).has_value());
    CHECK(top10_of(data.shared, World::TIMES_TABLES)[0].device == id);
    data.device.id.clear();
    data.shared.top10.clear();
    CHECK_FALSE(assign_device_id(data, id).has_value());
}

TEST_CASE("The worlds of two devices are merged world by world", "[unit][worlds][merge]")
{
    SaveData a;
    SaveData b;
    a.device.id = hex_id(1);
    b.device.id = hex_id(2);
    REQUIRE(record_score(a, FIRST_PLAYER_ID, "ADA", 300, tuning(), World::SHARING).has_value());
    REQUIRE(record_score(b, FIRST_PLAYER_ID, "BEN", 500, tuning(), World::SHARING).has_value());
    REQUIRE(record_score(b, FIRST_PLAYER_ID, "BEN", 20, tuning(), World::NUMBER_BONDS).has_value());
    record_level_cleared(a.shared.players[0], 6, tuning(), World::SHARING);
    record_level_cleared(b.shared.players[0], 2, tuning(), World::SHARING);
    record_rush_best(b.shared.players[0], 40, World::SHARING);

    const SharedData one = merge(a.shared, b.shared).value();
    CHECK(one == merge(b.shared, a.shared).value());
    CHECK(one == merge(one, a.shared).value());
    CHECK(top10_of(one, World::SHARING).size() == 2);
    CHECK(top10_of(one, World::SHARING)[0].name == "BEN");
    CHECK(top10_of(one, World::NUMBER_BONDS).size() == 1);
    CHECK(one.top10.empty());
    CHECK(progress_of(one.players[0], World::SHARING) == WorldProgress{500, 6, 40});

    // The next entry of a device takes a number that none of its entries has, in any world.
    SaveData older;
    older.device.id = hex_id(2);
    REQUIRE(adopt_shared(older, one, hex_id(9)).has_value());
    CHECK(older.device.next_seq == 3);
}

TEST_CASE("A damaged world in a save is refused", "[unit][worlds][save]")
{
    SaveData data;
    data.shared.players[0].worlds[0].cleared = static_cast<std::int64_t>(tuning().campaign_levels) + 1;
    CHECK(validate(data).error() == SaveError::COUNTER_OUT_OF_RANGE);
    data.shared.players[0].worlds[0] = {10, 1, 0};
    std::string text = serialise(data).value();
    const std::string field = R"("number_bonds":{"best":10,)";
    text.replace(text.find(field), field.size(), R"("number_bonds":{"best":"x",)");
    CHECK(parse_save(text).damage == SaveError::WRONG_TYPE);

    SaveData list;
    list.shared.world_top10[1] = {{"ADA", 5, "", 1}, {"BEN", 9, "", 2}};
    CHECK(validate(list).error() == SaveError::TOP10_NOT_SORTED);
}

TEST_CASE("A replay carries the world", "[unit][worlds][replay]")
{
    Replay replay;
    replay.seed = SEED;
    replay.commands = {{.action = ReplayAction::START_GAME, .world = World::SHARING}};
    std::string text = write_replay(replay);
    CHECK(parse_replay(text).value() == replay);
    text.replace(text.find("\"sharing\""), 9, "\"nowhere\"");
    CHECK_FALSE(parse_replay(text).has_value());
}
