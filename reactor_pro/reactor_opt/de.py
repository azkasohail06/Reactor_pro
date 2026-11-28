"""Differential Evolution (DE/rand/1/bin), written from scratch. Maximizes."""
import numpy as np


def differential_evolution(objective, bounds, pop_size=40, F=0.7, CR=0.9,
                           generations=80, rng=None):
    """objective takes an (n, d) array and returns n scores.
    Returns (best_x, best_score, history_of_best_scores)."""
    rng = rng or np.random.default_rng()
    low, high = np.asarray(bounds, dtype=float).T
    d = len(low)
    pop = rng.uniform(low, high, size=(pop_size, d))          # POPULATION
    fit = objective(pop)
    history = [fit.max()]

    for _ in range(generations):
        # pick three distinct partners, none equal to the target
        idx = np.array([rng.choice(pop_size - 1, 3, replace=False)
                        for _ in range(pop_size)])
        idx += idx >= np.arange(pop_size)[:, None]
        a, b, c = pop[idx[:, 0]], pop[idx[:, 1]], pop[idx[:, 2]]

        mutant = np.clip(a + F * (b - c), low, high)          # MUTATION

        cross = rng.random((pop_size, d)) < CR                # CROSSOVER
        cross[np.arange(pop_size), rng.integers(d, size=pop_size)] = True
        trial = np.where(cross, mutant, pop)

        trial_fit = objective(trial)
        better = trial_fit >= fit                             # SELECTION
        pop[better], fit[better] = trial[better], trial_fit[better]
        history.append(fit.max())

    best = int(np.argmax(fit))
    return pop[best], float(fit[best]), np.array(history)
