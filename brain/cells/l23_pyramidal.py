"""
Layer 2/3 pyramidal cell: the cortex's cortico-cortical neuron. Receives
layer 4 (feedforward) on its basal dendrites and feedback on its tuft;
projects horizontally within the area and to other cortical areas, and
down to layer 5. Fires sparsely in vivo.

Signature (Mason & Larkman 1990):
- regular spiking with adaptation, no bursts
- a modest sag; a high input resistance (small cell)
- rate follows drive to about 80 Hz

Model: the pyramidal plan at L2/3 size (300 um trunk).
"""
from brain.cells import pyramidal as P
from brain.testing import Test


class Cell(P.Pyramidal):
    """Small, regular, adapting cortico-cortical pyramid."""
    name = "l23_pyramidal"
    soma_diam = 15.0
    trunk_len, trunk_diam = 300.0, 2.0
    tuft_len, tuft_diam, n_tuft = 150.0, 1.2, 2
    basal_len, basal_diam, n_basal = 120.0, 1.2, 3
    g_ih_trunk, g_ih_tuft = 0.0002, 0.0003


TESTS = [
    Test("regular adapting firing", lambda c: P.t_regular_adapting(c, amp=0.2), "rest -80..-60 mV; 5-60 Hz at 0.2 nA; adaptation >= 1.3"),
    Test("h-current sag", lambda c: P.t_sag(c, amp=-0.2), "sag > 1 mV at -0.2 nA"),
    Test("rate follows drive", lambda c: P.t_drive(c, amps=(0.1, 0.2, 0.4)), "monotonic 0.1/0.2/0.4 nA, < 150 Hz"),
]
