COMMENT
Fast Na and delayed-rectifier K currents of the Traub & Miles (1991) type
as used in Destexhe's thalamic models (hh2). The voltage dependence is
shifted by vtraub so that one pair of equations serves cells with
different spike thresholds (vtraub = -63 for cortical, -25 raises the
threshold the way Destexhe used for thalamic relay and reticular cells).
Rates are for 36 degC and scaled by Q10 = 3 elsewhere.
ENDCOMMENT
NEURON {
    THREADSAFE
    SUFFIX hh2
    USEION na READ ena WRITE ina
    USEION k READ ek WRITE ik
    RANGE gnabar, gkbar, vtraub
}
UNITS {
    (mA) = (milliamp)
    (mV) = (millivolt)
}
PARAMETER {
    gnabar = 0.003 (mho/cm2)
    gkbar  = 0.005 (mho/cm2)
    vtraub = -63   (mV)
    celsius        (degC)
}
STATE { m h n }
ASSIGNED {
    v (mV)
    ena (mV) ek (mV)
    ina (mA/cm2) ik (mA/cm2)
    m_inf h_inf n_inf
    tau_m (ms) tau_h (ms) tau_n (ms)
    tadj
}
BREAKPOINT {
    SOLVE states METHOD cnexp
    ina = gnabar * m*m*m*h * (v - ena)
    ik  = gkbar * n*n*n*n * (v - ek)
}
DERIVATIVE states {
    rates(v)
    m' = (m_inf - m) / tau_m
    h' = (h_inf - h) / tau_h
    n' = (n_inf - n) / tau_n
}
INITIAL {
    tadj = 3.0 ^ ((celsius - 36) / 10)
    rates(v)
    m = m_inf
    h = h_inf
    n = n_inf
}
PROCEDURE rates(v (mV)) {
    LOCAL a, b, v2
    v2 = v - vtraub
    a = 0.32 * vtrap(13 - v2, 4)
    b = 0.28 * vtrap(v2 - 40, 5)
    tau_m = 1 / (a + b) / tadj
    m_inf = a / (a + b)
    a = 0.128 * exp((17 - v2) / 18)
    b = 4 / (1 + exp((40 - v2) / 5))
    tau_h = 1 / (a + b) / tadj
    h_inf = a / (a + b)
    a = 0.032 * vtrap(15 - v2, 5)
    b = 0.5 * exp((10 - v2) / 40)
    tau_n = 1 / (a + b) / tadj
    n_inf = a / (a + b)
}
FUNCTION vtrap(x, y) {
    if (fabs(x / y) < 1e-6) {
        vtrap = y * (1 - x / y / 2)
    } else {
        vtrap = x / (exp(x / y) - 1)
    }
}
