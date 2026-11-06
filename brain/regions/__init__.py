"""
Brain regions (phase 2). Each module in REGISTRY builds one region from
the cell library, wires it with the design doc's local circuit, drives it
with generated input, and defines the tests for its signature.
"""
REGISTRY = {
    "brainstem": "brain.regions.brainstem",
    "cerebellum": "brain.regions.cerebellum",
    "thalamus": "brain.regions.thalamus",
    "basal_ganglia": "brain.regions.basal_ganglia",
    "hippocampus": "brain.regions.hippocampus",
    "sensory_cortex": "brain.regions.cortex",
    "motor_cortex": "brain.regions.cortex",
    "association_cortex": "brain.regions.cortex",
    "prefrontal_cortex": "brain.regions.cortex",
}
