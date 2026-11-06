COMMENT
Low-threshold T-type calcium current of thalamic reticular cells
(Huguenard & Prince 1992, as in Destexhe et al. 1996). Slower kinetics
than the relay-cell T current, giving the reticular cell its long rebound
bursts. Reversal potential fixed at eca.
ENDCOMMENT
NEURON {
    THREADSAFE
    SUFFIX it2
    USEION ca WRITE ica
    RANGE gcabar, shift, eca, m_inf, h_inf, tau_m, tau_h
}
UNITS {
    (mV) = (millivolt)
    (mA) = (milliamp)
}
PARAMETER {
    gcabar = 0.003 (mho/cm2)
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
    m_inf = 1 / (1 + exp(-(vs + 52) / 7.4))
    h_inf = 1 / (1 + exp((vs + 80) / 5))
    tau_m = (1 + 0.33 / (exp((vs + 27) / 10) + exp(-(vs + 102) / 15))) / phi_m
    tau_h = (28.3 + 0.33 / (exp((vs + 48) / 4) + exp(-(vs + 407) / 50))) / phi_h
}
