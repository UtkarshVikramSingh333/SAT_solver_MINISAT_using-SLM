/***************************************************************************************[System.cc]
Copyright (c) 2003-2010, Niklas Sorensson
**************************************************************************************************/

#include "utils/System.h"
#include <time.h>

#if defined(__linux__)
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#endif

using namespace Minisat;

// Standard implementation for all platforms in this PoC
double Minisat::cpuTime(void) {
    return (double)clock() / CLOCKS_PER_SEC; 
}

#if defined(__linux__)
static inline int memReadStat(int field) {
    char name[256];
    pid_t pid = getpid();
    int value;
    sprintf(name, "/proc/%d/statm", pid);
    FILE* in = fopen(name, "rb");
    if (in == NULL) return 0;
    for (; field >= 0; field--)
        if (fscanf(in, "%d", &value) != 1) return 0;
    fclose(in);
    return value;
}

double Minisat::memUsed() { return (double)memReadStat(0) * (double)sysconf(_SC_PAGESIZE) / (1024*1024); }
double Minisat::memUsedPeak() { return memUsed(); }

#else
// Windows/Other Fallback
double Minisat::memUsed() { return 0; }
double Minisat::memUsedPeak() { return 0; }
#endif