/***********************************************************************************[VSIDSHeuristic.h]
****************************************************************************************************/

#ifndef Minisat_VSIDSHeuristic_h
#define Minisat_VSIDSHeuristic_h

#include "../HeuristicInterface.h"
#include "../../mtl/Heap.h"
#include "../../mtl/Vec.h"
#include "utils/Options.h"

namespace Minisat {

//=================================================================================================
// VSIDS Variable Selection Heuristic
//=================================================================================================

class VSIDSHeuristic : public VariableSelectionHeuristic {
private:
    // Activity tracking
    vec<double> activity;
    double var_inc;
    double var_decay;
    
    // Random decision support
    double random_var_freq;
    double random_seed;
    bool rnd_pol;
    
    // Decision variable tracking
    vec<char> decision;
    
    // Priority queue
    struct VarOrderLt {
        const vec<double>& activity;
        bool operator()(Var x, Var y) const { return activity[x] > activity[y]; }
        VarOrderLt(const vec<double>& act) : activity(act) {}
    };
    Heap<VarOrderLt> order_heap;
    
public:
    // Constructor
    VSIDSHeuristic(double decay = 0.95, double rnd_freq = 0.0, double seed = 91648253);
    
    // VariableSelectionHeuristic interface
    Lit pickBranchLit(const SolverState& state) override;
    void onNewVar(Var v, bool sign, bool dvar) override;
    void onVarBump(Var v) override;
    void onDecay() override;
    
    const char* name() const override { return "VSIDS"; }
    
    // Configuration
    void setVarDecay(double decay) { var_decay = decay; }
    void setRandomFreq(double freq) { random_var_freq = freq; }
    void setRandomPol(bool rp) { rnd_pol = rp; }
    
private:
    void insertVarOrder(Var x);
    void varBumpActivity(Var v, double inc);
    void varBumpActivity(Var v);
    
    // Random helpers (from original Solver)
    static inline double drand(double& seed) {
        seed *= 1389796;
        int q = (int)(seed / 2147483647);
        seed -= (double)q * 2147483647;
        return seed / 2147483647;
    }
    
    static inline int irand(double& seed, int size) {
        return (int)(drand(seed) * size);
    }
};

//=================================================================================================
// Phase Saving Polarity Heuristic
//=================================================================================================

class PhaseSavingHeuristic : public PolaritySelectionHeuristic {
private:
    vec<char> polarity;
    int phase_saving_mode;  // 0=none, 1=limited, 2=full
    
public:
    PhaseSavingHeuristic(int mode = 2) : phase_saving_mode(mode) {}
    
    bool selectPolarity(Var v, const SolverState& state) override;
    void onNewVar(Var v, bool sign) override;
    void onBacktrack(Var v, bool polarity) override;
    
    const char* name() const override { return "PhaseSaving"; }
    
    void setMode(int mode) { phase_saving_mode = mode; }
};

}

#endif