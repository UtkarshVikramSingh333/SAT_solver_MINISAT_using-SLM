/***********************************************************************************[PluginHeuristic.h]
Template for creating dynamically loadable heuristics
Copy this file and modify the implementation to create new heuristics
****************************************************************************************************/

#ifndef Minisat_PluginHeuristic_h
#define Minisat_PluginHeuristic_h

#include "../HeuristicInterface.h"
#include "../mtl/Heap.h"
#include "../mtl/Vec.h"

namespace Minisat {

// Your custom heuristic class
class PluginHeuristic : public VariableSelectionHeuristic {
private:
    // CUSTOMIZABLE: Add your member variables here
    vec<double> activity;
    double var_inc;
    double decay_rate;
    double random_freq;
    double random_seed;
    vec<char> decision;
    
    struct VarOrderLt {
        const vec<double>& activity;
        bool operator()(Var x, Var y) const { return activity[x] > activity[y]; }
        VarOrderLt(const vec<double>& act) : activity(act) {}
    };
    Heap<VarOrderLt> order_heap;
    
    // Random number generation
    static inline double drand(double& seed) {
        seed *= 1389796;
        int q = (int)(seed / 2147483647);
        seed -= (double)q * 2147483647;
        return seed / 2147483647;
    }
    
    static inline int irand(double& seed, int size) {
        return (int)(drand(seed) * size);
    }
    
public:
    // CUSTOMIZABLE: Constructor with your parameters
    PluginHeuristic(double decay = 0.95, double rnd_freq = 0.0, double seed = 91648253)
        : var_inc(1.0)
        , decay_rate(decay)
        , random_freq(rnd_freq)
        , random_seed(seed)
        , order_heap(VarOrderLt(activity))
    {}
    
    // CUSTOMIZABLE: Your variable selection logic
    Lit pickBranchLit(const SolverState& state) override {
        Var next = var_Undef;
        
        // Random decision
        if (drand(random_seed) < random_freq && !order_heap.empty()) {
            next = order_heap[irand(random_seed, order_heap.size())];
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
        var_inc *= (1 / decay_rate);
    }
    
    const char* name() const override { return "PluginHeuristic"; }
};

}

// REQUIRED: Export function to create the heuristic
extern "C" {
    Minisat::VariableSelectionHeuristic* createHeuristic() {
        return new Minisat::PluginHeuristic();
    }
}

#endif