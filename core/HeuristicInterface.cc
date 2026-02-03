/*****************************************************************************[HeuristicInterface.cc]
****************************************************************************************************/

#include "HeuristicInterface.h"
#include "Solver.h"

using namespace Minisat;

int SolverState::nVars() const { 
    return solver.nVars(); 
}

int SolverState::nClauses() const { 
    return solver.nClauses(); 
}

int SolverState::nLearnts() const { 
    return solver.nLearnts(); 
}

uint64_t SolverState::nConflicts() const { 
    return solver.conflicts; 
}

uint64_t SolverState::nDecisions() const { 
    return solver.decisions; 
}

int SolverState::decisionLevel() const { 
    return const_cast<Solver*>(&solver)->decisionLevel(); 
}

lbool SolverState::value(Var x) const { 
    return solver.value(x); 
}

lbool SolverState::value(Lit p) const { 
    return solver.value(p); 
}

int SolverState::level(Var x) const { 
    return const_cast<Solver*>(&solver)->level(x); 
}

bool SolverState::isDecision(Var x) const { 
    return solver.decision[x]; 
}

double SolverState::getActivity(Var x) const { 
    return solver.activity[x]; 
}

bool SolverState::getPolarity(Var x) const { 
    return solver.polarity[x]; 
}

uint64_t SolverState::getPropagations() const {
    return solver.propagations;
}

uint64_t SolverState::getRndDecisions() const {
    return solver.rnd_decisions;
}