COMMENT
M-type (muscarinic-sensitive) slow potassium current (Adams & Brown;
Yamada et al. 1989). Activates slowly with depolarisation and produces
spike-frequency adaptation: firing slows during a long input.
Acetylcholine suppresses it, which is one way attention sharpens cortex.
ENDCOMMENT
NEURON {
    THREADSAFE
    SUFFIX km
    USEION k READ ek WRITE ik
    RANGE gkbar, vhalf, taumax
}
UNITS {
    (mV) = (millivolt)
    (mA) = (milliamp)
}
PARAMETER {
    gkbar  = 0.0003 (mho/cm2)
    vhalf  = -35    (mV)
    taumax = 1000   (ms)
}
STATE { m }
ASSIGNED {
    v (mV)
    ek (mV)
    ik (mA/cm2)
    m_inf
    tau_m (ms)
}
BREAKPOINT {
    SOLVE states METHOD cnexp
    ik = gkbar * m * (v - ek)
}
DERIVATIVE states {
    rates(v)
    m' = (m_inf - m) / tau_m
}
INITIAL { rates(v)  m = m_inf }
PROCEDURE rates(v (mV)) {
    m_inf = 1 / (1 + exp(-(v - vhalf) / 10))
    tau_m = taumax / (3.3 * (exp((v - vhalf) / 20) + exp(-(v - vhalf) / 20)))
}
