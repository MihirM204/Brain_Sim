COMMENT
Dual-exponential conductance synapse with pair-based STDP.

Each incoming NetCon carries its own learned weight.
  weight[0] = initial weight (uS)          set from Python, >= 0
  weight[1] = learned weight (uS)          read from Python
  weight[2], weight[3] = pre spike time and trace   internal

Post-synaptic spikes arrive on a separate NetCon whose weight[0] = -1.

All-to-all pairing using traces (every pre/post spike pair counts):
Pre spike  (pre after post -> depression):
    w -= Aminus * wmax * ypost(t)      ypost = sum exp(-(t - t_post)/tau_minus)
Post spike (pre before post -> potentiation), applied to every input:
    w += Aplus  * wmax * xpre(t)       xpre  = sum exp(-(t - t_pre )/tau_plus)
Weights are clipped to [0, wmax]. Set learn = 0 to freeze them.
ENDCOMMENT

NEURON {
    THREADSAFE
    POINT_PROCESS STDPSyn
    RANGE tau1, tau2, e, i, g
    RANGE wmax, Aplus, Aminus, tau_plus, tau_minus, learn, tpost
    NONSPECIFIC_CURRENT i
}

UNITS {
    (nA) = (nanoamp)
    (mV) = (millivolt)
    (uS) = (microsiemens)
}

PARAMETER {
    tau1 = 0.5 (ms) <1e-9,1e9>
    tau2 = 3   (ms) <1e-9,1e9>
    e = 0      (mV)
    wmax = 0.01 (uS)
    Aplus = 0.01
    Aminus = 0.0105
    tau_plus = 16.8 (ms)
    tau_minus = 33.7 (ms)
    learn = 1
}

ASSIGNED {
    v (mV)
    i (nA)
    g (uS)
    factor
    tpost (ms)
    ypost
}

STATE {
    A (uS)
    B (uS)
}

INITIAL {
    LOCAL tp
    if (tau1/tau2 > 0.9999) {
        tau1 = 0.9999*tau2
    }
    if (tau1/tau2 < 1e-9) {
        tau1 = tau2*1e-9
    }
    A = 0
    B = 0
    tp = (tau1*tau2)/(tau2 - tau1) * log(tau2/tau1)
    factor = -exp(-tp/tau1) + exp(-tp/tau2)
    factor = 1/factor
    tpost = -1e9
    ypost = 0
}

BREAKPOINT {
    SOLVE state METHOD cnexp
    g = B - A
    i = g*(v - e)
}

DERIVATIVE state {
    A' = -A/tau1
    B' = -B/tau2
}

NET_RECEIVE(w0 (uS), w (uS), tpre (ms), xpre) {
    : all-to-all pairing via traces: xpre (one per input) and ypost
    : (one per synapse) jump by 1 at each spike and decay exponentially
    INITIAL {
        w = w0
        tpre = -1e9
        xpre = 0
    }
    if (w0 >= 0) {
        : presynaptic spike: deliver conductance, then depress
        A = A + w*factor
        B = B + w*factor
        if (learn > 0) {
            w = w - Aminus*wmax*ypost*exp(-(t - tpost)/tau_minus)
            if (w < 0) { w = 0 }
        }
        xpre = xpre*exp(-(t - tpre)/tau_plus) + 1
        tpre = t
    } else {
        : postsynaptic spike: potentiate all inputs
        ypost = ypost*exp(-(t - tpost)/tau_minus) + 1
        tpost = t
        if (learn > 0) {
            FOR_NETCONS(w0x, wx (uS), tprex (ms), xprex) {
                if (w0x >= 0) {
                    wx = wx + Aplus*wmax*xprex*exp(-(t - tprex)/tau_plus)
                    if (wx > wmax) { wx = wmax }
                }
            }
        }
    }
}
