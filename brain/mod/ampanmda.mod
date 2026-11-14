COMMENT
Excitatory synapse with a fast AMPA and a slow NMDA component, plus the
same all-to-all STDP rule as stdpsyn.mod.

AMPA: dual exponential, rise tau1a, decay tau2a (~3 ms)
NMDA: dual exponential, rise tau1n, decay tau2n (~100 ms), scaled by
      nmda_ratio and blocked by magnesium at rest (Jahr & Stevens 1990):
          B(v) = 1 / (1 + exp(-0.062 v) * mg / 3.57)
      so NMDA current flows mainly when the cell is already depolarised.
      That long, activity-dependent current is what lets a group of
      mutually connected cells keep each other firing after input ends.
      NMDA saturates per connection (Wang 1999): each spike opens a fraction
      nmda_sat of the receptors still closed, so a connection firing at
      40 Hz gives far less than 8x the drive of one firing at 5 Hz. This
      caps how hard an active assembly can drive itself (set 0 to disable).

Each incoming NetCon carries its own learned weight (uS):
  weight[0] initial weight (>= 0), weight[1] learned weight,
  weight[2..4] internal (pre spike time, pre trace, NMDA occupancy)
Post-synaptic spikes arrive on a NetCon with weight[0] = -1.
Set learn = 0 to freeze weights.
ENDCOMMENT

NEURON {
    THREADSAFE
    POINT_PROCESS AmpaNmdaSTDP
    RANGE tau1a, tau2a, tau1n, tau2n, e, mg, nmda_ratio, nmda_sat
    RANGE i, iampa, inmda, gampa, gnmda
    RANGE wmax, Aplus, Aminus, tau_plus, tau_minus, learn, tpost
    NONSPECIFIC_CURRENT i
}

UNITS {
    (nA) = (nanoamp)
    (mV) = (millivolt)
    (uS) = (microsiemens)
    (mM) = (milli/liter)
}

PARAMETER {
    tau1a = 0.5 (ms) <1e-9,1e9>
    tau2a = 3   (ms) <1e-9,1e9>
    tau1n = 2   (ms) <1e-9,1e9>
    tau2n = 100 (ms) <1e-9,1e9>
    e = 0       (mV)
    mg = 1      (mM)
    nmda_ratio = 1
    nmda_sat = 0.3   : fraction of a connection's NMDA receptors one spike opens
    wmax = 0.01 (uS)
    Aplus = 0.01
    Aminus = 0.0105
    tau_plus = 20 (ms)
    tau_minus = 20 (ms)
    learn = 1
}

ASSIGNED {
    v (mV)
    i (nA)
    iampa (nA)
    inmda (nA)
    gampa (uS)
    gnmda (uS)
    fa
    fn
    tpost (ms)
    ypost
}

STATE {
    Aa (uS)
    Ba (uS)
    An (uS)
    Bn (uS)
}

INITIAL {
    if (tau1a/tau2a > 0.9999) { tau1a = 0.9999*tau2a }
    if (tau1n/tau2n > 0.9999) { tau1n = 0.9999*tau2n }
    Aa = 0  Ba = 0  An = 0  Bn = 0
    fa = peakfactor(tau1a, tau2a)
    fn = peakfactor(tau1n, tau2n)
    tpost = -1e9
    ypost = 0
}

FUNCTION peakfactor(t1, t2) {
    LOCAL tp
    tp = (t1*t2)/(t2 - t1) * log(t2/t1)
    peakfactor = 1/(-exp(-tp/t1) + exp(-tp/t2))
}

FUNCTION mgblock(v (mV)) {
    mgblock = 1/(1 + exp(-0.062*v)*mg/3.57)
}

BREAKPOINT {
    SOLVE state METHOD cnexp
    gampa = Ba - Aa
    gnmda = (Bn - An)*mgblock(v)
    iampa = gampa*(v - e)
    inmda = gnmda*(v - e)
    i = iampa + inmda
}

DERIVATIVE state {
    Aa' = -Aa/tau1a
    Ba' = -Ba/tau2a
    An' = -An/tau1n
    Bn' = -Bn/tau2n
}

NET_RECEIVE(w0 (uS), w (uS), tpre (ms), xpre, snmda) {
    LOCAL ds
    INITIAL {
        w = w0
        tpre = -1e9
        xpre = 0
        snmda = 0
    }
    if (w0 >= 0) {
        : without STDP the synapse follows weight[0], so code that rescales
        : weight[0] during a run (dopamine gain, three-factor learning,
        : imposed weights) takes effect as it does for Exp2Syn
        if (learn == 0) { w = w0 }
        Aa = Aa + w*fa
        Ba = Ba + w*fa
        : NMDA saturation (per connection): the fraction of this connection's
        : receptors that a spike can still open shrinks as they fill up, so a
        : fast-firing input gives bounded NMDA drive. An isolated spike gives
        : the same conductance as without saturation.
        : nmda_sat = fraction opened per spike (0 = no saturation)
        ds = 1
        if (nmda_sat > 0) {
            snmda = snmda*exp(-(t - tpre)/tau2n)
            ds = 1 - snmda
            snmda = snmda + nmda_sat*ds
        }
        An = An + w*nmda_ratio*fn*ds
        Bn = Bn + w*nmda_ratio*fn*ds
        if (learn > 0) {
            w = w - Aminus*wmax*ypost*exp(-(t - tpost)/tau_minus)
            if (w < 0) { w = 0 }
        }
        xpre = xpre*exp(-(t - tpre)/tau_plus) + 1
        tpre = t
    } else {
        ypost = ypost*exp(-(t - tpost)/tau_minus) + 1
        tpost = t
        if (learn > 0) {
            FOR_NETCONS(w0x, wx (uS), tprex (ms), xprex, sx) {
                if (w0x >= 0) {
                    wx = wx + Aplus*wmax*xprex*exp(-(t - tprex)/tau_plus)
                    if (wx > wmax) { wx = wmax }
                }
            }
        }
    }
}
