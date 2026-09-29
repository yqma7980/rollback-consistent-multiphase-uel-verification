      SUBROUTINE E3_ENTRY(S,I,E,L,T,D,N,U,DU,M,H)
      IMPLICIT NONE
      INTEGER S,I,E,L,N,M,K
      INTEGER EU,EC,ES,EI,EE,EL
      DOUBLE PRECISION T(2),D,U(N),DU(N),H(M),ET(2),ED
      COMMON /E3_OBS/ EU,EC,ES,EI,EE,EL,ET,ED
      LOGICAL OPENED
      SAVE OPENED
      DATA OPENED /.FALSE./
      IF (.NOT.OPENED) THEN
         OPEN(NEWUNIT=EU,FILE='e3_trace.csv',STATUS='NEW')
         EC=0
         OPENED=.TRUE.
      ENDIF
      EC=EC+1
      ES=S
      EI=I
      EE=E
      EL=L
      ET=T
      ED=D
      WRITE(EU,'(*(G0,:,","))') 'ENTRY',EC,S,I,E,L,T,D
      DO K=1,N
         WRITE(EU,'(*(G0,:,","))') 'U',EC,K,U(K),DU(K)
      ENDDO
      DO K=1,M
         WRITE(EU,'(*(G0,:,","))') 'SVIN',EC,K,H(K)
      ENDDO
      END

      SUBROUTINE E3_CACHE(P,G,INIT,C,OLD,F,PW,PEQ,SIG,Q,W)
      IMPLICIT NONE
      INTEGER P,G,INIT,EU,EC,ES,EI,EE,EL
      DOUBLE PRECISION C,OLD,F,PW,PEQ,SIG(3),Q,W,ET(2),ED
      COMMON /E3_OBS/ EU,EC,ES,EI,EE,EL,ET,ED
      WRITE(EU,'(*(G0,:,","))') 'CACHE',EC,P,G,INIT,
     1 C,OLD,F,PW,PEQ,SIG,Q,W
      END

      SUBROUTINE E3_EXIT(N,M,R,J,H,P)
      IMPLICIT NONE
      INTEGER N,M,K,B,EU,EC,ES,EI,EE,EL
      DOUBLE PRECISION R(N),J(N,N),H(M),P,ET(2),ED
      COMMON /E3_OBS/ EU,EC,ES,EI,EE,EL,ET,ED
      WRITE(EU,'(*(G0,:,","))') 'EXIT',EC,P
      DO K=1,N
         WRITE(EU,'(*(G0,:,","))') 'RHS',EC,K,R(K)
         DO B=1,N
            WRITE(EU,'(*(G0,:,","))') 'J',EC,K,B,J(K,B)
         ENDDO
      ENDDO
      DO K=1,M
         WRITE(EU,'(*(G0,:,","))') 'SVOUT',EC,K,H(K)
      ENDDO
      FLUSH(EU)
      END
