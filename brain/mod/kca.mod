COMMENT
Calcium-activated potassium current (SK type). Opens as intracellular
calcium rises (Hill function, n = 2) and produces the slow after-
hyperpolarisation that ends bursts and paces slow-firing cells.
Needs the cad calcium pool in the same section.
ENDCOMMENT
NEURON {
    THREADSAFE
    SUFFIX kca
    USEION k READ ek WRITE ik
    USEION ca READ cai
    RANGE gkbar, kd, tau
}
UNITS {
    (mV) = (millivolt)
    (mA) = (milliamp)
    (molar) = (1/liter)
    (mM) = (millimolar)
}
PARAMETER {
    gkbar = 0.001  (mho/cm2)
    kd    = 0.0005 (mM)
    tau   = 10     (ms)
}
STATE { m }
ASSIGNED {
    v (mV)
    ek (mV)
    ik (mA/cm2)
    cai (mM)
    m_inf
}
BREAKPOINT {
    SOLVE states METHOD cnexp
    ik = gkbar * m * (v - ek)
}
DERIVATIVE states {
    m_inf = cai*cai / (cai*cai + kd*kd)
    m' = (m_inf - m) / tau
}
INITIAL { m = cai*cai / (cai*cai + kd*kd) }
