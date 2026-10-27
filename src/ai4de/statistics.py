"""Small, independently testable statistical rules for controlled audits."""

import math


def bh_adjust(pvalues):
    values = list(pvalues)
    if any(type(p) not in (int, float) or not math.isfinite(p) or not 0 <= p <= 1 for p in values):
        raise ValueError('BH requires finite p values in [0, 1]')
    order = sorted(range(len(values)), key=values.__getitem__)
    output = [0.0] * len(values)
    previous = 1.0
    for position in range(len(order) - 1, -1, -1):
        index = order[position]
        previous = min(previous, len(values) * values[index] / (position + 1))
        output[index] = previous
    return output


def bh_bounds(observed_pvalues, total_count):
    """Sharp bounds: complete unknown p values with all zero or all one.

    BH is monotone in every p value. The bounds concern the supplied rows;
    they do not assume the unavailable genes are null or nonsignificant.
    """
    values = list(observed_pvalues)
    bh_adjust(values)  # validate before calculating
    if type(total_count) is not int or total_count < len(values):
        raise ValueError('Full family size must be at least the observed size')
    unknown = total_count - len(values)
    order = sorted(range(len(values)), key=values.__getitem__)
    lower, upper = [0.0] * len(values), [0.0] * len(values)
    lo, hi = 1.0, 1.0
    for position in range(len(order) - 1, -1, -1):
        index = order[position]
        lo = min(lo, total_count * values[index] / (position + 1 + unknown))
        hi = min(hi, total_count * values[index] / (position + 1))
        lower[index], upper[index] = lo, hi
    return list(zip(lower, upper))


def evidence_decision(effect, q, alpha=0.05, min_effect=1.0):
    if q is not None and q >= alpha:
        return 'not_supported'
    if effect is not None and abs(effect) < min_effect:
        return 'not_supported'
    if q is None or effect is None:
        return 'undetermined'
    return 'up' if effect > 0 else 'down'


def bounded_decision(effect, bounds, alpha=0.05, min_effect=1.0):
    low, high = bounds
    if low >= alpha or (effect is not None and abs(effect) < min_effect):
        return 'not_supported'
    if high < alpha and effect is not None:
        return 'up' if effect > 0 else 'down'
    return 'undetermined'
