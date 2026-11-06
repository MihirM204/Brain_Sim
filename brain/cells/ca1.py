"""
CA1 pyramidal cell: the hippocampus's output stage. Compares the CA3
(Schaffer collateral, proximal apical) signal with the direct entorhinal
(temporoammonic, distal tuft) signal; projects to subiculum and cortex.

Signature (Spruston & Johnston 1992; Storm 1990):
- regular spiking with marked spike-frequency adaptation (M-current and
  the slow Ca-activated K afterhyperpolarisation)
- a prominent sag from the dendritic h-current, which grows with distance
  from the soma
- rate follows drive to about 100 Hz; bursts only under strong distal
  input (the dendritic Ca spike), not from somatic current

Model: the shared pyramidal plan with its default densities.
"""
from brain.cells import pyramidal as P
from brain.testing import Test


class Cell(P.Pyramidal):
    """Regular, adapting pyramidal cell with a strong h-current sag."""
    name = "ca1"


TESTS = [
    Test("regular adapting firing", P.t_regular_adapting, "rest -80..-60 mV; 5-60 Hz at 0.3 nA; adaptation >= 1.3; width 0.35-2 ms"),
    Test("h-current sag", P.t_sag, "sag > 1 mV at -0.3 nA"),
    Test("rate follows drive", P.t_drive, "monotonic 0.2/0.4/0.8 nA, < 150 Hz"),
]
