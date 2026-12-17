# Manifold: a procedural world engine built on distance fields

Manifold is a procedural world engine that represents an entire world as a signed distance field: a single function that returns the distance from any point to the nearest surface. Worlds are generated from a seed rather than placed by hand. The default world is a planet about ten kilometres across, merged with a large fractal centred on it.

The world is rendered by raymarching. Each pixel's ray advances by the distance the field reports until it reaches a surface, so geometric detail is not limited by a triangle budget and can be explored across scales. Fractals are built from sequences of space-folding operations, such as reflections, inversions and scaling. These operations are stored as data, so new shapes come from rearranging them.

The planet's terrain is shaped by a hydraulic erosion simulation, which refines the terrain in tiles as the viewer approaches. Physics uses a mesh that is extracted from the field near the player and rebuilt as they move. The same kind of mesh renders the plain ground, so the raymarcher only shades it instead of searching for it.

The core is engine-agnostic: a C++ library with a C interface. Its distance-field code is written once and compiled both as C++ for the CPU and as Slang for the GPU, so physics and rendering evaluate the same world. Godot is the current host.
