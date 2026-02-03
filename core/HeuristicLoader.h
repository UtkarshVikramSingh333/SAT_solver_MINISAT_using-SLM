/****************************************************************************************[HeuristicLoader.h]
Dynamic heuristic loading system for MiniSat
Allows loading heuristics from shared libraries at runtime
**************************************************************************************************/

#ifndef Minisat_HeuristicLoader_h
#define Minisat_HeuristicLoader_h

#include <dlfcn.h>
#include <string>
#include "HeuristicInterface.h"

namespace Minisat {

class HeuristicLoader {
private:
    void* lib_handle;
    
public:
    HeuristicLoader() : lib_handle(nullptr) {}
    
    ~HeuristicLoader() {
        if (lib_handle) {
            dlclose(lib_handle);
        }
    }
    
    // Load a variable selection heuristic from a shared library
    VariableSelectionHeuristic* loadVariableSelectionHeuristic(const std::string& lib_path) {
        // Close previous library if loaded
        if (lib_handle) {
            dlclose(lib_handle);
            lib_handle = nullptr;
        }
        
        // Load the shared library
        lib_handle = dlopen(lib_path.c_str(), RTLD_LAZY);
        if (!lib_handle) {
            fprintf(stderr, "Error loading library %s: %s\n", lib_path.c_str(), dlerror());
            return nullptr;
        }
        
        // Clear any existing error
        dlerror();
        
        // Look for the factory function
        typedef VariableSelectionHeuristic* (*CreateHeuristicFunc)();
        CreateHeuristicFunc create_func = (CreateHeuristicFunc)dlsym(lib_handle, "createHeuristic");
        
        const char* error = dlerror();
        if (error) {
            fprintf(stderr, "Error finding createHeuristic function: %s\n", error);
            dlclose(lib_handle);
            lib_handle = nullptr;
            return nullptr;
        }
        
        // Create the heuristic instance
        return create_func();
    }
    
    // Load a polarity selection heuristic from a shared library
    PolaritySelectionHeuristic* loadPolaritySelectionHeuristic(const std::string& lib_path) {
        if (lib_handle) {
            dlclose(lib_handle);
            lib_handle = nullptr;
        }
        
        lib_handle = dlopen(lib_path.c_str(), RTLD_LAZY);
        if (!lib_handle) {
            fprintf(stderr, "Error loading library %s: %s\n", lib_path.c_str(), dlerror());
            return nullptr;
        }
        
        dlerror();
        
        typedef PolaritySelectionHeuristic* (*CreatePolarityFunc)();
        CreatePolarityFunc create_func = (CreatePolarityFunc)dlsym(lib_handle, "createPolarityHeuristic");
        
        const char* error = dlerror();
        if (error) {
            fprintf(stderr, "Error finding createPolarityHeuristic function: %s\n", error);
            dlclose(lib_handle);
            lib_handle = nullptr;
            return nullptr;
        }
        
        return create_func();
    }
};

}

#endif