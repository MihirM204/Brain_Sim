COMMENT
Persistent sodium current with slow inactivation. The fast activation gives
pacemaker cells their steady inward drive near threshold (as nap.mod does);
the slow inactivation gate (seconds) switches that drive off when the cell
sits depolarised for long, so the cell drops out of depolarisation block
and recovers its rhythm once strong input stops. Used by the neuromodulator
(dopamine, noradrenaline, serotonin, acetylcholine) cells: in these neurons
slow Na inactivation is what makes depolarisation block reversible.
ENDCOMMENT
NEURON {
    THREADSAFE
    SUFFIX napi
    USEION na READ ena WRITE ina
    RANGE gnabar, vhalf, slope, hvhalf, hslope, htau
}
UNITS {
    (mV) = (millivolt)
    (mA) = (milliamp)
}
PARAMETER {
    gnabar = 0.0003 (mho/cm2)
    vhalf  = -52    (mV)
    slope  = 4.6    (mV)
    hvhalf = -45    (mV)     : inactivation half point
    hslope = 5      (mV)
    htau   = 2000   (ms)     : slow: seconds
}
STATE { m h }
ASSIGNED {
    v (mV)
    ena (mV)
    ina (mA/cm2)
    m_inf
    h_inf
}
BREAKPOINT {
    SOLVE states METHOD cnexp
    ina = gnabar * m * h * (v - ena)
}
DERIVATIVE states {
    m_inf = 1 / (1 + exp(-(v - vhalf) / slope))
    h_inf = 1 / (1 + exp((v - hvhalf) / hslope))
    m' = (m_inf - m) / 1 (ms)
    h' = (h_inf - h) / htau
}
INITIAL {
    m = 1 / (1 + exp(-(v - vhalf) / slope))
    h = 1 / (1 + exp((v - hvhalf) / hslope))
}
