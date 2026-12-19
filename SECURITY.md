# Security Policy

**Orca Filament Painting Studio** is designed as a 100% offline, strictly **Low-Risk** OrcaSlicer plugin:
- Zero network requests, telemetry, or external API calls.
- Zero shell execution (`subprocess`, `os.system`), dynamic code execution (`eval`, `exec`), or raw filesystem writes.
- All optical simulation, heightfield meshing, and `.3MF` / `.STL` packaging runs strictly in-memory.

If you discover any security or stability issue, please open a GitHub issue on `hdonin/orca-filament-painting-studio`.
