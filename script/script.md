# Manifold: video script (draft 1)

Audience: general public. Tone: casual, own voice. Target 3:45-4:00 (~560 words).

| # | Segment | ~Time | Visuals |
|---|---|---|---|
| 1 | Hook | 0:15 | Fly-through (Godot) |
| 2 | Inspirations; triangles vs infinite detail | 0:20 | Minecraft, No Man's Sky (2-3 s each, labelled); zoom into the fractal |
| 3 | Raymarching | 0:30 | Manim: ray stepping through circles |
| 4 | Folds into fractals | 0:30 | Manim: space folding; Godot clip editing folds |
| 5 | 2021 prototype to an engine-agnostic core | 0:25 | Prototype footage; box diagram |
| 6 | The blending pitfall | 0:25 | Manim: ray overshoots into rock, then crawls |
| 7 | Realistic terrain | 0:35 | GAN tiles, erosion sim, Julia set beside a river network |
| 8 | Meshing for physics; hybrid rendering | 0:25 | Wireframe mesh around the player, digging |
| 9 | Close | 0:10 | Planet from orbit |

## Narration

**[1]** *(music, flying in)* This is a planet about five kilometres across. The hills, the canyons, that giant fractal sticking out of it: none of it was modelled by hand. It's all math.

**[2]** Games have been generating worlds for a long time. Minecraft builds endless worlds out of blocks. No Man's Sky, my biggest inspiration, generates whole galaxies of planets you can land on. But under the hood, both turn their worlds into triangles before drawing them, millions of tiny flat pieces. That works great until you want detail that goes all the way down, like this. You'd run out of triangles long before you ran out of fractal.

**[3]** So instead I use something called raymarching. For every pixel on screen, I send a ray out into the world. The whole world is one function that answers one question: how far am I from the nearest surface? If it says ten metres, I can safely jump ten metres. Ask again, jump again, until I hit something. No triangles, just one question asked a lot of times.

**[4]** And the fractals are surprisingly simple. Take space and fold it like paper: mirror it here, turn it inside out there, scale it up. Then do it again, and again. A handful of folds repeated a dozen times gives you *this*. Each fold is a building block, so I can mix and match them to get a completely different world.

**[5]** This isn't my first attempt. In 2021 I built a prototype in Unreal using voxels, which are basically 3D pixels. It sort of worked, but it was locked into one engine and one plugin. This time I wrote my own core that doesn't care which engine draws it. The same math runs on the graphics card for visuals and on the processor for gameplay. Right now it lives in Godot.

**[6]** One lesson I learned the hard way was blending. I wanted the planet to melt smoothly into the fractal. If you just mix the two, it *looks* fine, but the "how far away" answer stops being honest. Trust it and rays punch through walls. Play it safe and they crawl, and those areas run twice as slow. My fix was to blend in steps: a few layers of fixed mixes with clean edges between them. It looks almost as smooth and costs much less.

**[7]** Then there's making terrain feel real. My prototype had a neural network, a GAN, dream up terrain tiles. It looked neat, but it was imitating erosion without doing any of the physics. So this time I went the other way and simulated it. Rain falls and carves out valleys. That's slow, but it gives me a solid baseline to experiment from. Maybe AI diffusion models can speed it up. Or maybe fractals again. Put a simple Julia set next to a river network, and look at that winding branching that repeats at every scale. I wouldn't be surprised if fractals turn out to be part of the answer for real-time terrain.

**[8]** Of course, you need to be able to walk on all this, and physics engines don't understand math functions. They want triangles. So around the player, the game builds a small mesh on the fly, just enough to stand on, and rebuilds it as you dig. It turns out triangles help with drawing too: rendering the plain ground as a mesh and saving raymarching for the fancy stuff roughly halves the work.

**[9]** So that's Manifold: worlds built from math, shaped by simulation, and drawn by whichever engine you like. Thanks for watching.
