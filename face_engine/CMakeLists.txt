cmake_minimum_required(VERSION 3.16)
project(eman_face LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

find_package(PNG REQUIRED)

add_library(eman_face src/json.cpp src/image.cpp src/motion.cpp src/assets.cpp src/animator.cpp)
target_include_directories(eman_face PUBLIC include)
target_link_libraries(eman_face PUBLIC PNG::PNG)
target_compile_options(eman_face PRIVATE -Wall -Wextra -Wpedantic)

add_executable(eman_face_preview tools/preview.cpp)
target_link_libraries(eman_face_preview PRIVATE eman_face)

enable_testing()
add_executable(eman_face_tests tests/test_face.cpp)
target_link_libraries(eman_face_tests PRIVATE eman_face)
add_test(NAME face COMMAND eman_face_tests ${CMAKE_CURRENT_SOURCE_DIR}/..)
