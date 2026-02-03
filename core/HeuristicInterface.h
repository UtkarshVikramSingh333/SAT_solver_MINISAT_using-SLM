
#ifndef Minisat_HeuristicInterface_h
#define Minisat_HeuristicInterface_h

#include "SolverTypes.h"
#include "mtl/Vec.h"

namespace Minisat {

// Forward declarations
class Solver;
class Clause;

//=================================================================================================
// SolverState - Read-only view of solver internals for heuristics
//=================================================================================================

class SolverState {
    private:
        const Solver& solver;

    public:
        SolverState(const Solver& s) : solver(s) {}
        
        // Basic state queries
        int nVars() const;
        int nClauses() const;
        int nLearnts() const;
        uint64_t nConflicts() const;
        uint64_t nDecisions() const;
        int decisionLevel() const;
        
        // Variable state queries
        lbool value(Var x) const;
        lbool value(Lit p) const;
        int level(Var x) const;
        bool isDecision(Var x) const;
        
        // Activity queries (for VSIDS-like heuristics)
        double getActivity(Var x) const;
        
        // Polarity queries
        bool getPolarity(Var x) const;
        
        // Clause queries
        int clauseSize(CRef cr) const;
        double clauseActivity(CRef cr) const;
        
        // Statistics
        uint64_t getPropagations() const;
        uint64_t getRndDecisions() const;
    };

    //=================================================================================================
    // Variable Selection Heuristic Interface
    //=================================================================================================

    class VariableSelectionHeuristic {
    public:
        virtual ~VariableSelectionHeuristic() {}
        
        // Core interface - must be implemented
        virtual Lit pickBranchLit(const SolverState& state) = 0;
        
        // Callbacks - heuristic can respond to solver events
        virtual void onNewVar(Var v, bool sign, bool dvar) {}
        virtual void onConflict(const vec<Lit>& conflict) {}
        virtual void onVarBump(Var v) {}
        virtual void onDecay() {}
        virtual void onRestart() {}
        
        // Optional: Get name for debugging/logging
        virtual const char* name() const { return "UnnamedHeuristic"; }
    };

    //=================================================================================================
    // Polarity Selection Heuristic Interface
    //=================================================================================================

    class PolaritySelectionHeuristic {
    public:
        virtual ~PolaritySelectionHeuristic() {}
        
        // Core interface
        virtual bool selectPolarity(Var v, const SolverState& state) = 0;
        
        // Callbacks
        virtual void onNewVar(Var v, bool sign) {}
        virtual void onBacktrack(Var v, bool polarity) {}
        
        virtual const char* name() const { return "UnnamedPolarity"; }
    };

    class RestartHeuristic {
    public:
        virtual ~RestartHeuristic() {}
        
        virtual bool shouldRestart(const SolverState& state, int conflicts_since_last) = 0;
        virtual void onRestart() {}
        
        virtual const char* name() const { return "UnnamedRestart"; }
    };

    //=================================================================================================
    // ClauseDeletionHeuristic - Interface for clause deletion strategies
    //=================================================================================================

    class ClauseDeletionHeuristic {
    public:
        virtual ~ClauseDeletionHeuristic() {}
        
        virtual bool shouldDelete(CRef cr, const SolverState& state) = 0;
        virtual void prepareForDeletion(const SolverState& state) {}
        
        virtual const char* name() const { return "UnnamedDeletion"; }
    };


}

#endif