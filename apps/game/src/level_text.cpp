// SPDX-License-Identifier: GPL-3.0-or-later
#include "level_text.hpp"

#include <algorithm>
#include <cstddef>
#include <vector>

namespace heart_boom_maths::game
{

namespace
{

std::string operation_words(Operations operations)
{
    switch (operations)
    {
    case Operations::ADD:
        return "add";
    case Operations::TAKE_AWAY:
        return "subtract";
    case Operations::MIXED:
        return "add and subtract";
    }
    return "add";
}

std::string bond_words(const BondLevel& level)
{
    std::string text = "make " + std::to_string(level.smallest_total);
    if (level.largest_total > level.smallest_total)
    {
        text += level.largest_total == level.smallest_total + 1 ? " and " : " to ";
        text += std::to_string(level.largest_total);
    }
    if (level.part_step > 1)
    {
        text += ", in " + std::to_string(level.part_step) + "s";
    }
    return text;
}

/// The tables of a level: "7", "7 and 8", "2, 5 and 10".
std::string table_list(const TableLevel& level)
{
    std::vector<int> tables;
    for (int table = 1; table < 31; ++table)
    {
        if (level.has(table))
        {
            tables.push_back(table);
        }
    }
    std::string text;
    for (std::size_t i = 0; i < tables.size(); ++i)
    {
        if (i > 0)
        {
            text += i + 1 == tables.size() ? " and " : ", ";
        }
        text += std::to_string(tables[i]);
    }
    return text;
}

std::string times_words(const TableLevel& level)
{
    return level.missing_number ? "find the missing number, all tables" : "multiply by " + table_list(level);
}

std::string sharing_words(const TableLevel& level)
{
    return level.missing_number ? "find the missing number, all tables" : "share by " + table_list(level);
}

} // namespace

std::string level_blurb(const Tuning& tuning, int level, bool timed, World world)
{
    if (level > tuning.campaign_levels)
    {
        if (world != World::SUMS)
        {
            return timed ? "endless mode, with less time" : "endless mode";
        }
        return timed ? "endless mode, with less time and more difficult sums"
                     : "endless mode, with more difficult sums";
    }
    const std::size_t row = static_cast<std::size_t>(std::max(level, 1)) - 1;
    switch (world)
    {
    case World::SUMS:
        break;
    case World::NUMBER_BONDS:
        return bond_words(tuning.number_bonds_levels[row]);
    case World::TIMES_TABLES:
        return times_words(tuning.tables_levels[row]);
    case World::SHARING:
        return sharing_words(tuning.tables_levels[row]);
    }
    const LevelSpec& spec = tuning.levels[row];
    switch (spec.shape)
    {
    case QuestionShape::TWO_TERM:
        return operation_words(spec.operations) + " numbers up to " + std::to_string(spec.largest_number);
    case QuestionShape::MISSING_ADDEND:
        return "find the missing number, up to " + std::to_string(spec.largest_number);
    case QuestionShape::THREE_TERM:
        return operation_words(spec.operations) + " 3 numbers";
    case QuestionShape::FOUR_TERM:
        return operation_words(spec.operations) + " 4 numbers";
    case QuestionShape::MISSING_FIRST:
        break; // Number Bonds only
    }
    return {};
}

std::string next_up_text(const Tuning& tuning, int next_level, bool timed, World world)
{
    return "Next: level " + std::to_string(next_level) + ", " + level_blurb(tuning, next_level, timed, world);
}

} // namespace heart_boom_maths::game
