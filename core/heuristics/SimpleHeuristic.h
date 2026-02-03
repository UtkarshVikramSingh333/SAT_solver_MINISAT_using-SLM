/********************************************************************************[SimpleHeuristic.h]
****************************************************************************************************/

#ifndef Minisat_SimpleHeuristic_h
#define Minisat_SimpleHeuristic_h

#include "../HeuristicInterface.h"

namespace Minisat {

// A simple heuristic that just picks the lowest-numbered unassigned variable
class SimpleSequentialHeuristic : public VariableSelectionHeuristic {
private:
    int num_vars;
    
public:
    SimpleSequentialHeuristic() : num_vars(0) {}
    
    Lit pickBranchLit(const SolverState& state) override {
        // Find first unassigned variable
        for (Var v = 0; v < num_vars; v++) {
            if (state.value(v) == l_Undef && state.isDecision(v)) {
                return mkLit(v, false);  // Always choose positive polarity
            }
        }
        return lit_Undef;  // All assigned
    }
    
    void onNewVar(Var v, bool sign, bool dvar) override {
        if (v >= num_vars) {
            num_vars = v + 1;
        }
    }
    
    const char* name() const override { return "Sequential"; }
};

}

#endif