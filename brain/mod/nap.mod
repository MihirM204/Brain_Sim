COMMENT
Persistent (non-inactivating) sodium current. A small steady inward
current near threshold that keeps pacemaker cells (pallidum, Golgi,
Purkinje) firing with no synaptic input.
ENDCOMMENT
NEURON {
    THREADSAFE
    SUFFIX nap
    USEION na READ ena WRITE ina
    RANGE gnabar, vhalf, slope
}
UNITS {
    (mV) = (millivolt)
    (mA) = (milliamp)
}
PARAMETER {
    gnabar = 0.0001 (mho/cm2)
    vhalf  = -52    (mV)
    slope  = 4.6    (mV)
}
STATE { m }
ASSIGNED {
    v (mV)
    ena (mV)
    ina (mA/cm2)
    m_inf
}
BREAKPOINT {
    SOLVE states METHOD cnexp
    ina = gnabar * m * (v - ena)
}
DERIVATIVE states {
    m_inf = 1 / (1 + exp(-(v - vhalf) / slope))
    m' = (m_inf - m) / 1 (ms)
}
INITIAL { m = 1 / (1 + exp(-(v - vhalf) / slope)) }
