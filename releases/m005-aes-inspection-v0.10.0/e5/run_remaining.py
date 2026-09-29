"""Execute only the remaining nine predeclared attempts."""
from host import run
from analyze import main
for name,deck in [('R01','A_P1'),('R02','B_P0'),('R03','B_P1'),('R04','C_P0'),('R05','C_P1'),('R06','D_P0'),('R07','D_P1'),('T01','A_P1'),('T02','B_P1')]:
    run(name,deck)
    main()
