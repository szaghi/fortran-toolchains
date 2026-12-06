program omp_sum
!< The sum of 1 to 100 on the threads OpenMP gives, and how many there were.
use omp_lib, only : omp_get_num_threads
implicit none
integer :: i, s, n

s = 0
n = 0
!$omp parallel do reduction(+:s) reduction(max:n)
do i = 1, 100
  s = s + i
  n = max(n, omp_get_num_threads())
end do
!$omp end parallel do
print '(A,I0,A,I0,A)', 'sum ', s, ' on ', n, ' threads'
end program omp_sum
