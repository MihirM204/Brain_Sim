"""
Cortical basket cell (parvalbumin fast-spiking interneuron): the cortex's
main inhibitory neuron, about 40% of its interneurons. Its axon forms
baskets around pyramidal somata, so it controls spike timing and gain,
and its reciprocal coupling with pyramids generates the gamma rhythm.

Signature (Connors & Gutnick 1990; Kawaguchi & Kubota 1997):
- narrow spikes (< 0.6 ms), deep fast AHP
- high rates (100-300 Hz) with no adaptation
- rests near -70 mV

Model: the same recipe as the striatal fast-spiking cell (Traub-type
Na/K at high density, firm leak) without the striatal inward rectifier.
"""
import numpy as np

from brain.cells import base
from brain.cells.striatal_fs import t_spike_shape, t_drive
from brain.testing import Test


class Cell(base.Cell):
    """Narrow-spiking, non-adapting, high-rate interneuron."""
    name = "basket"
    kind = "I"

    def build(self):
        soma = self.sec("soma", L=15, diam=15)
        self.dends = [self.sec(f"dend{i}", L=120, diam=1.0, parent=soma, loc=1.0) for i in range(4)]
        self.insert(soma, "hh2", gnabar=0.2, gkbar=0.2, vtraub=-55)
        self.passive(soma, g=0.0005, e=-70)
        soma.ena, soma.ek = 50, -90
        for d in self.dends:
            self.passive(d, g=0.0005, e=-70)

    def exc_targets(self):
        return [d(0.5) for d in self.dends]

    def inh_targets(self):
        return [self.soma(0.5)]


TESTS = [
    Test("narrow, non-adapting spikes", t_spike_shape, "rest < -65 mV; width < 0.6 ms; 50-300 Hz at 0.3 nA; adaptation < 1.3"),
    Test("rate follows drive", t_drive, "monotonic; < 150 Hz at 0.2 nA, < 450 Hz at 0.5 nA"),
]
