"""
Cell library: one file per cell type. Each file defines

    class Cell(base.Cell)   the model
    TESTS = [...]           its signature tests (see brain/testing.py)

REGISTRY maps a cell name (as used on the command line and by the
regions) to its module. Order = the order the brain is built in.
"""
REGISTRY = {
    # brainstem
    "modulator":      "brain.cells.modulator",       # dopamine / NA / 5-HT / ACh pacemaker
    "pontine":        "brain.cells.pontine",         # pontine relay
    # cerebellum
    "granule":        "brain.cells.granule",
    "golgi":          "brain.cells.golgi",
    "purkinje":       "brain.cells.purkinje",
    "deep_nuclear":   "brain.cells.deep_nuclear",
    "olive":          "brain.cells.olive",
    # thalamus
    "relay":          "brain.cells.relay",
    "reticular":      "brain.cells.reticular",
    # basal ganglia
    "msn":            "brain.cells.msn",
    "striatal_fs":    "brain.cells.striatal_fs",
    "pallidal":       "brain.cells.pallidal",
    "stn":            "brain.cells.stn",
    # hippocampus
    "dentate":        "brain.cells.dentate",
    "ca3":            "brain.cells.ca3",
    "ca1":            "brain.cells.ca1",
    # cortex
    "l5_pyramidal":   "brain.cells.l5_pyramidal",
    "l23_pyramidal":  "brain.cells.l23_pyramidal",
    "l6_pyramidal":   "brain.cells.l6_pyramidal",
    "l4_stellate":    "brain.cells.l4_stellate",
    "basket":         "brain.cells.basket",
    "martinotti":     "brain.cells.martinotti",
}
