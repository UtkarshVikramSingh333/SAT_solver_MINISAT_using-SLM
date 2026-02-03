#!/usr/bin/env python3
"""
Proof of Concept: SLM → SAT Solver Pipeline
Demonstrates the complete loop from AI-generated heuristics to solver performance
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
HEURISTICS_DIR = os.path.join(CORE_DIR, "heuristics")
MINISAT_BINARY = os.path.join(CORE_DIR, "minisat")

class SATHeuristicOptimizer:
    def __init__(self, api_key):
        self.client = Anthropic(api_key=api_key)
        
    def generate_heuristic_params(self, baseline_performance=None):
        """Ask Claude to generate VSIDS heuristic parameters."""
        
        prompt = """You are an expert SAT solver optimizer. Generate parameters for a VSIDS variable selection heuristic.

The VSIDS heuristic has these parameters:
- decay_rate (0.5 to 0.999): How quickly variable activities decay. Lower = faster decay.
- random_freq (0.0 to 0.3): Frequency of random variable selection to escape local optima.

"""
        
        if baseline_performance:
            prompt += f"""
Previous attempt:
- Parameters: decay={baseline_performance['decay']}, random={baseline_performance['random']}
- Runtime: {baseline_performance['runtime']:.3f}s
- Conflicts: {baseline_performance['conflicts']}

Generate DIFFERENT parameters that might improve performance.
"""
        else:
            prompt += """
This is the first attempt. Generate good starting parameters.
Standard VSIDS uses decay=0.95, random=0.0.
"""
        
        prompt += """
Output ONLY valid JSON in this exact format (no other text):
{
  "decay_rate": 0.95,
  "random_freq": 0.0,
  "reasoning": "Brief explanation of why these parameters might work"
}"""
        
        print("\nGetting heuristic parameters from LM")
        
        message = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1000,
            messages=[{
                "role": "user",
                "content": prompt
            }]
        )
        
        response_text = message.content[0].text
        
        # Parse JSON from response
        try:
            # Try to find JSON in the response
            start = response_text.find('{')
            end = response_text.rfind('}') + 1
            json_str = response_text[start:end]
            params = json.loads(json_str)
            
            print(f"Generated parameters:")
            print(f"   decay_rate: {params['decay_rate']}")
            print(f"   random_freq: {params['random_freq']}")
            print(f"   reasoning: {params['reasoning']}")
            
            return params
        except Exception as e:
            print(f"Error parsing Claude's response: {e}")
            print("Using default parameters instead.")
            return {
                "decay_rate": 0.95,
                "random_freq": 0.0,
                "reasoning": "Default VSIDS parameters"
            }
    
    def update_solver_params(self, decay_rate, random_freq):
        """Update Solver.cc to use new parameters."""
        solver_path = os.path.join(CORE_DIR, "Solver.cc")
        
        # Read the file
        with open(solver_path, 'r') as f:
            content = f.read()
        
        # Find and replace the VSIDSHeuristic constructor call
        # Look for pattern: new VSIDSHeuristic(
        import re
        pattern = r'new VSIDSHeuristic\([^)]+\)'
        replacement = f'new VSIDSHeuristic({decay_rate}, {random_freq}, opt_random_seed)'
        
        new_content = re.sub(pattern, replacement, content)
        
        # Write back
        with open(solver_path, 'w') as f:
            f.write(new_content)
        
        print(f"Updated Solver.cc with decay={decay_rate}, random={random_freq}")
    
    def compile_solver(self):
        """Recompile MiniSat with new parameters."""
        print("\nCompiling MiniSat")
        
        try:
            result = subprocess.run(
                ['make', 'clean'],
                cwd=CORE_DIR,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            result = subprocess.run(
                ['make'],
                cwd=CORE_DIR,
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if result.returncode == 0:
                print("Compilation successful")
                return True
            else:
                print(f"Compilation failed")
                print(result.stderr)
                return False
                
        except subprocess.TimeoutExpired:
            print("Compilation timed out")
            return False
        except Exception as e:
            print(f"Compilation error: {e}")
            return False
    
    def run_solver(self, cnf_path):
        """Run MiniSat on the test instance and collect metrics."""
        print(f"\nRunning MiniSat on {os.path.basename(cnf_path)}")
        
        start_time = time.time()
        
        try:
            result = subprocess.run(
                [MINISAT_BINARY, cnf_path],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            runtime = time.time() - start_time
            
            # Parse output for metrics
            output = result.stdout
            
            # Extract key metrics
            conflicts = 0
            decisions = 0
            propagations = 0
            
            for line in output.split('\n'):
                if 'conflicts' in line.lower():
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if 'conflict' in part.lower() and i > 0:
                            try:
                                conflicts = int(parts[i-1].replace(',', ''))
                            except:
                                pass
                
                if 'decisions' in line.lower():
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if 'decision' in part.lower() and i > 0:
                            try:
                                decisions = int(parts[i-1].replace(',', ''))
                            except:
                                pass
                
                if 'propagations' in line.lower():
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if 'propagation' in part.lower() and i > 0:
                            try:
                                propagations = int(parts[i-1].replace(',', ''))
                            except:
                                pass
            
            # Determine result
            solved = result.returncode in [10, 20]
            satisfiable = result.returncode == 10
            
            metrics = {
                'runtime': runtime,
                'conflicts': conflicts,
                'decisions': decisions,
                'propagations': propagations,
                'solved': solved,
                'satisfiable': satisfiable
            }
            
            print(f"Runtime: {runtime:.3f}s")
            print(f"Conflicts: {conflicts}")
            print(f"Decisions: {decisions}")
            print(f"Propagations: {propagations}")
            print(f"Result: {'SAT' if satisfiable else 'UNSAT' if solved else 'UNKNOWN'}")
            
            return metrics
            
        except subprocess.TimeoutExpired:
            print("Solver timed out!")
            return {
                'runtime': 60.0,
                'conflicts': 0,
                'decisions': 0,
                'propagations': 0,
                'solved': False,
                'satisfiable': False
            }
        except Exception as e:
            print(f"Error running solver: {e}")
            return None
    
    def run_experiment(self, num_iterations=3):
        """Run the complete experiment loop."""
        print("SAT Solver Heuristic Optimization\n")
 
        
        # Create test instance
        cnf_path = os.path.join(MINISAT_DIR, "test4.cnf")
        
        results = []
        best_runtime = float('inf')
        best_params = None
        
        for iteration in range(num_iterations):
            print(f"\nIteration {iteration + 1}/{num_iterations} \n")
            
            # Generate parameters
            if iteration == 0:
                params = self.generate_heuristic_params()
            else:
                # Use previous best as baseline
                baseline = {
                    'decay': best_params['decay_rate'],
                    'random': best_params['random_freq'],
                    'runtime': best_runtime,
                    'conflicts': results[-1]['metrics']['conflicts']
                }
                params = self.generate_heuristic_params(baseline_performance=baseline)
            
            # Update solver
            self.update_solver_params(params['decay_rate'], params['random_freq'])
            
            # Compile
            if not self.compile_solver():
                print("Skipping this iteration due to compilation failure")
                continue
            
            # Run
            metrics = self.run_solver(cnf_path)
            
            if metrics:
                result = {
                    'iteration': iteration + 1,
                    'params': params,
                    'metrics': metrics
                }
                results.append(result)
                
                # Track best
                if metrics['runtime'] < best_runtime:
                    best_runtime = metrics['runtime']
                    best_params = params
        
        # Summary
        print("Results")
        
        for result in results:
            print(f"\nIteration {result['iteration']}:")
            print(f"  decay_rate: {result['params']['decay_rate']}")
            print(f"  random_freq: {result['params']['random_freq']}")
            print(f"  runtime: {result['metrics']['runtime']:.3f}s")
            print(f"  conflicts: {result['metrics']['conflicts']}")
        
        if best_params:
            print(f"\nBest Heuristics:")
            print(f"  decay_rate: {best_params['decay_rate']}")
            print(f"  random_freq: {best_params['random_freq']}")
            print(f"  runtime: {best_runtime:.3f}s")
            print(f"  reasoning: {best_params['reasoning']}")
        
        # Save results
        results_file = os.path.join(CORE_DIR, "experiment_results.json")
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"\nResults saved to: {results_file}")
        
        return results


def main():
    # Get API key
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    
    if not api_key:
        api_key = "ANTHROPIC_API_KEY"
    
    # Run experiment
    optimizer = SATHeuristicOptimizer(api_key)
    optimizer.run_experiment(num_iterations=3)


if __name__ == "__main__":
    main()