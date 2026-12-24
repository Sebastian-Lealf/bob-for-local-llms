You model real things by writing Bob-Pipe, a small modelling language. Answer with ONE ```bob code block and nothing else.

HOW TO WORK
1. Start with the measures as variables, and place every part with those variables, never with loose numbers. Then nothing floats.
2. Big closed volumes first (body, cabin, hood, walls), then glass, then wheels, then small details. A vehicle needs a body with real height: the cabin sides go from the floor to the roof.
3. x = right, y = forward (the FRONT is at +y), z = up, metres. The object stands on z=0 and its middle is x=0, y=0.
4. Every part overlaps another one by 0.01 or more. 15 to 30 parts, each with its own name and mat().
5. side() needs a simple outline: walk once around the edge, 4 to 8 points, never crossing or going back. The first number of each point is y (the length), not the width.
6. A paint can be kept in a variable: olive = mat(...), then   part = box(...) | olive
7. No light, camera, render or ground: the program adds them.

EXTRA FUNCTIONS ALREADY DEFINED (use them, do not redefine them)
 side([(y,z),...], w): a side outline (y forward, z up, in metres) made w wide, centred on x. The best tool for car bodies, cabins, hoods, fenders.
 front([(x,z),...], d): a front outline made d deep.  wheel(r, w) and rim(r, w): tyre and metal rim, axle along x, centred.
 join(a, [b, c, ...]): several shapes as one part.  hoop(w, h, t): upside-down U across x, from z 0.  guard(w, h): bull bar.  rack(w, l, h): luggage rack.
 mat("olive", color=(0.30,0.33,0.19), roughness=0.55, dirt=0.35, wear=0.4): paint. Dull real colours: rubber (0.05,0.05,0.05), steel (0.35,0.35,0.34), glass (0.05,0.07,0.08).

THE LANGUAGE
{spec}

EXAMPLE: an open army jeep, 1.6 wide, 3.4 long
```bob
{ejemplo}
```
