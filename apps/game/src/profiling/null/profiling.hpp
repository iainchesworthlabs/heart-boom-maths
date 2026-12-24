// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

// What the application adds to the profiling marks, compiled out. CMake picks this directory (src/profiling/null) when
// the build has no Tracy; src/profiling/tracy has the same names over Tracy. A build that is not profiled has no Tracy
// code, no listener and no cost, and does not need Tracy installed.

#include "heart_boom_maths/profile.hpp"
#include "profiling/profile_switch.hpp"

#include <QStringList>
#include <chrono>
#include <span>
#include <string_view>

class QQuickWindow;

namespace heart_boom_maths::game
{
class GameController;
}

namespace heart_boom_maths::game::profiling
{

inline constexpr bool ENABLED = profile::COMPILED_IN;

/// Whether a window is profiled from the start of the program, or from a later moment (the switch of the Developer
/// page).
enum class Attach
{
    AT_LAUNCH,
    LATER,
};

class Session
{
public:
    explicit Session(const StartupDecision& /*decision*/) noexcept {}

    // Called on an object, as its sibling must be.
    // NOLINTNEXTLINE(readability-convert-member-functions-to-static)
    void start() noexcept {}

    [[nodiscard]] static constexpr bool running() noexcept
    {
        return false;
    }

    [[nodiscard]] static bool wait_for_profiler(std::chrono::milliseconds /*timeout*/) noexcept
    {
        return false;
    }
};

inline void note_main_started() noexcept {}

inline void prepare_scene_graph_log(std::span<const std::string_view> /*arguments*/) noexcept {}

inline void profile_window(QQuickWindow& /*window*/, Attach /*attach*/) noexcept {}

[[nodiscard]] inline QStringList viewer_addresses()
{
    return {};
}

[[nodiscard]] inline bool start_profile_run(GameController& /*controller*/, QQuickWindow& /*window*/,
                                            std::span<const std::string_view> /*arguments*/) noexcept
{
    return false;
}

} // namespace heart_boom_maths::game::profiling
