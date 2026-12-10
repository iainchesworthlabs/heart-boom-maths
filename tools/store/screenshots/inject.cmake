# SPDX-License-Identifier: GPL-3.0-or-later
# Adds the screenshot program to a configure of this project without a line in the project's own CMake files.
# tools/store/make_screenshots.py passes this file as CMAKE_PROJECT_heart_boom_maths_INCLUDE, so it runs at
# project(). The target links the application's library, which does not exist yet at that point, so it is declared when the
# top-level CMakeLists.txt has been read to its end.
set(HBM_STORE_SCREENSHOTS_DIR "${CMAKE_CURRENT_LIST_DIR}")
cmake_language(DEFER CALL include "${HBM_STORE_SCREENSHOTS_DIR}/target.cmake")
