// SPDX-License-Identifier: GPL-3.0-or-later
#include "level_text.hpp"

#include <algorithm>
#include <cstddef>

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

} // namespace

std::string level_blurb(const Tuning& tuning, int level, bool timed)
{
    if (level > tuning.campaign_levels)
    {
        return timed ? "endless mode, with less time and more difficult sums"
                     : "endless mode, with more difficult sums";
    }
    const LevelSpec& spec = tuning.levels[static_cast<std::size_t>(std::max(level, 1)) - 1];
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

std::string next_up_text(const Tuning& tuning, int next_level, bool timed)
{
    return "Next: level " + std::to_string(next_level) + ", " + level_blurb(tuning, next_level, timed);
}

} // namespace heart_boom_maths::game
