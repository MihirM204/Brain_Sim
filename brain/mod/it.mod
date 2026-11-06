COMMENT
Low-threshold T-type calcium current (Destexhe et al. 1996, thalamic
relay cell). Inactivated at rest when the cell is depolarised; a period
of hyperpolarisation removes the inactivation, and the next depolarisation
produces a low-threshold calcium spike crowned by a burst of Na spikes.
Reversal potential fixed at eca (default 120 mV).
ENDCOMMENT
NEURON {
    THREADSAFE
    SUFFIX it
    USEION ca WRITE ica
    RANGE gcabar, shift, eca, m_inf, h_inf, tau_m, tau_h
}
UNITS {
    (mV) = (millivolt)
    (mA) = (milliamp)
}
PARAMETER {
    gcabar = 0.002 (mho/cm2)
    shift  = 2     (mV)
    eca    = 120   (mV)
    celsius        (degC)
}
STATE { m h }
ASSIGNED {
    v (mV)
    ica (mA/cm2)
    m_inf h_inf
    tau_m (ms) tau_h (ms)
    phi_m phi_h
}
BREAKPOINT {
    SOLVE states METHOD cnexp
    ica = gcabar * m*m*h * (v - eca)
}
DERIVATIVE states {
    rates(v)
    m' = (m_inf - m) / tau_m
    h' = (h_inf - h) / tau_h
}
INITIAL {
    phi_m = 5.0 ^ ((celsius - 24) / 10)
    phi_h = 3.0 ^ ((celsius - 24) / 10)
    rates(v)
    m = m_inf
    h = h_inf
}
PROCEDURE rates(v (mV)) {
    LOCAL vs
    vs = v + shift
    m_inf = 1 / (1 + exp(-(vs + 57) / 6.2))
    h_inf = 1 / (1 + exp((vs + 81) / 4))
    tau_m = (0.612 + 1 / (exp(-(vs + 132) / 16.7) + exp((vs + 16.8) / 18.2))) / phi_m
    if (vs < -80) {
        tau_h = exp((vs + 467) / 66.6) / phi_h
    } else {
        tau_h = (28 + exp(-(vs + 22) / 10.5)) / phi_h
    }
}
