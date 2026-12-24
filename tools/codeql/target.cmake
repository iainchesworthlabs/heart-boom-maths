# SPDX-License-Identifier: GPL-3.0-or-later
# The sources that another choice of the build would compile (see inject.cmake): the silent sound backend, the sanitizers'
# defaults, main.cpp a second time over the headers of a build without Tracy, and the other platforms' files that need
# nothing of their platform. Object libraries, so nothing is linked and a second definition of a function the program
# already has does no harm.
find_package(Qt6 REQUIRED COMPONENTS Quick QuickShapes QuickLayouts)

set(hbm_game_dir "${PROJECT_SOURCE_DIR}/apps/game")
add_library(heart_boom_maths_codeql_variants OBJECT
    "${hbm_game_dir}/src/main.cpp"
    "${hbm_game_dir}/src/services/no_audio_backend.cpp"
    "${hbm_game_dir}/tests/sanitizer_defaults.cpp")
# Ahead of the directories the application's library brings with it, which hold the headers of the same names over Tracy.
target_include_directories(heart_boom_maths_codeql_variants BEFORE PRIVATE
    "${hbm_game_dir}/src/profiling/null"
    "${PROJECT_SOURCE_DIR}/libs/core/variants/profile-off")
target_link_libraries(heart_boom_maths_codeql_variants
    PRIVATE heart_boom_maths_app heart_boom_maths_appplugin Qt6::Quick)

# These answer a header of src/platform/ in plain C++, so a Linux compile reads them as well as their own toolchain would.
# The files that include a platform's headers (the browser's page and haptics, Android's haptics, Windows' Direct3D and
# process memory) are built by that platform's job in .github/workflows/codeql.yml.
set(hbm_platform_stubs
    android/browser.cpp
    android/cloud_platform.cpp
    android/platform.cpp
    android/score_platform.cpp
    ios/browser.cpp
    ios/platform.cpp
    macos/browser.cpp
    macos/cloud_platform.cpp
    macos/haptics_platform.cpp
    macos/platform.cpp
    macos/score_platform.cpp
    wasm/cloud_platform.cpp
    wasm/platform.cpp
    wasm/score_platform.cpp
    windows/browser.cpp
    windows/cloud_platform.cpp
    windows/haptics_platform.cpp
    windows/platform.cpp
    windows/score_platform.cpp)
list(TRANSFORM hbm_platform_stubs PREPEND "${hbm_game_dir}/src/platform/")
add_library(heart_boom_maths_codeql_platform_stubs OBJECT ${hbm_platform_stubs})
target_include_directories(heart_boom_maths_codeql_platform_stubs PRIVATE "${hbm_game_dir}/src")
target_link_libraries(heart_boom_maths_codeql_platform_stubs PRIVATE heart_boom_maths_app Qt6::Quick)
