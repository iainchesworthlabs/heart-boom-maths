// SPDX-License-Identifier: GPL-3.0-or-later
// Built into the programs of an AddressSanitizer or ThreadSanitizer build that run Qt, and into nothing else
// (apps/game/CMakeLists.txt). A sanitizer asks the program it checks for its defaults, so a workflow's leg and a run by
// hand behave the same with no option set. The matching variable (LSAN_OPTIONS, TSAN_OPTIONS) still overrides them.

// NOLINTBEGIN(bugprone-reserved-identifier,readability-identifier-naming): the names are the sanitizers' own.
extern "C" const char* __lsan_default_suppressions();
extern "C" const char* __tsan_default_options();

extern "C" const char* __lsan_default_suppressions()
{
    // The system's fontconfig keeps 320 bytes of its configuration when Qt first registers a font of the application
    // (QFontconfigDatabase::addApplicationFont, then FcConfigGetFonts) and never frees them. The game cannot: it holds
    // no handle to them. Only a leak allocated beneath that call is hidden.
    return "leak:FcConfigGetFonts\n";
}

extern "C" const char* __tsan_default_options()
{
    // Qt's prebuilt libraries are not built with TSan, which then cannot see their locks and reports every hand-over of
    // an object to a Qt thread as a race. A race between this project's own threads is still found.
    return "ignore_noninstrumented_modules=1";
}
// NOLINTEND(bugprone-reserved-identifier,readability-identifier-naming)
