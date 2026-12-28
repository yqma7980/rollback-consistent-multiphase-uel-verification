      SUBROUTINE UMAT(STRESS,STATEV,DDSDDE,SSE,SPD,SCD,
     1 RPL,DDSDDT,DRPLDE,DRPLDT,STRAN,DSTRAN,TIME,DTIME,
     2 TEMP,DTEMP,PREDEF,DPRED,CMNAME,NDI,NSHR,NTENS,
     3 NSTATV,PROPS,NPROPS,COORDS,DROT,PNEWDT,CELENT,
     4 DFGRD0,DFGRD1,NOEL,NPT,LAYER,KSPT,JSTEP,KINC)
      INCLUDE 'ABA_PARAM.INC'
      CHARACTER*80 CMNAME
      DIMENSION STRESS(NTENS),STATEV(NSTATV),DDSDDE(NTENS,NTENS)
      DIMENSION DDSDDT(NTENS),DRPLDE(NTENS),STRAN(NTENS)
      DIMENSION DSTRAN(NTENS),TIME(2),PREDEF(1),DPRED(1)
      DIMENSION PROPS(NPROPS),COORDS(3),DROT(3,3)
      DIMENSION DFGRD0(3,3),DFGRD1(3,3),JSTEP(4)
      DOUBLE PRECISION HOST(7),USED(7),CAND(7),EPS(6),CE(6,6)
      DOUBLE PRECISION CT(6,6),SIG(6),DG,Q,F,ERR(3),FD(6,6)
      DOUBLE PRECISION XP(6),XM(6),SP(6),SM(6),DUMEP(6)
      DOUBLE PRECISION DUMA,DUMC(6,6),DUMCE(6,6),DUMD,DUMQ,DUMF
      DOUBLE PRECISION HH(3),DEN,EE(6),PV(7,8,1024),PT(8,1024)
      LOGICAL VALID(8,1024),REJECTNOW,USEPRIVATE
      INTEGER I,J,L,M4(4)
      SAVE PV,PT,VALID
      DATA VALID /8192*.FALSE./
      DATA HH /1D-6,1D-7,1D-8/
      DATA M4 /1,2,3,4/
      IF((NTENS.NE.4.AND.NTENS.NE.6).OR.NSTATV.LT.10
     1 .OR.NOEL.GT.1024.OR.NPT.GT.8) STOP 61
      HOST=STATEV(1:7)
      USED=HOST
      EPS=0D0
      IF(NTENS.EQ.6) THEN
         EPS=STRAN+DSTRAN
      ELSE
         EPS(1)=STRAN(1)+DSTRAN(1)
         EPS(2)=STRAN(2)+DSTRAN(2)
         EPS(3)=STRAN(3)+DSTRAN(3)
         EPS(4)=STRAN(4)+DSTRAN(4)
      ENDIF
      REJECTNOW=JSTEP(1).EQ.2.AND.DTIME.GT.0.5000001D0
     1 .AND.PROPS(3).GT.0.5D0.AND.MAXVAL(DABS(DSTRAN)).GT.1D-12
      USEPRIVATE=.FALSE.
      IF(PROPS(1).GT.0.5D0.AND.VALID(NPT,NOEL)) THEN
         IF(DABS(PT(NPT,NOEL)-TIME(2)).LT.1D-12
     1      .AND.DTIME.LE.0.5000001D0) THEN
            USED=PV(:,NPT,NOEL)
            USEPRIVATE=.TRUE.
         ENDIF
      ENDIF
      CALL J2CORE(EPS,USED(1:6),USED(7),SIG,CAND(1:6),
     1 CAND(7),CT,CE,DG,Q,F)
      IF(PROPS(2).GT.0.5D0) CT=CE
      IF(NTENS.EQ.6) THEN
         DDSDDE=CT
         STRESS=SIG
      ELSE
         DO I=1,4
            STRESS(I)=SIG(M4(I))
            DO J=1,4
               DDSDDE(I,J)=CT(M4(I),M4(J))
            ENDDO
         ENDDO
      ENDIF
C     State-conditioned directional FD audit at fixed USED state
      DO L=1,3
         DO J=1,6
            XP=EPS
            XM=EPS
            XP(J)=XP(J)+HH(L)
            XM(J)=XM(J)-HH(L)
            CALL J2CORE(XP,USED(1:6),USED(7),SP,DUMEP,DUMA,
     1          DUMC,DUMCE,DUMD,DUMQ,DUMF)
            CALL J2CORE(XM,USED(1:6),USED(7),SM,DUMEP,DUMA,
     1          DUMC,DUMCE,DUMD,DUMQ,DUMF)
            FD(:,J)=(SP-SM)/(2D0*HH(L))
         ENDDO
         DEN=MAX(1D0,DSQRT(SUM(FD**2)))
         ERR(L)=DSQRT(SUM((FD-CT)**2))/DEN
      ENDDO
      IF(REJECTNOW) THEN
         PV(:,NPT,NOEL)=CAND
         PT(NPT,NOEL)=TIME(2)
         VALID(NPT,NOEL)=.TRUE.
         PNEWDT=MIN(PNEWDT,0.4D0)
      ENDIF
      STATEV(1:7)=CAND
      STATEV(8)=ERR(2)
      STATEV(9)=Q
      STATEV(10)=F
      EE=EPS-CAND(1:6)
      SSE=0.5D0*SUM(SIG*EE)
      SPD=250D0*CAND(7)
      SCD=0D0
      RPL=0D0
      DDSDDT=0D0
      DRPLDE=0D0
      DRPLDT=0D0
      RETURN
      END

      SUBROUTINE J2CORE(EPS,EPOLD,AOLD,SIG,EPNEW,ANEW,CALG,
     1 CE,DG,QTR,FTR)
C     Small-strain J2 radial return; engineering shear strain convention.
C     MPa units. Established algorithm, not a proposed new constitutive law.
      IMPLICIT NONE
      DOUBLE PRECISION EPS(6),EPOLD(6),AOLD,SIG(6),EPNEW(6)
      DOUBLE PRECISION ANEW,CALG(6,6),CE(6,6),DG,QTR,FTR
      DOUBLE PRECISION E,NU,SY,H,G,K,LAM,EE(6),TR,S(6),N(6)
      DOUBLE PRECISION P,BETA,COEF,PD,DELTA
      INTEGER I,J
      PARAMETER(E=210000D0,NU=0.3D0,SY=250D0,H=2000D0)
      G=E/(2D0*(1D0+NU))
      K=E/(3D0*(1D0-2D0*NU))
      LAM=K-2D0*G/3D0
      CE=0D0
      DO I=1,3
         DO J=1,3
            CE(I,J)=LAM
         ENDDO
         CE(I,I)=CE(I,I)+2D0*G
         CE(I+3,I+3)=G
      ENDDO
      EE=EPS-EPOLD
      SIG=MATMUL(CE,EE)
      P=(SIG(1)+SIG(2)+SIG(3))/3D0
      S=SIG
      S(1:3)=S(1:3)-P
      QTR=DSQRT(1.5D0*(SUM(S(1:3)**2)+2D0*SUM(S(4:6)**2)))
      FTR=QTR-SY-H*AOLD
      CALG=CE
      DG=0D0
      EPNEW=EPOLD
      ANEW=AOLD
      IF(FTR.LE.0D0) RETURN
      DG=FTR/(3D0*G+H)
      N=S/QTR
      BETA=3D0*G*DG/QTR
      SIG=(1D0-BETA)*S
      SIG(1:3)=SIG(1:3)+P
      EPNEW(1:3)=EPOLD(1:3)+1.5D0*DG*N(1:3)
      EPNEW(4:6)=EPOLD(4:6)+3D0*DG*N(4:6)
      ANEW=AOLD+DG
      COEF=3D0*G*(3D0*G/(3D0*G+H)-BETA)
      DO I=1,6
         DO J=1,6
            PD=0D0
            IF(I.LE.3.AND.J.LE.3) THEN
               PD=-1D0/3D0
               IF(I.EQ.J) PD=PD+1D0
            ELSEIF(I.EQ.J) THEN
               PD=0.5D0
            ENDIF
            CALG(I,J)=CE(I,J)-2D0*G*BETA*PD
     1                  -COEF*N(I)*N(J)
         ENDDO
      ENDDO
      END
