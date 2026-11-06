COMMENT
Hyperpolarisation-activated cation current (Huguenard & McCormick 1992).
Opens when the cell is hyperpolarised and pulls it back toward -43 mV:
the "sag" in response to a negative current step, rebound firing, and
the slow pacemaking of many cell types.
ENDCOMMENT
NEURON {
    THREADSAFE
    SUFFIX ih
    NONSPECIFIC_CURRENT i
    RANGE ghbar, eh, n_inf, tau_n, shift
}
UNITS {
    (mV) = (millivolt)
    (mA) = (milliamp)
}
PARAMETER {
    ghbar = 0.0001 (mho/cm2)
    eh    = -43    (mV)
    shift = 0      (mV)
}
STATE { n }
ASSIGNED {
    v (mV)
    i (mA/cm2)
    n_inf
    tau_n (ms)
}
BREAKPOINT {
    SOLVE states METHOD cnexp
    i = ghbar * n * (v - eh)
}
DERIVATIVE states {
    rates(v)
    n' = (n_inf - n) / tau_n
}
INITIAL { rates(v)  n = n_inf }
PROCEDURE rates(v (mV)) {
    LOCAL vs
    vs = v + shift
    n_inf = 1 / (1 + exp((vs + 75) / 5.5))
    tau_n = 1 / (exp(-14.59 - 0.086 * vs) + exp(-1.87 + 0.0701 * vs))
}
