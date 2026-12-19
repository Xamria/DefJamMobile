cmake_minimum_required(VERSION 3.22)
project(defjam_native LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

if(NOT EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/godot-cpp/CMakeLists.txt")
    message(FATAL_ERROR
        "godot-cpp is missing. See native/README.md for the matching Godot 4 branch.")
endif()

add_subdirectory(godot-cpp)

add_library(defjam SHARED
    src/register_types.cpp
    src/defjam_core.cpp
)

target_include_directories(defjam PRIVATE src)
target_link_libraries(defjam PRIVATE godot-cpp)
set_target_properties(defjam PROPERTIES
    OUTPUT_NAME "defjam"
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/../bin/android"
)
