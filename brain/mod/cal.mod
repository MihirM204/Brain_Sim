COMMENT
High-threshold L-type calcium current. Opens during spikes and plateau
depolarisations, letting calcium in to drive the kca after-hyperpolarisation
and the slow pacemaking of neuromodulator cells.
ENDCOMMENT
NEURON {
    THREADSAFE
    SUFFIX cal
    USEION ca WRITE ica
    RANGE gcabar, eca, vhalf
}
UNITS {
    (mV) = (millivolt)
    (mA) = (milliamp)
}
PARAMETER {
    gcabar = 0.0005 (mho/cm2)
    eca    = 120    (mV)
    vhalf  = -10    (mV)
}
STATE { m }
ASSIGNED {
    v (mV)
    ica (mA/cm2)
    m_inf
}
BREAKPOINT {
    SOLVE states METHOD cnexp
    ica = gcabar * m*m * (v - eca)
}
DERIVATIVE states {
    m_inf = 1 / (1 + exp(-(v - vhalf) / 6))
    m' = (m_inf - m) / 1.5 (ms)
}
INITIAL { m = 1 / (1 + exp(-(v - vhalf) / 6)) }
