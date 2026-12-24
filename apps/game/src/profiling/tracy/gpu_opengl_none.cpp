// SPDX-License-Identifier: GPL-3.0-or-later
// macOS: OpenGL timestamps are unreliable there and Tracy leaves them out, and Qt Quick renders with Metal. CMake
// compiles this file on Apple systems and gpu_opengl.cpp elsewhere.
#include "gpu_context.hpp"

namespace heart_boom_maths::game::profiling
{

GpuContext* create_opengl_context(const GlResolver& /*resolve*/)
{
    return nullptr;
}

} // namespace heart_boom_maths::game::profiling
