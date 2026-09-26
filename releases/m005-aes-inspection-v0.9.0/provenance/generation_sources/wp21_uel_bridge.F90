subroutine wp21_uel_eval(rhs_out, amatrx_rowmajor, svars_in, svars_out, &
    props, coords_node_major, u_current, u_committed, step_time, total_time, &
    dtime, period, kstep_in, kinc_in, jelem_in, pnewdt_out) &
    bind(C, name="wp21_uel_eval")
  !DEC$ ATTRIBUTES DLLEXPORT :: wp21_uel_eval
  use, intrinsic :: iso_c_binding
  implicit none

  integer, parameter :: ndofel=16, nrhs=1, nsvars=192
  integer, parameter :: nprops=27, mcrd=2, nnode=4
  integer, parameter :: mlvarx=16, mdload=1, npredf=1

  real(c_double), intent(out) :: rhs_out(ndofel)
  real(c_double), intent(out) :: amatrx_rowmajor(ndofel*ndofel)
  real(c_double), intent(in) :: svars_in(nsvars)
  real(c_double), intent(out) :: svars_out(nsvars)
  real(c_double), intent(in) :: props(nprops)
  real(c_double), intent(in) :: coords_node_major(mcrd*nnode)
  real(c_double), intent(in) :: u_current(ndofel),u_committed(ndofel)
  real(c_double), value :: step_time,total_time,dtime,period
  integer(c_int), value :: kstep_in,kinc_in,jelem_in
  real(c_double), intent(out) :: pnewdt_out

  real(c_double) :: rhs(mlvarx,nrhs),amatrx(ndofel,ndofel)
  real(c_double) :: energy(8),coords(mcrd,nnode),u(ndofel)
  real(c_double) :: du(mlvarx,nrhs),v(ndofel),a(ndofel),time(2)
  real(c_double) :: params(3),adlmag(mdload,1),predef(2,npredf,nnode)
  real(c_double) :: ddlmag(mdload,1),pnewdt
  integer :: jdltyp(mdload,1),lflags(10),jprops(1)
  integer :: i,j,n

  rhs=0.0_c_double
  amatrx=0.0_c_double
  energy=0.0_c_double
  svars_out=svars_in
  u=u_current
  du=0.0_c_double
  du(:,1)=u_current-u_committed
  v=0.0_c_double
  a=0.0_c_double
  time=(/step_time,total_time/)
  params=0.0_c_double
  adlmag=0.0_c_double
  predef=0.0_c_double
  ddlmag=0.0_c_double
  jdltyp=0
  lflags=0
  lflags(1)=1
  lflags(3)=1
  jprops=0
  pnewdt=1.0e6_c_double

  do n=1,nnode
    coords(1,n)=coords_node_major(2*n-1)
    coords(2,n)=coords_node_major(2*n)
  end do

  call UEL(rhs,amatrx,svars_out,energy,ndofel,nrhs,nsvars,props,nprops, &
      coords,mcrd,nnode,u,du,v,a,1,time,dtime,kstep_in,kinc_in,jelem_in, &
      params,0,jdltyp,adlmag,predef,npredf,lflags,mlvarx,ddlmag,mdload, &
      pnewdt,jprops,1,period)

  rhs_out=rhs(:,1)
  do i=1,ndofel
    do j=1,ndofel
      amatrx_rowmajor((i-1)*ndofel+j)=amatrx(i,j)
    end do
  end do
  pnewdt_out=pnewdt
end subroutine wp21_uel_eval
