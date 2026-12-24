// SPDX-License-Identifier: GPL-3.0-or-later
// OpenGL GPU context for the Tracy build on Linux and Windows. CMake compiles it in place of gpu_opengl_none.cpp.
//
// Tracy's header calls the OpenGL functions by their names and expects a loader to have declared them. This file has no
// loader and includes no OpenGL header: it declares pointers of those names, filled in from the window's own context,
// and CMake gives the header the few constants it reads (cmake/HbmProfiling.cmake).
#include "gpu_context.hpp"
#include "profiling.hpp"

#include <cstdint>
#include <optional>

namespace
{

// NOLINTBEGIN(readability-identifier-naming,cppcoreguidelines-avoid-non-const-global-variables): OpenGL's own names.
using GLenum = std::uint32_t;
using GLuint = std::uint32_t;
using GLint = std::int32_t;
using GLsizei = std::int32_t;
using GLint64 = std::int64_t;
using GLuint64 = std::uint64_t;
using GLubyte = std::uint8_t;

void (*glGenQueries)(GLsizei, GLuint*) = nullptr;
void (*glGetQueryiv)(GLenum, GLenum, GLint*) = nullptr;
void (*glGetQueryObjectiv)(GLuint, GLenum, GLint*) = nullptr;
void (*glGetQueryObjectui64v)(GLuint, GLenum, GLuint64*) = nullptr;
void (*glGetInteger64v)(GLenum, GLint64*) = nullptr;
void (*glQueryCounter)(GLuint, GLenum) = nullptr;
GLenum (*glGetError)() = nullptr;
void (*glGetIntegerv)(GLenum, GLint*) = nullptr;
const GLubyte* (*glGetString)(GLenum) = nullptr;
const GLubyte* (*glGetStringi)(GLenum, GLuint) = nullptr;
// NOLINTEND(readability-identifier-naming,cppcoreguidelines-avoid-non-const-global-variables)

} // namespace

#include <tracy/TracyOpenGL.hpp>

namespace heart_boom_maths::game::profiling
{

namespace
{

template <typename Function>
bool find(const GlResolver& resolve, const char* name, Function& function)
{
    // An entry point arrives without its type, and this gives it back.
    // NOLINTNEXTLINE(cppcoreguidelines-pro-type-reinterpret-cast)
    function = reinterpret_cast<Function>(resolve(name));
    return function != nullptr;
}

bool find_all(const GlResolver& resolve)
{
    return find(resolve, "glGenQueries", glGenQueries) && find(resolve, "glGetQueryiv", glGetQueryiv) &&
           find(resolve, "glGetQueryObjectiv", glGetQueryObjectiv) &&
           find(resolve, "glGetQueryObjectui64v", glGetQueryObjectui64v) &&
           find(resolve, "glGetInteger64v", glGetInteger64v) && find(resolve, "glQueryCounter", glQueryCounter) &&
           find(resolve, "glGetError", glGetError) && find(resolve, "glGetIntegerv", glGetIntegerv) &&
           find(resolve, "glGetString", glGetString) && find(resolve, "glGetStringi", glGetStringi);
}

// Tracy asserts that there is a timestamp counter, so this looks first. An OpenGL ES driver can have none.
bool has_timestamps()
{
    GLint bits = 0;
    glGetQueryiv(GL_TIMESTAMP, GL_QUERY_COUNTER_BITS, &bits);
    return glGetError() == GL_NO_ERROR && bits > 0;
}

class OpenGlGpuContext final : public GpuContext
{
public:
    OpenGlGpuContext()
    {
        // Tracy keeps the context itself, one for a thread.
        TracyGpuContext;
        TracyGpuContextName("render", 6);
    }

    void begin_zone(const char* name) noexcept override
    {
        m_Location = tracy::SourceLocationData{name, __func__, __FILE__, 0, 0};
        m_Zone.emplace(&m_Location, true);
    }

    void end_zone() noexcept override
    {
        m_Zone.reset();
    }

    void collect() noexcept override
    {
        TracyGpuCollect;
    }

private:
    tracy::SourceLocationData m_Location{};
    std::optional<tracy::GpuCtxScope> m_Zone;
};

} // namespace

GpuContext* create_opengl_context(const GlResolver& resolve)
{
    if (!profile::active() || !find_all(resolve) || !has_timestamps())
    {
        return nullptr;
    }
    // Never destroyed on purpose (see gpu_context.hpp).
    return new OpenGlGpuContext(); // NOLINT(cppcoreguidelines-owning-memory)
}

} // namespace heart_boom_maths::game::profiling
