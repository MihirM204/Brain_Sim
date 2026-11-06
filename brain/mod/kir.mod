COMMENT
Inward-rectifier potassium current. Open at hyperpolarised potentials,
closed when depolarised. Holds striatal medium spiny neurons in their
silent "down state" near -85 mV until strong input arrives.
ENDCOMMENT
NEURON {
    THREADSAFE
    SUFFIX kir
    USEION k READ ek WRITE ik
    RANGE gkbar, vhalf, slope
}
UNITS {
    (mV) = (millivolt)
    (mA) = (milliamp)
}
PARAMETER {
    gkbar = 0.0002 (mho/cm2)
    vhalf = -82    (mV)
    slope = 13     (mV)
}
STATE { m }
ASSIGNED {
    v (mV)
    ek (mV)
    ik (mA/cm2)
    m_inf
}
BREAKPOINT {
    SOLVE states METHOD cnexp
    ik = gkbar * m * (v - ek)
}
DERIVATIVE states {
    m_inf = 1 / (1 + exp((v - vhalf) / slope))
    m' = (m_inf - m) / 1 (ms)
}
INITIAL { m = 1 / (1 + exp((v - vhalf) / slope)) }
