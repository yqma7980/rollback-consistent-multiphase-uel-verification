"""Independent small-strain tensor J2 reference; MPa and engineering strains.

Order: [11, 22, 33, 12, 13, 23]. Strain shears are twice tensor shears;
stress shears are physical stresses. No parent implementation is imported.
"""

import math

import numpy as np


__all__ = ["update", "constrained_axial_monotonic"]

_EPS = np.finfo(float).eps
_ROOT_REL_TOL = 32.0 * _EPS
_ROOT_MAX_ITER = 128


def _material(E, nu, sy, H):
    E, nu, sy, H = map(float, (E, nu, sy, H))
    if not all(math.isfinite(x) for x in (E, nu, sy, H)):
        raise ValueError("Material parameters must be finite.")
    if E <= 0.0 or not -1.0 < nu < 0.5 or sy < 0.0 or H < 0.0:
        raise ValueError("Require E > 0, -1 < nu < 0.5, sy >= 0, H >= 0.")
    G = E / (2.0 * (1.0 + nu))
    K = E / (3.0 * (1.0 - 2.0 * nu))
    if not all(math.isfinite(x) and x > 0.0 for x in (G, K)):
        raise ValueError("Elastic moduli are not representable in float64.")
    return G, K, sy, H


def _strain_tensor(vector, name):
    values = np.array(vector, dtype=float, copy=True)
    if values.shape != (6,) or not np.isfinite(values).all():
        raise ValueError(f"{name} must be a finite vector of shape (6,).")
    a, b, c, d, e, f = values
    return np.array([[a, 0.5 * d, 0.5 * e],
                     [0.5 * d, b, 0.5 * f],
                     [0.5 * e, 0.5 * f, c]])


def _deviator(tensor):
    return tensor - (float(np.trace(tensor)) / 3.0) * np.eye(3)


def _stress(elastic, G, K):
    return K * float(np.trace(elastic)) * np.eye(3) + 2.0 * G * _deviator(elastic)


def _equivalent(deviator):
    # Full 3x3 contraction counts the two symmetric off-diagonal entries.
    return math.sqrt(1.5 * float(np.sum(deviator * deviator)))


def _bisect_increment(q_trial, alpha, G, sy, H):
    """Solve q_trial - 3 G d - sy - H(alpha + d) = 0, not its quotient."""
    def residual(increment):
        return q_trial - 3.0 * G * increment - (sy + H * (alpha + increment))

    lower = 0.0
    upper = q_trial / (3.0 * G)
    f_lower = residual(lower)
    f_upper = residual(upper)
    scale = max(1.0, q_trial, sy + H * alpha)
    tolerance = _ROOT_REL_TOL * scale
    if not all(math.isfinite(x) for x in (upper, f_lower, f_upper)):
        raise ValueError("Return-map bracket is not finite.")
    # A one-ulp enlargement handles roundoff at the zero-radius endpoint.
    if f_upper > 0.0:
        upper = math.nextafter(upper, math.inf)
        f_upper = residual(upper)
    if not (f_lower > 0.0 and f_upper <= 0.0):
        raise RuntimeError("Plastic return root is not bracketed.")

    for _ in range(_ROOT_MAX_ITER):
        if abs(f_upper) <= tolerance:
            return upper
        midpoint = lower + 0.5 * (upper - lower)
        if midpoint == lower or midpoint == upper:
            raise RuntimeError("Bisection stagnated before residual tolerance.")
        f_midpoint = residual(midpoint)
        if f_midpoint > 0.0:
            lower = midpoint
        else:
            upper, f_upper = midpoint, f_midpoint
    raise RuntimeError("Bisection exceeded its fixed iteration limit.")


def update(strain_engineering6, plastic_engineering6, alpha,
           E=210000, nu=.3, sy=250, H=2000):
    """Return stress and candidate state at an absolute total strain.

    Inputs are total strain, COMMITTED plastic strain, and accumulated equivalent
    plastic strain. Inputs are never mutated; the caller decides whether to
    commit the returned candidate. Returns plain lists/floats, without a tangent.
    ``yield_residual`` is signed q - (sy + H * alpha), including elastic states.
    """
    G, K, sy, H = _material(E, nu, sy, H)
    total = _strain_tensor(strain_engineering6, "strain_engineering6")
    plastic = _strain_tensor(plastic_engineering6, "plastic_engineering6")
    alpha = float(alpha)
    if not math.isfinite(alpha) or alpha < 0.0:
        raise ValueError("alpha must be finite and nonnegative.")
    if abs(float(np.trace(plastic))) > 1e-12 * max(1.0, float(np.linalg.norm(plastic))):
        raise ValueError("Committed plastic strain must be isochoric.")

    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            trial = _stress(total - plastic, G, K)
            trial_deviator = _deviator(trial)
            q_trial = _equivalent(trial_deviator)
            radius = sy + H * alpha
            if not math.isfinite(radius):
                raise ValueError("Yield radius is not finite.")
            if q_trial > radius:
                increment = _bisect_increment(q_trial, alpha, G, sy, H)
                flow_direction = (1.5 / q_trial) * trial_deviator
                plastic = plastic + increment * flow_direction
                alpha += increment
            stress = _stress(total - plastic, G, K)
            residual = _equivalent(_deviator(stress)) - (sy + H * alpha)
    except (FloatingPointError, OverflowError) as exc:
        raise ValueError("Input magnitude exceeds stable float64 arithmetic.") from exc

    result = {
        "stress": [float(stress[0, 0]), float(stress[1, 1]), float(stress[2, 2]),
                   float(stress[0, 1]), float(stress[0, 2]), float(stress[1, 2])],
        "plastic": [float(plastic[0, 0]), float(plastic[1, 1]), float(plastic[2, 2]),
                    float(2.0 * plastic[0, 1]), float(2.0 * plastic[0, 2]),
                    float(2.0 * plastic[1, 2])],
        "alpha": float(alpha),
        "yield_residual": float(residual),
    }
    if not all(math.isfinite(x) for x in (*result["stress"], *result["plastic"],
                                         result["alpha"], result["yield_residual"])):
        raise ValueError("Result is not finite.")
    return result


def constrained_axial_monotonic(strain_axial, E=210000, nu=.3, sy=250, H=2000):
    """Virgin monotonic path: eps11=e, all other TOTAL strains zero.

    Accepts either loading sign, approached monotonically from zero. This is
    uniaxial STRAIN, not uniaxial stress, and cannot be used after a reversal.
    Closed form uses scalar arithmetic and never calls update or its bisection.
    """
    G, K, sy, H = _material(E, nu, sy, H)
    strain_axial = float(strain_axial)
    if not math.isfinite(strain_axial):
        raise ValueError("strain_axial must be finite.")
    sign = 1.0 if strain_axial >= 0.0 else -1.0
    alpha = max(0.0, (2.0 * G * abs(strain_axial) - sy) / (3.0 * G + H))
    axial_plastic = sign * alpha
    q_signed = 2.0 * G * strain_axial - 3.0 * G * axial_plastic
    pressure = K * strain_axial
    result = {
        "stress": [pressure + (2.0 / 3.0) * q_signed,
                   pressure - q_signed / 3.0, pressure - q_signed / 3.0,
                   0.0, 0.0, 0.0],
        "plastic": [axial_plastic, -0.5 * axial_plastic, -0.5 * axial_plastic,
                    0.0, 0.0, 0.0],
        "alpha": float(alpha),
        "yield_residual": float(abs(q_signed) - (sy + H * alpha)),
    }
    if not all(math.isfinite(x) for x in (*result["stress"], *result["plastic"],
                                         result["alpha"], result["yield_residual"])):
        raise ValueError("Closed-form result is not finite.")
    return result
