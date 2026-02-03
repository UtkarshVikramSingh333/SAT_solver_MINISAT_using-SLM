#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <time.h>

#include "utils/System.h"
#include "utils/ParseUtils.h"
#include "utils/Options.h"
#include "core/Dimacs.h"
#include "core/Solver.h"

using namespace Minisat;

void printStats(Solver& solver) {
    double cpu_time = cpuTime();
    double mem_used = memUsedPeak();
    printf("restarts              : %" PRIu64"\n", solver.starts);
    printf("conflicts             : %-12" PRIu64"   (%.0f /sec)\n", solver.conflicts, solver.conflicts / cpu_time);
    printf("decisions             : %-12" PRIu64"   (%4.2f %% random) (%.0f /sec)\n", solver.decisions, (float)solver.rnd_decisions * 100 / (float)solver.decisions, solver.decisions / cpu_time);
    printf("propagations          : %-12" PRIu64"   (%.0f /sec)\n", solver.propagations, solver.propagations / cpu_time);
    printf("conflict literals     : %-12" PRIu64"   (%4.2f %% deleted)\n", solver.tot_literals, (solver.max_literals - solver.tot_literals) * 100 / (double)solver.max_literals);
    if (mem_used != 0) printf("Memory used           : %.2f MB\n", mem_used);
    printf("CPU time              : %g s\n", cpu_time);
}

static Solver* solver;
static void SIGINT_exit(int signum) {
    printf("\n*** INTERRUPTED ***\n");
    if (solver->verbosity > 0) { printStats(*solver); }
    _exit(1);
}

int main(int argc, char** argv) {
    try {
        setUsageHelp("USAGE: %s [options] <input-file> <result-output-file>\n");
        IntOption verb("MAIN", "verb", "Verbosity level (0=silent, 1=some, 2=more).", 1, IntRange(0, 2));
        parseOptions(argc, argv, true);

        Solver S;
        double initial_time = cpuTime();
        S.verbosity = verb;
        solver = &S;

        signal(SIGINT, SIGINT_exit);

        if (argc == 1) printf("Reading from standard input...\n");
        
        // --- CRITICAL FIX: USING FILE* INSTEAD OF gzFile ---
        FILE* in = (argc == 1) ? stdin : fopen(argv[1], "rb");
        if (in == NULL) printf("ERROR! Could not open file\n"), exit(1);
        // ---------------------------------------------------

        parse_DIMACS(in, S);
        if (argc != 1) fclose(in);

        FILE* res = (argc >= 3) ? fopen(argv[2], "wb") : NULL;

        if (!S.simplify()) {
            if (res != NULL) fprintf(res, "UNSAT\n"), fclose(res);
            printf("UNSATISFIABLE\n"); exit(20);
        }

        vec<Lit> dummy;
        lbool ret = S.solveLimited(dummy);
        if (S.verbosity > 0) printStats(S);
        printf(ret == l_True ? "SATISFIABLE\n" : ret == l_False ? "UNSATISFIABLE\n" : "INDETERMINATE\n");

        if (res != NULL) {
            if (ret == l_True) fprintf(res, "SAT\n");
            else if (ret == l_False) fprintf(res, "UNSAT\n");
            fclose(res);
        }
        return (ret == l_True ? 10 : ret == l_False ? 20 : 0);
    } catch (OutOfMemoryException&) {
        printf("INDETERMINATE (OM)\n"); exit(0);
    }
}