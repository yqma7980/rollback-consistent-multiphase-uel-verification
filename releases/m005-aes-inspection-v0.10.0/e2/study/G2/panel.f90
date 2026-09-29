program e2_diagnostic_panel
  use, intrinsic :: ieee_arithmetic
  implicit none
  integer, parameter :: iu(8)=(/1,2,5,6,9,10,13,14/), ip(4)=(/3,7,11,15/)
  integer, parameter :: iss(4)=(/4,8,12,16/)
  real(8), parameter :: hs(11)=(/1d-2,3d-3,1d-3,3d-4,1d-4,3d-5,1d-5,3d-6,1d-6,3d-7,1d-7/)
  real(8) :: prop(27),coords(2,4),x(16),hc(192),hp(192),hnew(192)
  real(8) :: r0(16),j0(16,16),jm(16,16),rplus(16),rminus(16),rmatch(16),jtmp(16,16)
  real(8) :: xt(16),delta(16),fd(16),matched(16),kv(16),rreplay(16),jreplay(16,16)
  real(8) :: hbase(192),xv,yv,pwold,snold,se,pc,peq,scale,physical(16,16)
  integer :: s,c,d,k,i,j,n,g,off,uout,ureplay,uctx,umat,rows(8),nr
  character(len=256) :: filename
  call get_command_argument(1,filename)
  if(len_trim(filename)==0) stop 2
  open(newunit=uout,file=trim(filename),status='new')
  open(newunit=ureplay,file=trim(filename)//'.replay.csv',status='new')
  open(newunit=uctx,file=trim(filename)//'.context.csv',status='new')
  open(newunit=umat,file=trim(filename)//'.matrix.csv',status='new')
  write(uout,'(a)') 'state,scenario,channel,h,component,fd_raw,fd_matched,kv,base_rhs'
  write(ureplay,'(a)') 'state,rhs_maxabs,matrix_maxabs,candidate_maxabs'
  write(uctx,'(a)') 'state,scenario,slot,base,plus,minus'
  write(umat,'(a)') 'state,scenario,row,col,physical,returned,supplied'
  coords(:,1)=(/0d0,0d0/);coords(:,2)=(/1d0,0d0/)
  coords(:,3)=(/1d0,1d0/);coords(:,4)=(/0d0,1d0/)
  do s=1,2
    prop=0d0
    prop(1)=2.5d10;prop(2)=0.3d0;prop(3)=1d0
    prop(4)=1d-6;prop(5)=1d-3;prop(6)=700d0;prop(7)=1d-3
    prop(8)=.20d0;prop(9)=.05d0;prop(10)=1d4
    prop(11:13)=2d0;prop(14)=.01d0;prop(15)=.10d0
    prop(16)=6d-12;prop(21)=1d-20;prop(22)=1d-8
    if(s==2) prop(18)=1d-8
    do n=1,4
      xv=coords(1,n);yv=coords(2,n);off=4*(n-1)
      if(s==1) then
        x(off+1)=1d-5*xv+2d-6*yv;x(off+2)=-8d-6*yv
        x(off+3)=1.2d7+2d5*xv-1d5*yv;x(off+4)=.30d0+5d-3*xv
      else
        x(off+1)=5d-4*xv+1d-4*yv;x(off+2)=-3d-4*yv+5d-5*xv
        x(off+3)=1.2d7+2.5d5*xv-1.5d5*yv;x(off+4)=.25d0+.12d0*xv+.04d0*yv
      endif
    enddo
    if(s==1) then
      pwold=1.19d7;snold=.285d0
    else
      pwold=1.18d7;snold=.220d0
    endif
    se=(1d0-snold-prop(8))/(1d0-prop(8)-prop(9))
    pc=prop(10)*(se**(-1d0/prop(11))-1d0);peq=pwold+(1d0-se)*pc
    hc=0d0
    do g=1,4
      off=48*(g-1)
      hc(off+1)=pwold;hc(off+2)=snold;hc(off+3)=1d0-snold
      hc(off+4)=pc;hc(off+5)=peq;hc(off+7)=.15d0
      hc(off+8)=prop(16);hc(off+9)=1d-9
      hc(off+13)=peq-pwold;hc(off+14)=1d0
    enddo
    call evaluate(x,hc,r0,j0,hbase)
    physical=j0
    do i=1,16
      physical(i,i)=physical(i,i)-1d-12
    enddo
    do c=1,7
      jm=physical
      if(c==2.or.c==5) jm(iu,iss)=0d0
      if(c==4.or.c==7) jm=j0
      hp=hc
      if(c==3.or.c==5) then
        do g=1,4
          hp(48*(g-1)+13)=hp(48*(g-1)+13)+1000d0
        enddo
      endif
      do i=1,192
        write(uctx,'(*(g0,:,","))') s,c,i,hc(i),hp(i),hc(i)
      enddo
      do i=1,16
        do j=1,16
          write(umat,'(*(g0,:,","))') s,c,i,j,physical(i,j),j0(i,j),jm(i,j)
        enddo
      enddo
      do d=1,2
        delta=0d0
        if(d==1) then
          delta(iss)=.05d0;rows=iu;nr=8;scale=.1d0
        else
          delta(ip)=5d6;rows=0;rows(1:4)=ip;nr=4;scale=1d7
        endif
        kv=-matmul(jm,delta)
        ! Declared returned-matrix correction; not a change to the residual.
        if(c==7) kv=kv+1d-12*delta
        do k=1,11
          hp=hc
          if(c==3.or.c==5) then
            do g=1,4
              hp(48*(g-1)+13)=hp(48*(g-1)+13)+1000d0
            enddo
          endif
          xt=x+hs(k)*delta
          call evaluate(xt,hp,rplus,jtmp,hnew)
          call evaluate(xt,hc,rmatch,jtmp,hnew)
          xt=x-hs(k)*delta
          call evaluate(xt,hc,rminus,jtmp,hnew)
          fd=(rplus-rminus)/(2d0*hs(k))
          matched=(rmatch-rminus)/(2d0*hs(k))
          do i=1,nr
            write(uout,'(*(g0,:,","))') s,c,d,hs(k),rows(i),fd(rows(i)),matched(rows(i)),kv(rows(i)),r0(rows(i))
          enddo
        enddo
      enddo
    enddo
    call evaluate(x,hc,rreplay,jreplay,hnew)
    write(ureplay,'(*(g0,:,","))') s,maxval(abs(rreplay-r0)),maxval(abs(jreplay-j0)),maxval(abs(hnew-hbase))
  enddo
  close(uout);close(ureplay);close(uctx);close(umat)
contains
  subroutine evaluate(xin,hin,rout,jout,hout)
    real(8),intent(in) :: xin(16),hin(192)
    real(8),intent(out) :: rout(16),jout(16,16),hout(192)
    real(8) :: rhs(16,1),energy(8),ulocal(16),du(16,1),v(16),a(16)
    real(8) :: time(2),params(3),adlmag(1,1),predef(2,1,4),ddlmag(1,1),pnewdt
    integer :: jdltyp(1,1),lflags(10),jprops(1)
    rhs=0d0;jout=0d0;hout=hin;energy=0d0;ulocal=xin;du(:,1)=xin-x
    v=0d0;a=0d0;time=(/600d0,1260d0/);params=0d0;adlmag=0d0
    predef=0d0;ddlmag=0d0;jdltyp=0;lflags=0;lflags(1)=1;lflags(3)=1
    jprops=0;pnewdt=1d6
    call UEL(rhs,jout,hout,energy,16,1,192,prop,27,coords,2,4,ulocal,du,v,a,1,time, &
         60d0,3,10,10287,params,0,jdltyp,adlmag,predef,1,lflags,16,ddlmag,1,pnewdt,jprops,1,600d0)
    rout=rhs(:,1)
    if(.not.all(ieee_is_finite(rout)).or..not.all(ieee_is_finite(jout)).or. &
       .not.all(ieee_is_finite(hout))) stop 11
  end subroutine evaluate
end program e2_diagnostic_panel
