# Future Work: Adaptive Heuristic Portfolio for MiniSat

This project currently explores two steps:

1. `sat-slm-poc.py` tunes MiniSat heuristic parameters with LM-generated JSON.
2. `sat_dynamic_optimizer.py` goes one level deeper by generating complete C++ heuristic code.

The next logical step is to make the solver adapt to the CNF instance itself instead of using one fixed configuration at a time. A strong future-work direction is an **instance-aware heuristic portfolio**:

- group CNF instances by family or structural features,
- track which heuristic parameters work best for each family,
- use a lightweight online learner, such as an epsilon-greedy or UCB bandit, to pick the next heuristic,
- feed runtime, conflicts, and decisions back into the selector after each solve.

Why this is a good next step:

- it reduces wasted compile/run cycles,
- it makes the system more robust across different benchmark types,
- it turns the current proof-of-concept into an adaptive solver loop.

## Prototype Code

The file `future_work_adaptive_portfolio_demo.py` is a small runnable prototype that shows the idea.

It keeps three candidate heuristic settings:

- `baseline_vsids`
- `slm_explore`
- `slm_stable`

Then it updates per-family statistics and recommends the next configuration for each instance family.

## Example Output

Running the prototype prints output like this:

```text
Adaptive Heuristic Portfolio Demo
--------------------------------
Next recommendation for crafted        : slm_stable (decay=0.97, random=0.01)
Next recommendation for industrial     : slm_explore (decay=0.93, random=0.04)
Next recommendation for random         : slm_stable (decay=0.97, random=0.01)
Next recommendation for unknown_family : baseline_vsids (decay=0.95, random=0.00)

Family summaries
- crafted
  baseline_vsids   pulls=1 avg_score=1.3900
  slm_explore      pulls=1 avg_score=1.0000
  slm_stable       pulls=1 avg_score=0.8650
- industrial
  baseline_vsids   pulls=1 avg_score=0.8000
  slm_explore      pulls=0 avg_score=inf
  slm_stable       pulls=1 avg_score=0.6740
- random
  baseline_vsids   pulls=1 avg_score=1.1525
  slm_explore      pulls=1 avg_score=1.2300
  slm_stable       pulls=1 avg_score=0.9600

Future-work note
1. Replace the synthetic family labels with real CNF features.
2. Feed MiniSat runtime/conflict logs back into the selector after each run.
3. Use the learned policy to choose the next heuristic before recompiling.
```

## Short Version For The Paper

> Future work will extend the current LM-guided heuristic tuning into an instance-aware portfolio optimizer. Instead of selecting a single parameter set for all cases, the solver will learn which heuristic works best for each CNF family using feedback from runtime and conflict statistics. This should improve robustness, reduce repeated recompilation, and make the solver adapt online to different benchmark classes.
