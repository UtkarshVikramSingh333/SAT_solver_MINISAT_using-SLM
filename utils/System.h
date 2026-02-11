#ifndef Minisat_System_h
#define Minisat_System_h

#include "mtl/IntTypes.h"

namespace Minisat {
    // Declarations only - no "static inline" and no "{ ... }" bodies
    double cpuTime(void); 
    double memUsed();            
    double memUsedPeak();        
}

#endif