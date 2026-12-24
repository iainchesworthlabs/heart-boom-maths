// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <algorithm>
#include <array>
#include <optional>
#include <string_view>

namespace heart_boom_maths
{

enum class QuestionShape
{
    TWO_TERM,       // a + b, a - b
    MISSING_ADDEND, // a + ? = c, and in the other worlds a × ? = c and a ÷ ? = c
    THREE_TERM,     // a + b + c, a + b - c
    FOUR_TERM,      // a + b + c - d
    MISSING_FIRST,  // ? + b = c
};

enum class Operations
{
    ADD,
    TAKE_AWAY,
    MIXED,
};

/// One row of the campaign table (levels 1 to 12).
struct LevelSpec
{
    int level;
    QuestionShape shape;
    Operations operations;
    int largest_number;
};

/// What the questions of a game are about. Each world has levels 1 to 12 and the same endless timer.
enum class World
{
    SUMS,         // add and take away: the campaign table
    NUMBER_BONDS, // the missing part of a total
    TIMES_TABLES, // multiply
    SHARING,      // divide: the times tables from the other side
};

inline constexpr int WORLD_COUNT = 4;

/// The name a replay file and a save use for a world: "sums", "number_bonds", "times_tables" or "sharing".
[[nodiscard]] std::string_view world_name(World world) noexcept;
[[nodiscard]] std::optional<World> world_from_name(std::string_view name) noexcept;

/// One level of Number Bonds: a + ? = c and ? + b = c for every total in the range. Both parts are multiples of
/// `part_step`.
struct BondLevel
{
    int smallest_total;
    int largest_total;
    int part_step;
};

/// One level of Times Tables and of Sharing.
struct TableLevel
{
    int tables; // bit n is set for the table of n
    bool missing_number;

    [[nodiscard]] constexpr bool has(int table) const noexcept
    {
        return ((tables >> table) & 1) != 0;
    }
};

/// A run of this many correct answers in a row lifts the multiplier step to at least `step`.
struct MultiplierStep
{
    int run;
    int step;
};

/// The numbers that shape endless mode (level 13 onward). Let k be the endless level number, so level 13 is k = 1.
struct EndlessTuning
{
    int first_level;
    int largest_number;
    int level_seconds_start;
    int level_seconds_per_k;
    int level_seconds_floor;
    int bonus_seconds_start;
    int bonus_seconds_drop_every_k;
    int bonus_seconds_floor;
    int multi_term_percent_start;
    int multi_term_percent_end;
    int multi_term_percent_span_k;
    int wrong_answer_seconds;
    int alert_seconds;
};

/// Every number of the game. The members are in the order of libs/core/data/tuning.json, and the generated header
/// builds the release values from that file, so a balance change is a data change. All of it is integers: nothing here
/// is saved or replayed as a floating-point number.
struct Tuning
{
    int ticks_per_second;
    int questions_per_level;
    int answer_tiles;
    int campaign_levels;
    int level_seconds;
    int alert_seconds;
    int right_answer_seconds;
    int wrong_answer_seconds;
    bool right_answer_time_capped_at_level_time;
    int base_points;
    std::array<MultiplierStep, 2> multiplier_steps;
    int streak_bonus_coin_every;
    int time_bonus_points_per_second;
    int perfect_level_bonus_points;
    int perfect_level_coins;
    int win_bonus_coins;
    int skipped_level_points; // for each level below the start level, paid when the start level is cleared
    int rush_seconds;         // the one fuse of a Rush game
    int hint_cost_coins;
    int hint_tiles_removed;
    int top10_size;
    int max_players;
    int name_max_length;
    int operand_minimum;
    std::array<LevelSpec, 12> levels;
    EndlessTuning endless;
    std::array<BondLevel, 12> number_bonds_levels;
    int largest_factor; // each table goes from 1 to this
    std::array<TableLevel, 12> tables_levels;

    /// The release values, from libs/core/data/tuning.json.
    [[nodiscard]] static const Tuning& defaults() noexcept;

    /// The core counts time in whole ticks, never in a clock reading.
    [[nodiscard]] constexpr int ticks(int seconds) const noexcept
    {
        return seconds * ticks_per_second;
    }
};

/// Seconds on the timer at the start of endless level k (k >= 1).
[[nodiscard]] constexpr int endless_level_seconds(const EndlessTuning& e, int k) noexcept
{
    return std::max(e.level_seconds_start - e.level_seconds_per_k * k, e.level_seconds_floor);
}

/// Seconds a right answer adds in endless level k (k >= 1).
[[nodiscard]] constexpr int endless_bonus_seconds(const EndlessTuning& e, int k) noexcept
{
    return std::max(e.bonus_seconds_start - (k - 1) / e.bonus_seconds_drop_every_k, e.bonus_seconds_floor);
}

/// Share of three- and four-term questions in endless level k (k >= 1), in whole percent.
[[nodiscard]] constexpr int endless_multi_term_percent(const EndlessTuning& e, int k) noexcept
{
    const int span = e.multi_term_percent_end - e.multi_term_percent_start;
    return std::min(e.multi_term_percent_start + (k - 1) * span / e.multi_term_percent_span_k,
                    e.multi_term_percent_end);
}

/// The alert zone as a share of the whole fuse, rounded to the nearest whole percent.
[[nodiscard]] constexpr int alert_share_percent(int level_seconds, int alert_seconds) noexcept
{
    return (alert_seconds * 100 + level_seconds / 2) / level_seconds;
}

} // namespace heart_boom_maths
