# SPDX-License-Identifier: GPL-3.0-or-later
# The sources that another choice of the build would compile (see inject.cmake): the silent sound backend, the sanitizers'
# defaults, and main.cpp a second time over the headers of a build without Tracy. An object library, so nothing is linked
# and a second definition of a function the program already has does no harm.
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
