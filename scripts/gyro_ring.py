"""Where does friction-driven growth end once a quartic wall is added?
CC0. NumPy and SciPy; writes no files.
Model: z'' = k z - beta |z|^2 z - i B z' - gamma z', with z = x + i y.
Compares full integration with a slow-orbit formula for radius and angle.
"""
import numpy as np
from scipy.integrate import solve_ivp, quad

K = BETA = 1.0; B = 3.0; RING = (K / BETA)**.5
slow = lambda r: (B - np.sqrt(B * B - 4 * (K - BETA * r * r))) / 2      # circular orbit rate
dslow = lambda r: -2 * BETA * r / np.sqrt(B * B - 4 * (K - BETA * r * r))
density = lambda r: (B - 2 * slow(r) - r * dslow(r)) / r                # gamma * |d angle / d r|


def run(g, r0=.1):
    f = lambda t, y: [y[2], y[3], (K - BETA * (y[0]**2 + y[1]**2)) * y[0] + B * y[3] - g * y[2],
                      (K - BETA * (y[0]**2 + y[1]**2)) * y[1] - B * y[2] - g * y[3],
                      g * (y[2]**2 + y[3]**2), (y[0] * y[3] - y[1] * y[2]) / (y[0]**2 + y[1]**2)]
    end = 90 / g; t = np.linspace(0, end, 4001)
    s = solve_ivp(f, (0, end), [r0, 0, 0, -slow(r0) * r0, 0, 0], t_eval=t, method='DOP853', rtol=1e-11, atol=1e-13)
    x, y, u, v, work, ang = s.y; r = np.hypot(x, y); e = (u*u + v*v) / 2 - K * r*r / 2 + BETA * r**4 / 4
    a = solve_ivp(lambda t, q: [g * slow(q[0]) / density(q[0]) ], (0, end), [r0], t_eval=t, rtol=1e-10, atol=1e-12).y[0]
    turn = quad(density, r0, RING)[0] / g
    late = (abs(r - RING) < 1e-3) & (abs(r - RING) > 1e-6)
    rate = -np.polyfit(t[late], np.log(abs(r[late] - RING)), 1)[0]
    lam = np.roots([1, 2 * g, g * g + 2 * K + B * B, 2 * K * g]); lam = -max(lam.real)
    print(f'gamma {g}: final radius {r[-1]:.9f} speed {np.hypot(u, v)[-1]:.1e} largest radius {r.max():.6f} '
          f'energy balance {abs(e + work - e[0]).max():.1e}\n   largest radius gap to slow formula {abs(r - a).max():.5f}; '
          f'angle {-ang[-1]:.3f} predicted {turn:.3f}; final rate/gamma {rate/g:.5f} exact linear {lam/g:.5f} small-gamma {2*K/(B*B+2*K):.5f}', flush=True)


if __name__ == '__main__':
    for g in (.2, .05, .0125): run(g)
