/***********************************************************************************[VSIDSHeuristic.cc]
****************************************************************************************************/

#include "core/heuristics/VSIDSHeuristic.h"

using namespace Minisat;

//=================================================================================================
// VSIDS Implementation
//=================================================================================================

VSIDSHeuristic::VSIDSHeuristic(double decay, double rnd_freq, double seed)
    : var_inc(1.0)
    , var_decay(decay)
    , random_var_freq(rnd_freq)
    , random_seed(seed)
    , rnd_pol(false)
    , order_heap(VarOrderLt(activity))
{}

void VSIDSHeuristic::onNewVar(Var v, bool sign, bool dvar) {
    // Resize vectors
    if (activity.size() <= v) {
        activity.growTo(v + 1, 0);
        decision.growTo(v + 1);
    }
    
    decision[v] = dvar;
    insertVarOrder(v);
}

Lit VSIDSHeuristic::pickBranchLit(const SolverState& state) {
    Var next = var_Undef;
    
    // Random decision
    if (drand(random_seed) < random_var_freq && !order_heap.empty()) {
        next = order_heap[irand(random_seed, order_heap.size())];
        if (state.value(next) == l_Undef && decision[next]) {
            // This is a random decision - caller should track this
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
    
    // Return literal with polarity (we'll use a separate polarity heuristic)
    // For now, just return positive polarity - polarity heuristic will override
    return next == var_Undef ? lit_Undef : mkLit(next, false);
}

void VSIDSHeuristic::onVarBump(Var v) {
    varBumpActivity(v);
}

void VSIDSHeuristic::onDecay() {
    var_inc *= (1 / var_decay);
}

void VSIDSHeuristic::insertVarOrder(Var x) {
    if (!order_heap.inHeap(x) && decision[x]) {
        order_heap.insert(x);
    }
}

void VSIDSHeuristic::varBumpActivity(Var v) {
    varBumpActivity(v, var_inc);
}

void VSIDSHeuristic::varBumpActivity(Var v, double inc) {
    if ((activity[v] += inc) > 1e100) {
        // Rescale
        for (int i = 0; i < activity.size(); i++) {
            activity[i] *= 1e-100;
        }
        var_inc *= 1e-100;
    }
    
    // Update heap
    if (order_heap.inHeap(v)) {
        order_heap.decrease(v);
    }
}

//=================================================================================================
// Phase Saving Implementation
//=================================================================================================

void PhaseSavingHeuristic::onNewVar(Var v, bool sign) {
    polarity.growTo(v + 1);
    polarity[v] = sign;
}

bool PhaseSavingHeuristic::selectPolarity(Var v, const SolverState& state) {
    if (v >= polarity.size()) {
        return false;  // Default polarity
    }
    return polarity[v];
}

void PhaseSavingHeuristic::onBacktrack(Var v, bool pol) {
    if (phase_saving_mode == 0) {
        return;  // No saving
    }
    
    // For modes 1 and 2, save the polarity
    // Mode 1 vs 2 logic handled by caller based on decision level
    if (v < polarity.size()) {
        polarity[v] = pol;
    }
}