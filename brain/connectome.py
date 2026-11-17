"""
The macro connectome: every pathway between regions, in one table.

Each region declares its afferent pathways as named *ports* (see
regions/base.py): the synapses a pathway makes, with the per-synapse
strength and fan-in the region was calibrated with. A pathway here names
the source population and the destination port; `scale` multiplies the
port's weight (a real source population fires at a different rate from
the generated trains the port was calibrated with), `delay` is the
conduction delay in ms, and `cross` marks pathways that cross the midline.

    PATHWAY(loop, src_region, src_pop, dst_region, dst_port, scale, delay, cross, k, pre, post)

src_region / dst_region are module names ("motor_cortex", "thalamus", ...)
resolved on the same side, or the other side when cross is True; the
brainstem is a single midline group. `pre` / `post` are optional
selectors: "ch0".."ch2" pick a basal-ganglia channel, "half" picks the
half of the (shared) pontine group that serves this side, "h0"/"h1" the
first/second half of a population (the two motor channels: GPi channel
0 -> motor relay half 0 -> motor cortex half 0, and 2 -> 1 -> 1).

Loops (design doc, "Macro wiring"): cortex-thalamus, cortex-cortex, corpus
callosum, basal ganglia, cerebellum, hippocampus, neuromodulators.
"""
from collections import namedtuple

Pathway = namedtuple("Pathway", "loop src_region src_pop dst_region dst_port scale delay cross k pre post share")


def P(loop, src_region, src_pop, dst_region, dst_port, scale=1.0, delay=None, cross=False, k=None, pre=None, post=None,
      share=1.0):
    """share: for ports with a shared fan-in (the striatum), this pathway's relative
    part of the target cells' fixed total k (default: equal parts)."""
    return Pathway(loop, src_region, src_pop, dst_region, dst_port, scale, delay, cross, k, pre, post, share)


PATHWAYS = [
    # ---- cortex-thalamus: relay cells to the cortex, layer 6 back ------------
    P("cortex-thalamus", "thalamus", "sensory_relay", "sensory_cortex", "thalamus", scale=0.35, delay=2.0, pre="t0", post="t0"),  # topographic:
    P("cortex-thalamus", "thalamus", "sensory_relay", "sensory_cortex", "thalamus", scale=0.35, delay=2.0, pre="t1", post="t1"),  # each patch of the
    # map to its own patch. No t2 -> t2: the go-cue patch (t2) reaches the striatum (thalamostriatal, below) but not a
    # sensory column; with it the go-driven third column's surround inhibition collapsed the stimulus column at cue
    # onset (README item 18; response-window L5 ratio 2.43 without it, accepted 15 Nov 2026)
    P("cortex-thalamus", "thalamus", "motor_relay", "motor_cortex", "thalamus", scale=2.0, delay=2.0, pre="h0", post="h0"),   # two motor channels:
    P("cortex-thalamus", "thalamus", "motor_relay", "motor_cortex", "thalamus", scale=2.0, delay=2.0, pre="h1", post="h1"),   # relay half -> cortex half
    # motor relay -> motor cortex scale 2.0 (1.0 on 17 Nov 2026 against the motor L5 volleys; back to 2.0 on 18 Nov: with
    # parallel loops and LAT_W 0.024 the volleys no longer hold the striatum, and at 1.0 motor cortex did not carry a
    # clean, learned striatal choice past the read-out on 28% of trials (S-D attempt 1); learned weights, 16 trials:
    # tc 1.5 no action 3/16, tc 2.0 0/16, all correct; README item 25)
    P("cortex-thalamus", "thalamus", "mediodorsal_relay", "prefrontal_cortex", "thalamus", scale=0.35, delay=2.0),
    P("cortex-thalamus", "thalamus", "mediodorsal_relay", "association_cortex", "thalamus", scale=0.35, delay=2.0),
    P("cortex-thalamus", "sensory_cortex", "l6", "thalamus", "l6_sensory", scale=0.6, delay=3.0),
    P("cortex-thalamus", "motor_cortex", "l6", "thalamus", "l6_motor", scale=0.6, delay=3.0),
    P("cortex-thalamus", "prefrontal_cortex", "l6", "thalamus", "l6_mediodorsal", scale=0.6, delay=3.0, k=3),
    P("cortex-thalamus", "association_cortex", "l6", "thalamus", "l6_mediodorsal", scale=0.6, delay=3.0, k=3),
    P("cortex-thalamus", "sensory_cortex", "l6", "thalamus", "l6_reticular", scale=0.6, delay=3.0, k=2),
    P("cortex-thalamus", "motor_cortex", "l6", "thalamus", "l6_reticular", scale=0.6, delay=3.0, k=2),
    P("cortex-thalamus", "prefrontal_cortex", "l6", "thalamus", "l6_reticular", scale=0.6, delay=3.0, k=2),
    P("cortex-thalamus", "association_cortex", "l6", "thalamus", "l6_reticular", scale=0.6, delay=3.0, k=2),
    P("cortex-thalamus", "sensory_cortex", "l5", "thalamus", "l5_mediodorsal", scale=1.5, delay=3.0),   # driving input to higher-order thalamus
    # ---- cortex-cortex: the forward stream and top-down feedback ------------
    P("cortex-cortex", "sensory_cortex", "l23", "association_cortex", "feedforward", scale=0.25, delay=(3.0, 5.0)),
    P("cortex-cortex", "association_cortex", "l23", "prefrontal_cortex", "feedforward", scale=0.25, delay=(3.0, 5.0)),
    P("cortex-cortex", "prefrontal_cortex", "l23", "motor_cortex", "feedforward", scale=0.25, delay=(3.0, 5.0)),
    P("cortex-cortex", "prefrontal_cortex", "l23", "association_cortex", "feedback", scale=0.25, delay=(3.0, 5.0)),
    P("cortex-cortex", "association_cortex", "l23", "sensory_cortex", "feedback", scale=0.25, delay=(3.0, 5.0)),
    P("cortex-cortex", "motor_cortex", "l23", "prefrontal_cortex", "feedback", scale=0.25, delay=(3.0, 5.0)),
    # ---- corpus callosum: layer 2/3 to the matching area on the other side --
    P("callosum", "sensory_cortex", "l23", "sensory_cortex", "callosal", scale=0.7, cross=True),
    P("callosum", "association_cortex", "l23", "association_cortex", "callosal", scale=0.7, cross=True),
    P("callosum", "prefrontal_cortex", "l23", "prefrontal_cortex", "callosal", scale=0.7, cross=True),
    P("callosum", "motor_cortex", "l23", "motor_cortex", "callosal", scale=0.7, cross=True),
    # ---- basal ganglia: layer 5 in, GPi out to the thalamus ------------------
    # cortex -> striatum: each striatal cell keeps its calibrated fan-in (shared
    # between the pathways that reach it, so k here is ignored for those cells);
    # scale 1.0 gives each MSN the same cortical drive as the old 15 inputs x 2.0
    # in a motor-only build (the motor-loops test needs it); in the full brain it
    # is a third of the old drive (45 x 2.0, which ran resting D1 7 / D2 14 Hz).
    # The full-brain decision is cleanest near 0.6 (README, phase 5, lesson 5)
    # channels 0 and 2 are the two action channels (motor and prefrontal input,
    # output to the two halves of the motor relay); channel 1 is the
    # non-motor loop (prefrontal and association input, output to mediodorsal)
    P("basal-ganglia", "motor_cortex", "l5", "basal_ganglia", "cortex", scale=1.0, delay=3.0, pre="h0", post="ch0", k=15),   # closed loops: each motor
    P("basal-ganglia", "motor_cortex", "l5", "basal_ganglia", "cortex", scale=1.0, delay=3.0, pre="h1", post="ch2", k=15),   # half drives its own channel
    P("basal-ganglia", "prefrontal_cortex", "l5", "basal_ganglia", "cortex", scale=1.0, delay=3.0, post="ch0", k=15),
    P("basal-ganglia", "prefrontal_cortex", "l5", "basal_ganglia", "cortex", scale=1.0, delay=3.0, post="ch2", k=15),
    P("basal-ganglia", "prefrontal_cortex", "l5", "basal_ganglia", "cortex", scale=1.0, delay=3.0, post="ch1", k=15),
    P("basal-ganglia", "association_cortex", "l5", "basal_ganglia", "cortex", scale=1.0, delay=3.0, post="ch1", k=15),
    P("basal-ganglia", "sensory_cortex", "l5", "basal_ganglia", "cortex", scale=1.0, delay=3.0, post="ch0", k=15),   # sensory cortex reaches
    P("basal-ganglia", "sensory_cortex", "l5", "basal_ganglia", "cortex", scale=1.0, delay=3.0, post="ch2", k=15),   # the action channels too
    P("basal-ganglia", "motor_cortex", "l5", "basal_ganglia", "hyperdirect", scale=1.0, delay=2.0, k=5),
    P("basal-ganglia", "prefrontal_cortex", "l5", "basal_ganglia", "hyperdirect", scale=1.0, delay=2.0, k=5),
    P("basal-ganglia", "thalamus", "sensory_relay", "basal_ganglia", "thalamostriatal", scale=2.0, delay=2.0, pre="t2"),  # salient-event (go cue) patch -> striatum
    P("basal-ganglia", "basal_ganglia", "gpi", "thalamus", "gpi_motor", scale=1.0, delay=2.0, pre="ch0", post="h0"),
    P("basal-ganglia", "basal_ganglia", "gpi", "thalamus", "gpi_motor", scale=1.0, delay=2.0, pre="ch2", post="h1"),
    P("basal-ganglia", "basal_ganglia", "gpi", "thalamus", "gpi_mediodorsal", scale=1.0, delay=2.0, pre="ch1"),
    # ---- cerebellum: motor cortex -> pons -> opposite cerebellum -> back -----
    P("cerebellum", "motor_cortex", "l5", "brainstem", "motor_cortex", scale=1.0, delay=4.0, post="half"),
    P("cerebellum", "brainstem", "pontine", "cerebellum", "mossy", scale=2.5, delay=3.0, cross=True, pre="half"),   # mossy fibres carry more than the motor-cortex copy
    P("cerebellum", "cerebellum", "deep_nuclear", "thalamus", "cerebellar_motor", scale=1.0, delay=4.0, cross=True),
    # ---- hippocampus: association cortex in (entorhinal), CA1 out -----------
    P("hippocampus", "association_cortex", "l23", "hippocampus", "entorhinal", scale=0.2, delay=3.0),
    P("hippocampus", "hippocampus", "ca1", "association_cortex", "hippocampal", scale=0.7, delay=(4.0, 8.0)),
    P("hippocampus", "hippocampus", "ca1", "prefrontal_cortex", "hippocampal", scale=0.7, delay=(4.0, 8.0)),
    # ---- neuromodulators: cortex controls its own modulation -----------------
    P("neuromodulators", "prefrontal_cortex", "l5", "brainstem", "prefrontal", scale=0.5, delay=5.0, k=3),
]

def motor_loop_excluded(p):
    """With basal_ganglia.PARALLEL_LOOPS: the pathways that do not exist when the motor and non-motor loops are
    separate circuits (prefrontal L5 -> the two action channels; prefrontal reaches channel 1 only)."""
    return (p.src_region == "prefrontal_cortex" and p.dst_region == "basal_ganglia" and p.dst_port == "cortex"
            and p.post in ("ch0", "ch2"))


LOOPS = []
for _p in PATHWAYS:
    if _p.loop not in LOOPS:
        LOOPS.append(_p.loop)

# Neuromodulator effects: each brainstem group's level (smoothed rate /
# baseline, 1 at rest) drives a knob in its target regions.
#   dopamine      -> basal ganglia: set_dopamine(level)
#   acetylcholine -> hippocampus: set_acetylcholine(level); thalamus arousal
#   noradrenaline -> thalamus arousal (with acetylcholine)
# Serotonin has no wired effect yet (design: "mixed, mostly damping").
EFFECTS = {
    "dopamine": [("basal_ganglia", "set_dopamine")],
    "acetylcholine": [("hippocampus", "set_acetylcholine")],
}
AROUSAL_SOURCES = ("noradrenaline", "acetylcholine")   # thalamus arousal = their mean level
