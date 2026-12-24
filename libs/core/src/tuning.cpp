// SPDX-License-Identifier: GPL-3.0-or-later
#include "heart_boom_maths/tuning.hpp"

#include "heart_boom_maths/tuning_data.hpp"

namespace heart_boom_maths
{

const Tuning& Tuning::defaults() noexcept
{
    return generated::TUNING_DEFAULTS;
}

std::string_view world_name(World world) noexcept
{
    switch (world)
    {
    case World::SUMS:
        return "sums";
    case World::NUMBER_BONDS:
        return "number_bonds";
    case World::TIMES_TABLES:
        return "times_tables";
    case World::SHARING:
        return "sharing";
    }
    return "";
}

std::optional<World> world_from_name(std::string_view name) noexcept
{
    for (int i = 0; i < WORLD_COUNT; ++i)
    {
        if (const auto world = static_cast<World>(i); name == world_name(world))
        {
            return world;
        }
    }
    return std::nullopt;
}

} // namespace heart_boom_maths
