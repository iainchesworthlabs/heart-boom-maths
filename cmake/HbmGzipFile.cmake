# SPDX-License-Identifier: GPL-3.0-or-later
#
#   cmake -DHBM_GZIP_INPUT=<file> -DHBM_GZIP_OUTPUT=<file>.gz -P HbmGzipFile.cmake
#
# Compresses one file with gzip, at the highest level, with CMake's own archive code so that the build needs no gzip
# program on any host. Used by HbmWebSite.cmake for the WebAssembly module.

cmake_minimum_required(VERSION 4.0)

if(NOT HBM_GZIP_INPUT OR NOT HBM_GZIP_OUTPUT)
    message(FATAL_ERROR "HbmGzipFile: set HBM_GZIP_INPUT and HBM_GZIP_OUTPUT")
endif()

file(ARCHIVE_CREATE
    OUTPUT "${HBM_GZIP_OUTPUT}"
    PATHS "${HBM_GZIP_INPUT}"
    FORMAT raw
    COMPRESSION GZip
    COMPRESSION_LEVEL 9)
