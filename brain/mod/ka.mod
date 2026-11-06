COMMENT
A-type (fast inactivating) potassium current. Opens briefly on
depolarisation from a hyperpolarised state, delaying the first spike and
keeping firing sparse (striatal, dentate granule, hippocampal cells).
ENDCOMMENT
NEURON {
    THREADSAFE
    SUFFIX ka
    USEION k READ ek WRITE ik
    RANGE gkbar, vhalf_m, vhalf_h, tau_h
}
UNITS {
    (mV) = (millivolt)
    (mA) = (milliamp)
}
PARAMETER {
    gkbar   = 0.005 (mho/cm2)
    vhalf_m = -45   (mV)
    vhalf_h = -70   (mV)
    tau_h   = 25    (ms)
}
STATE { m h }
ASSIGNED {
    v (mV)
    ek (mV)
    ik (mA/cm2)
    m_inf h_inf
}
BREAKPOINT {
    SOLVE states METHOD cnexp
    ik = gkbar * m * h * (v - ek)
}
DERIVATIVE states {
    rates(v)
    m' = (m_inf - m) / 1 (ms)
    h' = (h_inf - h) / tau_h
}
INITIAL { rates(v)  m = m_inf  h = h_inf }
PROCEDURE rates(v (mV)) {
    m_inf = 1 / (1 + exp(-(v - vhalf_m) / 8.5))
    h_inf = 1 / (1 + exp((v - vhalf_h) / 6))
}
