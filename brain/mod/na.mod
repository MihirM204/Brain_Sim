COMMENT
Fast sodium current with mammalian kinetics (Mainen & Sejnowski 1996,
after Hamill et al.). Replaces the squid Hodgkin-Huxley channel, which
cannot fire at 36 degC. Rates are given at 23 degC and scaled by a Q10
of 2.3 to the simulation temperature.
ENDCOMMENT
NEURON {
    THREADSAFE
    SUFFIX na
    USEION na READ ena WRITE ina
    RANGE gnabar, vshift
    GLOBAL q10
}
UNITS {
    (mV) = (millivolt)
    (mA) = (milliamp)
}
PARAMETER {
    gnabar = 0.05 (mho/cm2)
    vshift = 0    (mV)
    q10    = 2.3
    celsius       (degC)
}
STATE { m h }
ASSIGNED {
    v (mV)
    ena (mV)
    ina (mA/cm2)
    tadj
    minf hinf mtau (ms) htau (ms)
}
BREAKPOINT {
    SOLVE states METHOD cnexp
    ina = gnabar * m*m*m*h * (v - ena)
}
DERIVATIVE states {
    rates(v)
    m' = (minf - m) / mtau
    h' = (hinf - h) / htau
}
INITIAL {
    tadj = q10 ^ ((celsius - 23) / 10)
    rates(v)
    m = minf
    h = hinf
}
FUNCTION trap(x, y) {        : x / (1 - exp(-x/y)), safe at x = 0
    if (fabs(x / y) < 1e-6) {
        trap = y * (1 - x / y / 2)
    } else {
        trap = x / (1 - exp(-x / y))
    }
}
PROCEDURE rates(v (mV)) {
    LOCAL vm, am, bm, ah, bh
    vm = v - vshift
    am = 0.182 * trap(vm + 35, 9)
    bm = 0.124 * trap(-(vm + 35), 9)
    mtau = 1 / (am + bm) / tadj
    minf = am / (am + bm)
    ah = 0.024 * trap(vm + 50, 5)
    bh = 0.0091 * trap(-(vm + 75), 5)
    htau = 1 / (ah + bh) / tadj
    hinf = 1 / (1 + exp((vm + 65) / 6.2))
}
