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
