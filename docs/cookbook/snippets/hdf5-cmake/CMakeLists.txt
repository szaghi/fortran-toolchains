cmake_minimum_required(VERSION 3.20)
project(h5demo LANGUAGES Fortran C)
# The images' HDF5 is parallel and static: its CMake package (HDF5_ROOT points at it) names MPI, zlib and threads as
# link dependencies and does not look for them itself, so find them first
find_package(MPI REQUIRED COMPONENTS C Fortran)
find_package(ZLIB REQUIRED)
find_package(Threads REQUIRED)
find_package(HDF5 REQUIRED CONFIG COMPONENTS Fortran)
add_executable(h5demo h5demo.f90)
target_link_libraries(h5demo PRIVATE hdf5_fortran-static MPI::MPI_Fortran)
