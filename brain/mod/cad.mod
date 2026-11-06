COMMENT
Intracellular calcium pool (Destexhe et al. 1994, simplified).
Calcium entering through any Ca channel raises [Ca]i in a thin shell,
which then decays back to rest. Drives Ca-activated K channels (kca).
ENDCOMMENT
NEURON {
    THREADSAFE
    SUFFIX cad
    USEION ca READ ica, cai WRITE cai
    RANGE depth, taur, cainf
}
UNITS {
    (molar) = (1/liter)
    (mM)    = (millimolar)
    (um)    = (micron)
    (mA)    = (milliamp)
    FARADAY = (faraday) (coulomb)
}
PARAMETER {
    depth = 0.1   (um)
    taur  = 100   (ms)
    cainf = 1e-4  (mM)
}
STATE { ca (mM) }
ASSIGNED {
    ica (mA/cm2)
    cai (mM)
    drive (mM/ms)
}
INITIAL { ca = cainf  cai = ca }
BREAKPOINT { SOLVE state METHOD cnexp }
DERIVATIVE state {
    drive = -(10000) * ica / (2 * FARADAY * depth)
    if (drive <= 0) { drive = 0 }
    ca' = drive + (cainf - ca) / taur
    cai = ca
}
