program evaluate
  implicit none
  integer :: n, r, i, j, ios
  double precision :: eps(6), ep(6), a, sig(6), epn(6), an
  double precision :: c(6,6), ce(6,6), dg, q, f
  open(10,file='queries.txt',status='old',action='read')
  open(11,file='answers.txt',status='new',action='write')
  read(10,*) n
  do r=1,n
    read(10,*,iostat=ios) eps,ep,a
    if(ios.ne.0) stop 51
    call j2core(eps,ep,a,sig,epn,an,c,ce,dg,q,f)
    write(11,'(*(ES26.17E3,1X))') sig,epn,an,((c(i,j),j=1,6),i=1,6),dg,q,f
  enddo
  close(10)
  close(11)
end program
