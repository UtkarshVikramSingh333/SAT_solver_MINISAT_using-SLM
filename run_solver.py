#!/usr/bin/env python3
"""
SLM (Ollama) -> SAT Solver Pipeline
Version 7.0: Auto-discovers all heuristic source files.
"""

import os
import sys
import json
import subprocess
import time
import re
import glob

# ================= CONFIGURATION =================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
CORE_DIR = os.path.join(CURRENT_DIR, "core")
UTILS_DIR = os.path.join(CURRENT_DIR, "utils")
HEURISTICS_DIR = os.path.join(CORE_DIR, "heuristics")

if sys.platform == "win32":
    MINISAT_BINARY = os.path.join(CORE_DIR, "minisat.exe")
else:
    MINISAT_BINARY = os.path.join(CORE_DIR, "minisat")
# =================================================

try:
    import ollama
except ImportError:
    print("Error: 'ollama' python library is not installed.")
    sys.exit(1)

class SATHeuristicOptimizer:
    def __init__(self, model_name="llama3.2:1b"):
        self.model_name = model_name
        print(f"Initialized optimizer using Ollama model: {model_name}")

    def generate_heuristic_params(self, baseline_performance=None):
        system_prompt = "You are an expert SAT solver optimizer. Output ONLY valid JSON."
        prompt = "Generate parameters for VSIDS: decay_rate (0.5-0.99), random_freq (0.0-0.3)."
        
        if baseline_performance:
            prompt += f"\nPrevious: Runtime {baseline_performance['runtime']:.3f}s, Conflicts {baseline_performance['conflicts']}. IMPROVE IT."

        print(f"\n[AI] Querying {self.model_name}...")
        try:
            response = ollama.chat(
                model=self.model_name,
                messages=[{'role': 'system', 'content': system_prompt},
                          {'role': 'user', 'content': prompt}],
                format='json', 
                options={'temperature': 0.7}
            )
            params = json.loads(response['message']['content'])
            
            decay = float(params.get('decay_rate', 0.95))
            freq = float(params.get('random_freq', 0.02))
            
            print(f"      Generated -> Decay: {decay} | Random: {freq}")
            return {"decay_rate": decay, "random_freq": freq}
            
        except Exception as e:
            print(f"[!] Ollama Error: {e}. Using defaults.")
            return {"decay_rate": 0.95, "random_freq": 0.02}

    def update_solver_params(self, decay_rate, random_freq):
        """Updates the VSIDS parameters in Solver.cc"""
        solver_path = os.path.join(CORE_DIR, "Solver.cc")
        if not os.path.exists(solver_path):
            print(f"[!] Error: Could not find Solver.cc at {solver_path}")
            return False
        
        try:
            with open(solver_path, 'r') as f: 
                content = f.read()
            
            pattern = r'new VSIDSHeuristic\([^)]+\)'
            replacement = f'new VSIDSHeuristic({decay_rate}, {random_freq}, opt_random_seed)'
            
            if re.search(pattern, content):
                new_content = re.sub(pattern, replacement, content)
                with open(solver_path, 'w') as f: 
                    f.write(new_content)
                return True
            else:
                print("[!] Warning: Could not find VSIDSHeuristic pattern in Solver.cc")
                return True 
        except Exception as e:
            print(f"[!] File Error: {e}")
            return False

    def compile_solver(self):
        print("[Comp] Compiling MiniSat...")
        
        # 1. Base files
        sources = [
            os.path.join(CORE_DIR, "Main.cc"),
            os.path.join(CORE_DIR, "Solver.cc"),
            os.path.join(CORE_DIR, "HeuristicInterface.cc"), # Added Interface
            os.path.join(UTILS_DIR, "Options.cc"),
            os.path.join(UTILS_DIR, "System.cc")
        ]

        # 2. Add all .cc files from core/heuristics/
        if os.path.exists(HEURISTICS_DIR):
            heuristic_sources = glob.glob(os.path.join(HEURISTICS_DIR, "*.cc"))
            sources.extend(heuristic_sources)
        
        # Check if files exist
        for s in sources:
            if not os.path.exists(s):
                print(f"[!] Missing source file: {s}")
                return False

        # Build command (No zlib)
        cmd = ["g++", "-O3", "-DNDEBUG", f"-I{CURRENT_DIR}", "-o", MINISAT_BINARY] + sources

        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                print("       Compilation successful.")
                return True
            else:
                print("[!] Compilation FAILED.")
                print(f"    Error Details: {result.stderr[:1000]}") # Increased error log size
                return False
        except FileNotFoundError:
            print("[!] Error: 'g++' not found. Ensure MinGW is in your PATH.")
            return False

    def run_solver(self, cnf_path):
        if not os.path.exists(MINISAT_BINARY): 
            print("[!] Error: Binary not found.")
            return None
            
        print(f"[Run] Solving {os.path.basename(cnf_path)}...")
        start = time.time()
        try:
            result = subprocess.run([MINISAT_BINARY, cnf_path], capture_output=True, text=True, timeout=30)
            runtime = time.time() - start
            
            conflicts = 0
            for line in result.stdout.split('\n'):
                if 'conflicts' in line.lower() and ':' in line:
                    try: 
                        conflicts = int(line.split(':')[1].split('(')[0].strip())
                    except: 
                        pass
            
            print(f"      Runtime: {runtime:.3f}s | Conflicts: {conflicts}")
            return {'runtime': runtime, 'conflicts': conflicts}
        except subprocess.TimeoutExpired:
            print("      [!] Solver timed out (30s).")
            return None
        except Exception as e:
            print(f"      [!] Run Error: {e}")
            return None

    def run_experiment(self, num_iterations=3):
        cnf_path = os.path.join(CURRENT_DIR, "test4.cnf")
        if not os.path.exists(cnf_path):
            print(f"[!] Error: '{cnf_path}' not found.")
            return

        results = []
        for i in range(num_iterations):
            print(f"\n--- Iteration {i + 1}/{num_iterations} ---")
            
            baseline = results[-1] if results else None
            baseline_data = {
                'runtime': baseline['metrics']['runtime'],
                'conflicts': baseline['metrics']['conflicts']
            } if baseline else None

            params = self.generate_heuristic_params(baseline_data)
            
            if self.update_solver_params(params['decay_rate'], params['random_freq']):
                if self.compile_solver():
                    metrics = self.run_solver(cnf_path)
                    if metrics:
                        results.append({'params': params, 'metrics': metrics})
                else:
                    print("      [Skip] Compilation failed.")
            
        if results:
            print("\n=== Best Result Found ===")
            best = min(results, key=lambda x: x['metrics']['runtime'])
            print(f"Runtime: {best['metrics']['runtime']:.4f}s")
            print(f"Params:  Decay={best['params']['decay_rate']}, Random={best['params']['random_freq']}")
        else:
            print("\n[!] No successful runs completed.")

def main():
    optimizer = SATHeuristicOptimizer(model_name="llama3.2:1b")
    optimizer.run_experiment(num_iterations=3)

if __name__ == "__main__":
    main()