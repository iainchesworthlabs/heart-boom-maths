# SPDX-License-Identifier: GPL-3.0-or-later
# The screenshot program (see inject.cmake). It loads the same QML module as the application and the ui tests, and uses the
# tests' recording services, so no sound plays, nothing is opened and no save file is written.
find_package(Qt6 REQUIRED COMPONENTS Quick QuickShapes QuickLayouts)

add_executable(heart_boom_maths_store_screenshots "${HBM_STORE_SCREENSHOTS_DIR}/screenshots.cpp")
target_include_directories(heart_boom_maths_store_screenshots
    PRIVATE "${PROJECT_SOURCE_DIR}/apps/game/tests" "${PROJECT_SOURCE_DIR}/apps/game/src")
target_link_libraries(heart_boom_maths_store_screenshots
    PRIVATE heart_boom_maths_app heart_boom_maths_appplugin Qt6::Quick)
