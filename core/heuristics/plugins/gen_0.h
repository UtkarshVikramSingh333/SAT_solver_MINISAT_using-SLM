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
        , var_decay(0.92)
        , random_freq(0.05)
        , random_seed(98437251)
        , order_heap(VarOrderLt(activity))
    {}
    
    Lit pickBranchLit(const SolverState& state) override {
        Var next = var_Undef;
        
        // Random decision
        if (drand() < random_freq && !order_heap.empty()) {
            next = order_heap[irand(order_heap.size())];
            if (state.value(next) == l_Undef && decision[next]) {
                return mkLit(next, drand() < 0.5);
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
        
        return next == var_Undef ? lit_Undef : mkLit(next, drand() < 0.45);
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