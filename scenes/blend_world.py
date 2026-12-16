"""The 2D world for the blending scene: a planet side, a fractal side, and the
ways to join them (hard switch, smooth blend, stepped slices).

Everything works on numpy arrays of x, y so the same code draws the images and
marches the rays.
"""

import numpy as np


def sd_box(x, y, cx, cy, hx, hy):
    qx, qy = np.abs(x - cx) - hx, np.abs(y - cy) - hy
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)


def sd_disc(x, y, cx, cy, r):
    return np.hypot(x - cx, y - cy) - r


GROUND = -2.6


def planet(x, y):
    """Rolling hills: a flat ground with big buried discs bulging through it."""
    d = y - GROUND
    for cx, cy, r in [(-6.5, -5.2, 3.2), (-2.5, -6.0, 3.9), (1.5, -5.5, 3.3), (5.5, -6.2, 4.0)]:
        d = np.minimum(d, sd_disc(x, y, cx, cy, r))
    return d


def fractal(x, y):
    """Blocky towers on the same ground: tall, thin and close together."""
    d = y - (GROUND - 0.4)
    for cx, h, hw in [(-6.2, 1.5, 0.35), (-4.9, 2.6, 0.3), (-3.6, 1.2, 0.45), (-2.3, 3.4, 0.3),
                      (-1.0, 2.0, 0.4), (0.3, 3.8, 0.3), (1.6, 1.6, 0.45), (2.9, 3.0, 0.3),
                      (4.2, 2.2, 0.4), (5.5, 3.5, 0.3), (6.7, 1.8, 0.4)]:
        d = np.minimum(d, sd_box(x, y, cx, GROUND + h / 2, hw, h / 2))
        # A ledge on every other tower.
        if h > 2.5:
            d = np.minimum(d, sd_box(x, y, cx + 0.4, GROUND + h * 0.7, 0.45, 0.08))
    return d


def weight(x, centre=0.0, width=1.5):
    """0 on the planet side, 1 on the fractal side, smoothstep across the band."""
    if width <= 1e-6:
        return (x > centre).astype(float)
    t = np.clip((x - (centre - width / 2)) / width, 0, 1)
    return t * t * (3 - 2 * t)


def blended(x, y, width=1.5):
    w = weight(x, width=width)
    return (1 - w) * planet(x, y) + w * fractal(x, y)


def slice_edges(width=1.5, n=3):
    return np.linspace(-width / 2, width / 2, n + 1)


def sliced_weight(x, width=1.5, n=3):
    """Constant mixes, one per slice: (i+1)/(n+1); pure worlds outside the band."""
    edges = slice_edges(width, n)
    w = np.where(x > edges[-1], 1.0, 0.0)
    for i in range(n):
        w = np.where((x >= edges[i]) & (x <= edges[i + 1]), (i + 1) / (n + 1), w)
    return w


def sliced(x, y, width=1.5, n=3):
    w = sliced_weight(x, width, n)
    return (1 - w) * planet(x, y) + w * fractal(x, y)


# Marching -------------------------------------------------------------------------
def march(field, o, d, step_scale=1.0, walls=None, eps=0.02, max_t=20.0, max_steps=400):
    """Sphere-trace one ray. walls: x positions the ray must stop at (slice joins).
    Returns the points visited, the step radii, and whether it ended inside rock."""
    o, d = np.asarray(o, float), np.asarray(d, float)
    t, pts, radii = 0.0, [], []
    for _ in range(max_steps):
        p = o + t * d
        f = float(field(np.array([p[0]]), np.array([p[1]]))[0])
        pts.append(p)
        if f < eps:
            return pts, radii, f < -eps
        step = f * step_scale
        if walls is not None and abs(d[0]) > 1e-9:
            for wx in walls:
                tw = (wx - p[0]) / d[0]
                if tw > 1e-4:
                    step = min(step, tw + 1e-3)
        radii.append(step)
        t += step
        if t > max_t:
            break
    return pts, radii, False


def lipschitz(field, x0=-7, x1=7, y0=-4, y1=4, n=700):
    """Steepest slope of the field on a grid: the safe step is f / this."""
    y, x = np.mgrid[y1:y0:n * 1j, x0:x1:n * 1j]
    f = field(x, y)
    h = (x1 - x0) / (n - 1)
    gy, gx = np.gradient(f, h)
    return float(np.hypot(gx, gy).max())
