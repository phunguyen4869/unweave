# DeFormer integration

Add explicit deformer-s and deformer-m choices alongside automatic model selection. Preserve old defaults and project files. Use CPU or CUDA, lazy cached weights and selective 12-stem decoding. Expose choices in the separation dialog and mixer. Install runtime dependencies without embedding checkpoints. Explain CC BY-NC 4.0.

## Approaches

Approved A: use openmirlab/deformer-infer to keep upstream streaming, verification and memory optimizations. B: vendoring gives more control but duplicates maintenance. Do not reinterpret acoustic/electric as lead/rhythm.
