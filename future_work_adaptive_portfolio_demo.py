#!/usr/bin/env python3
"""
Future-work prototype for the SAT + SLM project.

This demo shows how we could move from single-configuration tuning to an
adaptive heuristic portfolio that learns which MiniSat parameter set works best
for each instance family.
"""

from dataclasses import dataclass
from math import sqrt
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class HeuristicConfig:
    name: str
    decay_rate: float
    random_freq: float


@dataclass
class ArmStats:
    pulls: int = 0
    total_score: float = 0.0

    @property
    def average_score(self) -> float:
        return self.total_score / self.pulls if self.pulls else float("inf")


class AdaptiveHeuristicPortfolio:
    def __init__(self, configs: List[HeuristicConfig], exploration: float = 0.75):
        self.configs = configs
        self.exploration = exploration
        self.family_stats: Dict[str, Dict[str, ArmStats]] = {}

    def score(self, runtime: float, conflicts: int) -> float:
        # Lower is better. Conflicts are weighted lightly so runtime stays primary.
        return runtime + conflicts * 0.0005

    def select(self, family: str) -> HeuristicConfig:
        family_map = self.family_stats.setdefault(
            family, {cfg.name: ArmStats() for cfg in self.configs}
        )

        # Explore unseen configurations first.
        for cfg in self.configs:
            if family_map[cfg.name].pulls == 0:
                return cfg

        total_pulls = sum(stats.pulls for stats in family_map.values())
        best_cfg = self.configs[0]
        best_ucb = float("inf")

        for cfg in self.configs:
            stats = family_map[cfg.name]
            exploration_term = self.exploration * sqrt(
                (2.0 * (total_pulls ** 0.5)) / stats.pulls
            )
            ucb = stats.average_score - exploration_term
            if ucb < best_ucb:
                best_ucb = ucb
                best_cfg = cfg

        return best_cfg

    def observe(self, family: str, config: HeuristicConfig, runtime: float, conflicts: int):
        family_map = self.family_stats.setdefault(
            family, {cfg.name: ArmStats() for cfg in self.configs}
        )
        stats = family_map[config.name]
        stats.pulls += 1
        stats.total_score += self.score(runtime, conflicts)

    def summarize_family(self, family: str) -> List[Tuple[str, int, float]]:
        family_map = self.family_stats.get(family, {})
        summary = []
        for cfg in self.configs:
            stats = family_map.get(cfg.name, ArmStats())
            summary.append((cfg.name, stats.pulls, round(stats.average_score, 4)))
        return summary


def main():
    configs = [
        HeuristicConfig("baseline_vsids", 0.95, 0.00),
        HeuristicConfig("slm_explore", 0.93, 0.04),
        HeuristicConfig("slm_stable", 0.97, 0.01),
    ]

    portfolio = AdaptiveHeuristicPortfolio(configs)

    # Tiny synthetic benchmark history to show how the selector adapts.
    benchmark_runs = [
        ("crafted", "baseline_vsids", 1.28, 220),
        ("crafted", "slm_explore", 0.91, 180),
        ("industrial", "baseline_vsids", 0.74, 120),
        ("industrial", "slm_stable", 0.62, 108),
        ("random", "baseline_vsids", 1.05, 205),
        ("random", "slm_explore", 1.11, 240),
        ("random", "slm_stable", 0.88, 160),
        ("crafted", "slm_stable", 0.79, 150),
    ]

    print("Adaptive Heuristic Portfolio Demo")
    print("--------------------------------")

    for family, config_name, runtime, conflicts in benchmark_runs:
        config = next(cfg for cfg in configs if cfg.name == config_name)
        portfolio.observe(family, config, runtime, conflicts)

    for family in ["crafted", "industrial", "random", "unknown_family"]:
        chosen = portfolio.select(family)
        print(
            f"Next recommendation for {family:15s}: {chosen.name} "
            f"(decay={chosen.decay_rate:.2f}, random={chosen.random_freq:.2f})"
        )

    print("\nFamily summaries")
    for family in ["crafted", "industrial", "random"]:
        print(f"- {family}")
        for name, pulls, avg_score in portfolio.summarize_family(family):
            print(f"  {name:16s} pulls={pulls} avg_score={avg_score:.4f}")

    print("\nFuture-work note")
    print("1. Replace the synthetic family labels with real CNF features.")
    print("2. Feed MiniSat runtime/conflict logs back into the selector after each run.")
    print("3. Use the learned policy to choose the next heuristic before recompiling.")


if __name__ == "__main__":
    main()
