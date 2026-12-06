program h5demo
!< Write a small dataset with HDF5's Fortran interface and read back its size.
use hdf5
implicit none
integer(hid_t)   :: file, space, dset
integer(hsize_t) :: dims(1) = [4], got(1), maxdims(1)
integer          :: error

call h5open_f(error)
call h5fcreate_f('demo.h5', H5F_ACC_TRUNC_F, file, error)
call h5screate_simple_f(1, dims, space, error)
call h5dcreate_f(file, 'values', H5T_NATIVE_INTEGER, space, dset, error)
call h5dwrite_f(dset, H5T_NATIVE_INTEGER, [1, 2, 3, 4], dims, error)
call h5sget_simple_extent_dims_f(space, got, maxdims, error)
print '(A,I0,A)', 'demo.h5: dataset values of ', got(1), ' integers'
call h5dclose_f(dset, error)
call h5sclose_f(space, error)
call h5fclose_f(file, error)
call h5close_f(error)
end program h5demo
