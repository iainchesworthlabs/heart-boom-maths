# SPDX-License-Identifier: GPL-3.0-or-later
# Adds to a configure the sources an ordinary Linux build never compiles, so that CodeQL reads them too. The linux-codeql
# preset passes this file as CMAKE_PROJECT_heart_boom_maths_INCLUDE, so it runs at project(); the targets link the
# application's library, which does not exist yet at that point, so they are declared when the top-level CMakeLists.txt has
# been read to its end.
set(HBM_CODEQL_DIR "${CMAKE_CURRENT_LIST_DIR}")
include("${HBM_CODEQL_DIR}/../store/screenshots/inject.cmake")
cmake_language(DEFER CALL include "${HBM_CODEQL_DIR}/target.cmake")
