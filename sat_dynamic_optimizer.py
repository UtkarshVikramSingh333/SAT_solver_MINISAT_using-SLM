#!/usr/bin/env python3
"""
SLM to SAT Solver Pipeline with Dynamic Heuristic Loading
Uses shared libraries for fast iteration without full recompilation
"""

import os
import sys
import json
import subprocess
import time
from anthropic import Anthropic

# Configuration
MINISAT_DIR = "/Users/cooper/Desktop/minisat2.2"
CORE_DIR = os.path.join(MINISAT_DIR, "core")
PLUGINS_DIR = os.path.join(CORE_DIR, "heuristics", "plugins")
BUILD_DIR = os.path.join(PLUGINS_DIR, "build")

class DynamicHeuristicOptimizer:
    def __init__(self, api_key):
        self.client = Anthropic(api_key=api_key)
        self.iteration = 0
        
    def generate_heuristic_code(self, baseline_performance=None):
        """Ask Claude to generate complete heuristic code."""
        
        prompt = """You are an expert SAT solver optimizer. Generate a COMPLETE C++ heuristic class for MiniSat.

CRITICAL RULES:
1. SolverState only provides: value(Var), isDecision(Var), getActivity(Var), nVars(), nConflicts()
2. DO NOT access: state.decision[], state.polarity[], state.getRandom(), state.irand()
3. Maintain your own internal state (activity arrays, decision vars, random seed, etc.)
4. VarOrderLt struct MUST be defined BEFORE it is used
5. Use simple while loops, avoid goto

Here is a WORKING EXAMPLE to follow:

```cpp
#ifndef Minisat_Generated_h
#define Minisat_Generated_h

#include "core/HeuristicInterface.h"
#include "mtl/Heap.h"
#include "mtl/Vec.h"

namespace Minisat {

class GeneratedHeuristic : public VariableSelectionHeuristic {
private:
    // Internal state
    vec<double> activity;
    vec<char> decision;
    double var_inc;
    double var_decay;
    double random_freq;
    double random_seed;
    
    // Define struct BEFORE using it
    struct VarOrderLt {
        const vec<double>& activity;
        bool operator()(Var x, Var y) const { return activity[x] > activity[y]; }
        VarOrderLt(const vec<double>& act) : activity(act) {}
    };
    
    Heap<VarOrderLt> order_heap;
    
    // Random helpers
    inline double drand() {
        random_seed *= 1389796;
        int q = (int)(random_seed / 2147483647);
        random_seed -= (double)q * 2147483647;
        return random_seed / 2147483647;
    }
    
    inline int irand(int size) {
        return (int)(drand() * size);
    }
    
public:
    GeneratedHeuristic() 
        : var_inc(1.0)
        , var_decay(0.95)
        , random_freq(0.02)
        , random_seed(91648253)
        , order_heap(VarOrderLt(activity))
    {}
    
    Lit pickBranchLit(const SolverState& state) override {
        Var next = var_Undef;
        
        // Random decision
        if (drand() < random_freq && !order_heap.empty()) {
            next = order_heap[irand(order_heap.size())];
            if (state.value(next) == l_Undef && decision[next]) {
                return mkLit(next, false);
            }
        }
        
        // Activity-based decision
        while (next == var_Undef || state.value(next) != l_Undef || !decision[next]) {
            if (order_heap.empty()) {
                next = var_Undef;
                break;
            } else {
                next = order_heap.removeMin();
            }
        }
        
        return next == var_Undef ? lit_Undef : mkLit(next, false);
    }
    
    void onNewVar(Var v, bool sign, bool dvar) override {
        if (activity.size() <= v) {
            activity.growTo(v + 1, 0);
            decision.growTo(v + 1);
        }
        decision[v] = dvar;
        if (!order_heap.inHeap(v) && decision[v]) {
            order_heap.insert(v);
        }
    }
    
    void onVarBump(Var v) override {
        if ((activity[v] += var_inc) > 1e100) {
            for (int i = 0; i < activity.size(); i++) {
                activity[i] *= 1e-100;
            }
            var_inc *= 1e-100;
        }
        if (order_heap.inHeap(v)) {
            order_heap.decrease(v);
        }
    }
    
    void onDecay() override {
        var_inc *= (1 / var_decay);
    }
    
    const char* name() const override { return "Generated"; }
};

}

extern "C" {
    Minisat::VariableSelectionHeuristic* createHeuristic() {
        return new Minisat::GeneratedHeuristic();
    }
}

#endif
```

"""
        
        if baseline_performance:
            prompt += f"""
Previous heuristic performance:
- Runtime: {baseline_performance['runtime']:.3f}s
- Conflicts: {baseline_performance['conflicts']}
- Decisions: {baseline_performance['decisions']}

Generate a DIFFERENT heuristic that might improve on this.
Try varying: decay rates (0.90-0.99), random frequency (0.0-0.1), activity boost strategies.
"""
        else:
            prompt += """
This is the first iteration. Use the example above as a starting point.
You can modify: var_decay (0.90-0.99), random_freq (0.0-0.1).
"""
        
        prompt += """
Output ONLY the complete C++ code.
NO markdown formatting. NO explanations. NO comments except those in the example.
Start with #ifndef and end with #endif.
"""
        
        print("\nAsking Claude to generate heuristic code...")
        
        message = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4000,
            messages=[{
                "role": "user",
                "content": prompt
            }]
        )
        
        code = message.content[0].text
        
        # Clean up any markdown formatting if present
        if "```cpp" in code or "```c++" in code:
            code = code.split("```")[1]
            if code.startswith("cpp\n") or code.startswith("c++\n"):
                code = "\n".join(code.split("\n")[1:])
        elif "```" in code:
            parts = code.split("```")
            if len(parts) >= 2:
                code = parts[1]
        
        code = code.strip()
        
        print(f"\nGenerated {len(code)} characters of code")
        print("First 200 characters:")
        print(code[:200])
        print("...")
        
        return code
    
    def save_and_compile_heuristic(self, code, name="generated"):
        """Save heuristic code and compile it as a shared library."""
        
        # Create plugins directory if needed
        os.makedirs(PLUGINS_DIR, exist_ok=True)
        os.makedirs(BUILD_DIR, exist_ok=True)
        
        # Save the code
        header_path = os.path.join(PLUGINS_DIR, f"{name}.h")
        with open(header_path, 'w') as f:
            f.write(code)
        
        print(f"\nSaved heuristic to: {header_path}")
        
        # Compile as shared library
        so_path = os.path.join(BUILD_DIR, f"{name}.so")
        
        compile_cmd = [
            'g++',
            '-std=c++11',
            '-fPIC',
            '-shared',
            f'-I{MINISAT_DIR}',
            '-O3',
            '-x', 'c++',
            header_path,
            '-o', so_path
        ]
        
        print(f"\nCompiling heuristic plugin...")
        print(f"Command: {' '.join(compile_cmd)}")
        
        try:
            result = subprocess.run(
                compile_cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                print(f"Compilation successful!")
                print(f"Plugin: {so_path}")
                return so_path
            else:
                print(f"Compilation failed!")
                print("STDERR:")
                print(result.stderr)
                return None
                
        except subprocess.TimeoutExpired:
            print("Compilation timed out!")
            return None
        except Exception as e:
            print(f"Compilation error: {e}")
            return None
    
    def create_test_runner(self, plugin_path, cnf_path):
        """Create a simple C++ program that loads the plugin and runs the solver."""
        
        runner_code = f"""
#include "core/Solver.h"
#include "core/HeuristicLoader.h"
#include <iostream>
#include <ctime>

using namespace Minisat;

int main() {{
    // Create solver
    Solver solver;
    
    // Load dynamic heuristic
    HeuristicLoader loader;
    VariableSelectionHeuristic* heuristic = loader.loadVariableSelectionHeuristic("{plugin_path}");
    
    if (!heuristic) {{
        std::cerr << "Failed to load heuristic plugin" << std::endl;
        return 1;
    }}
    
    solver.setVariableSelectionHeuristic(heuristic, false);
    
    // Parse CNF
    gzFile in = gzopen("{cnf_path}", "rb");
    if (in == NULL) {{
        std::cerr << "ERROR! Could not open file: {cnf_path}" << std::endl;
        return 1;
    }}
    
    parse_DIMACS(in, solver);
    gzclose(in);
    
    // Solve
    clock_t start = clock();
    lbool ret = solver.solve();
    clock_t end = clock();
    
    double runtime = double(end - start) / CLOCKS_PER_SEC;
    
    // Output metrics
    std::cout << "RESULT: " << (ret == l_True ? "SAT" : ret == l_False ? "UNSAT" : "UNKNOWN") << std::endl;
    std::cout << "RUNTIME: " << runtime << std::endl;
    std::cout << "CONFLICTS: " << solver.conflicts << std::endl;
    std::cout << "DECISIONS: " << solver.decisions << std::endl;
    std::cout << "PROPAGATIONS: " << solver.propagations << std::endl;
    
    return (ret == l_True ? 10 : ret == l_False ? 20 : 0);
}}
"""
        
        runner_path = os.path.join(MINISAT_DIR, "test_runner.cc")
        with open(runner_path, 'w') as f:
            f.write(runner_code)
        
        # Compile runner
        runner_binary = os.path.join(MINISAT_DIR, "test_runner")
        
        compile_cmd = [
            'g++',
            '-std=c++11',
            f'-I{MINISAT_DIR}',
            runner_path,
            f'{CORE_DIR}/Solver.o',
            f'{CORE_DIR}/HeuristicInterface.o',
            '-lz',
            '-ldl',
            '-o', runner_binary
        ]
        
        print("\nCompiling test runner...")
        result = subprocess.run(compile_cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("Test runner compiled successfully")
            return runner_binary
        else:
            print("Test runner compilation failed:")
            print(result.stderr)
            return None
    
    def run_experiment(self, cnf_path, num_iterations=3):
        """Run the optimization experiment."""
        
        print("="*70)
        print("DYNAMIC HEURISTIC OPTIMIZATION - CODE GENERATION")
        print("="*70)
        
        results = []
        best_runtime = float('inf')
        best_code = None
        best_metrics = None
        
        for iteration in range(num_iterations):
            print(f"\n{'='*70}")
            print(f"ITERATION {iteration + 1}/{num_iterations}")
            print(f"{'='*70}")
            
            # Generate code
            if iteration == 0:
                code = self.generate_heuristic_code()
            else:
                baseline = {
                    'runtime': best_runtime,
                    'conflicts': best_metrics['conflicts'],
                    'decisions': best_metrics['decisions']
                }
                code = self.generate_heuristic_code(baseline_performance=baseline)
            
            if not code:
                print("Failed to generate code, skipping iteration")
                continue
            
            # Compile plugin
            plugin_path = self.save_and_compile_heuristic(code, f"gen_{iteration}")
            
            if not plugin_path:
                print("Compilation failed, skipping iteration")
                continue
            
            # Create and compile test runner
            runner = self.create_test_runner(plugin_path, cnf_path)
            
            if not runner:
                print("Failed to create test runner, skipping iteration")
                continue
            
            # Run solver
            print(f"\nRunning solver with generated heuristic...")
            
            try:
                result = subprocess.run(
                    [runner],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                # Parse output
                output = result.stdout
                metrics = {}
                
                for line in output.split('\n'):
                    if line.startswith('RUNTIME:'):
                        metrics['runtime'] = float(line.split(':')[1].strip())
                    elif line.startswith('CONFLICTS:'):
                        metrics['conflicts'] = int(line.split(':')[1].strip())
                    elif line.startswith('DECISIONS:'):
                        metrics['decisions'] = int(line.split(':')[1].strip())
                    elif line.startswith('PROPAGATIONS:'):
                        metrics['propagations'] = int(line.split(':')[1].strip())
                    elif line.startswith('RESULT:'):
                        metrics['result'] = line.split(':')[1].strip()
                
                print(f"Runtime: {metrics.get('runtime', 0):.3f}s")
                print(f"Conflicts: {metrics.get('conflicts', 0)}")
                print(f"Decisions: {metrics.get('decisions', 0)}")
                print(f"Result: {metrics.get('result', 'UNKNOWN')}")
                
                # Track results
                results.append({
                    'iteration': iteration + 1,
                    'metrics': metrics,
                    'code_length': len(code)
                })
                
                # Track best
                if metrics.get('runtime', float('inf')) < best_runtime:
                    best_runtime = metrics['runtime']
                    best_code = code
                    best_metrics = metrics
                    print(f"\nNEW BEST! Runtime: {best_runtime:.3f}s")
                
            except subprocess.TimeoutExpired:
                print("Solver timed out!")
            except Exception as e:
                print(f"Error running solver: {e}")
        
        # Summary
        print(f"\n{'='*70}")
        print("EXPERIMENT SUMMARY")
        print(f"{'='*70}")
        
        for result in results:
            print(f"\nIteration {result['iteration']}:")
            print(f"  Runtime: {result['metrics'].get('runtime', 0):.3f}s")
            print(f"  Conflicts: {result['metrics'].get('conflicts', 0)}")
            print(f"  Code length: {result['code_length']} chars")
        
        if best_code:
            print(f"\nBEST CONFIGURATION:")
            print(f"  Runtime: {best_runtime:.3f}s")
            print(f"  Conflicts: {best_metrics['conflicts']}")
            print(f"  Decisions: {best_metrics['decisions']}")
            
            # Save best heuristic
            best_path = os.path.join(PLUGINS_DIR, "best_heuristic.h")
            with open(best_path, 'w') as f:
                f.write(best_code)
            print(f"\nBest heuristic saved to: {best_path}")
        
        # Save results
        results_file = os.path.join(MINISAT_DIR, "dynamic_results.json")
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"Results saved to: {results_file}")
        
        return results


def main():
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    
    if not api_key:
        print("Error: ANTHROPIC_API_KEY environment variable not set")
        sys.exit(1)
    
    # Check that test file exists
    cnf_path = os.path.join(MINISAT_DIR, "test2.cnf")
    if not os.path.exists(cnf_path):
        print(f"Error: Test file not found: {cnf_path}")
        sys.exit(1)
    
    optimizer = DynamicHeuristicOptimizer(api_key)
    optimizer.run_experiment(cnf_path, num_iterations=3)


if __name__ == "__main__":
    main()