/****************************************************************************************[System.h]
Copyright (c) 2003-2010, Niklas Sorensson
**************************************************************************************************/

#ifndef Minisat_System_h
#define Minisat_System_h

#include "mtl/IntTypes.h"

namespace Minisat {

double cpuTime(void); 
double memUsed();            
double memUsedPeak();        

}

#endif