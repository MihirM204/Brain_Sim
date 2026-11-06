COMMENT
Delayed-rectifier potassium current with mammalian kinetics (Mainen &
Sejnowski 1996). Repolarises the spike. Rates at 23 degC, Q10 = 2.3.
ENDCOMMENT
NEURON {
    THREADSAFE
    SUFFIX kdr
    USEION k READ ek WRITE ik
    RANGE gkbar, vshift
    GLOBAL q10
}
UNITS {
    (mV) = (millivolt)
    (mA) = (milliamp)
}
PARAMETER {
    gkbar  = 0.01 (mho/cm2)
    vshift = 0    (mV)
    q10    = 2.3
    celsius       (degC)
}
STATE { n }
ASSIGNED {
    v (mV)
    ek (mV)
    ik (mA/cm2)
    tadj
    ninf ntau (ms)
}
BREAKPOINT {
    SOLVE states METHOD cnexp
    ik = gkbar * n * (v - ek)
}
DERIVATIVE states {
    rates(v)
    n' = (ninf - n) / ntau
}
INITIAL {
    tadj = q10 ^ ((celsius - 23) / 10)
    rates(v)
    n = ninf
}
FUNCTION trap(x, y) {
    if (fabs(x / y) < 1e-6) {
        trap = y * (1 - x / y / 2)
    } else {
        trap = x / (1 - exp(-x / y))
    }
}
PROCEDURE rates(v (mV)) {
    LOCAL vm, an, bn
    vm = v - vshift
    an = 0.02 * trap(vm - 25, 9)
    bn = 0.002 * trap(-(vm - 25), 9)
    ntau = 1 / (an + bn) / tadj
    ninf = an / (an + bn)
}
