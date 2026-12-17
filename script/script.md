# Manifold: video script (draft 1)

Audience: general public. Tone: casual, own voice. Target 3:45-4:00 (~560 words).

Timings are the narration below at a casual 150 words a minute (554 words, ~3:42
in all; about 4:36 at a slower 120); the visuals fill each segment to its narration. Built clip lengths are
from the current renders.

| # | Segment | ~Time | Built | Still to capture or make |
|---|---|---|---|---|
| 1 | Hook | 0:12 | hook, 22 s (Godot fly-through; best stretch 8-17 s, ends on empty sky) | |
| 2 | Inspirations; triangles vs infinite detail | 0:30 | zoom, 9.5 s (Godot, 15 km down to a carved close-up) | Minecraft, No Man's Sky (2-3 s each, labelled, own gameplay) |
| 3 | Raymarching | 0:27 | SphereTracing, 27 s | |
| 4 | Folds into fractals | 0:24 | Folds, 26 s | Optional: Godot clip editing folds live |
| 5 | 2021 prototype to an engine-agnostic core | 0:28 | EngineCore, 16 s | Prototype footage, ~10 s (recut from LatentSpaceAnimation demo0) |
| 6 | The blending pitfall | 0:34 | Blending, ~22 s; seam_hard / seam_smooth, 7 s each (Godot, same push with a hard border and a 100 m smooth band: about 25 vs 79 ms per frame) | |
| 7 | Realistic terrain | 0:44 | CubeSphere, 6 s (under "my prototype had a neural network", leading into the GAN tiles); erosion time-lapse, 13 s; RiversJulia, 18 s | GAN tiles, ~10 s (recut from demo0) |
| 8 | Meshing for physics; hybrid rendering | 0:29 | SurfaceNets, 20 s; hybrid_mesh / hybrid_march, 8 s each (Godot, same path with and without the planet mesh; GPU ms per frame in their meta files: about 26 vs 33 ms median, 20-24% saved) | Frame-time overlay for the hybrid pair, in the edit (digging footage skipped: not a priority) |
| 9 | Close | 0:08 | orbit, 11 s (Godot pull-back, sunlit side) | |

## Narration

**[1]** *(music, flying in)* So this is a planet. It's about ten kilometres across, and nothing here was built by hand. The hills, the valleys, that huge fractal thing... it's all coming out of math.

**[2]** Games have been generating worlds for a long time. Minecraft makes endless worlds out of blocks, and No Man's Sky, which is honestly my biggest inspiration, generates whole planets you can fly down to. But both of them turn everything into triangles before they draw it. And that's fine, until you want detail that just keeps going, like this. You'd run out of triangles way before you ran out of fractal.

**[3]** So I use something called raymarching instead. For every pixel, I send a ray out into the world. And the world is basically one function that answers one question: how far am I from the nearest surface? If the answer's ten metres, the ray can safely jump ten metres. Then it asks again, and jumps again, until it hits something.

**[4]** The fractals themselves are surprisingly simple. You take space and fold it, kind of like paper. Mirror it here, turn it inside out there, scale it up, and then just repeat that a bunch of times. Each fold is like a building block, so I can swap them around and get a totally different shape.

**[5]** This actually isn't my first try at this. Back in 2021 I made a prototype in Unreal, using voxels. It sort of worked, but it was stuck inside one engine and one plugin. So this time I wrote my own core that doesn't care what engine draws it. The same math runs on the graphics card for what you see, and on the processor for stuff like physics.

**[6]** One thing I learned the hard way was blending. I wanted the planet to kind of melt into the fractal. And if you just mix the two together, it looks fine, but that "how far away" answer stops being honest. If you trust it, rays go straight through walls. If you play it safe, they crawl, and those spots end up about three times slower. For now I'm just paying that price, because nothing cheaper I've tried looks as good.

**[7]** Then there's making the terrain feel real. My prototype used a neural network, a GAN, to dream up terrain tiles. It looked kind of neat, but it was really just imitating erosion without any of the actual physics. So this time I went the other way and actually simulated it. Rain falls and carves out valleys. It's slow, but it's real. To make it faster, maybe fractals again. If you put a Julia set next to a river network, you get the same winding, branching thing at every scale. I wouldn't be surprised if fractals end up being part of the answer.

**[8]** And you need to be able to walk on all this. Physics wants triangles. So the game builds a small mesh around the player, just enough to stand on, and rebuilds it as you move. And it turns out triangles help with drawing too. If I draw the plain ground as a mesh and save raymarching for the fancy stuff, that cuts about a quarter of the work.

**[9]** So that's Manifold. Worlds built out of math, shaped by simulation, and drawn by whatever engine you want. Thanks for watching.
