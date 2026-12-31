"""Numerically check the evidence used in intuition.md and visual-research.md (stdlib)."""

from math import cos, isclose, pi, sin, tau


def projection(frequency, test_signal=sin):
    """Raw, unnormalised one-second integral; independent midpoint quadrature."""
    count = 16_384
    total = 0.0
    for i in range(count):
        t = (i + 0.5) / count
        total += sin(tau * 3 * t) * test_signal(tau * frequency * t)
    return total / count


def inverter(profile, stop_ms):
    """Piecewise constant input in V, lengths in ms. RC=10 ms and initial output=0."""
    area = 0.0
    for length_ms, voltage in profile:
        observed_ms = min(stop_ms, length_ms)
        area += observed_ms * voltage
        stop_ms -= observed_ms
        if stop_ms == 0:
            break
    return -area / 10.0


def test_projection():
    # 3.5 Hz is not a positive example of missed cancellation in this window.
    for f, expected in [(3, 0.5), (4, 0), (3.5, 0), (3.25, 24 / (25 * pi))]:
        assert isclose(projection(f), expected, abs_tol=5e-8), f
    assert round(2 * projection(3.2), 4) == 0.7324  # on the real example's 0.1-Hz slider
    assert round(2 * projection(3.25), 5) == 0.61115
    assert abs(projection(3, cos)) < 5e-8  # same input; the orthogonal detector misses it


def test_reverse_measurement():
    a = [(10, 1.0)]
    b = [(5, 2.0), (5, 0.0)]
    assert inverter(a, 10) == inverter(b, 10) == -1.0
    assert (inverter(a, 5), inverter(b, 5)) == (-0.5, -1.0)


if __name__ == '__main__':
    test_projection()
    test_reverse_measurement()
    print('PASS: finite-window projection, normalisation, quadrature null and reverse measurement.')
