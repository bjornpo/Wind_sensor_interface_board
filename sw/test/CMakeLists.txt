# PC tests for the hardware-independent code in sw/lib.
# Build with the host compiler (MSYS2 ucrt64 gcc), not the ARM toolchain.
cmake_minimum_required(VERSION 3.20)
project(windboard_host_tests C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

set(LIB_DIR ${CMAKE_CURRENT_SOURCE_DIR}/../lib)

add_library(windlib STATIC
    ${LIB_DIR}/windbuf.c
    ${LIB_DIR}/sampling.c
)
target_include_directories(windlib PUBLIC ${LIB_DIR})
target_compile_options(windlib PRIVATE -Wall -Wextra -Wconversion -Werror)

add_executable(test_lib
    test_main.c
    test_windbuf.c
    test_sampling.c
)
target_link_libraries(test_lib PRIVATE windlib)
target_compile_options(test_lib PRIVATE -Wall -Wextra -Werror)

enable_testing()
add_test(NAME lib COMMAND test_lib)
