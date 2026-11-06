"""
Layer 6 pyramidal cell (corticothalamic): the cortex's feedback neuron to
the thalamus. Receives thalamic input directly and from layer 4; its thin
apical dendrite ends in layer 4. Sends axons to the thalamic relay and
reticular nuclei, and collaterals within the column. Corticothalamic
synapses facilitate, so these cells drive the thalamus most when they
fire in trains.

Signature (Mercer et al. 2005):
- regular spiking with adaptation; fires readily in trains
- little sag (sparse h-current, short apical dendrite)

Model: the pyramidal plan at L6 size (thin 500 um trunk, no real tuft).
"""
from brain.cells import pyramidal as P
from brain.testing import Test


class Cell(P.Pyramidal):
    """Regular, adapting corticothalamic pyramid."""
    name = "l6_pyramidal"
    soma_diam = 16.0
    trunk_len, trunk_diam = 500.0, 1.8
    tuft_len, tuft_diam, n_tuft = 100.0, 1.0, 2
    basal_len, basal_diam, n_basal = 150.0, 1.2, 3
    g_ih_trunk, g_ih_tuft = 0.0001, 0.0001


TESTS = [
    Test("regular adapting firing", lambda c: P.t_regular_adapting(c, amp=0.25), "rest -80..-60 mV; 5-60 Hz at 0.25 nA; adaptation >= 1.3"),
    Test("rate follows drive", lambda c: P.t_drive(c, amps=(0.15, 0.3, 0.6)), "monotonic 0.15/0.3/0.6 nA, < 150 Hz"),
]
