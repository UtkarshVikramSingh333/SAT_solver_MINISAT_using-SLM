# Makefile for building MiniSat heuristic plugins
# Place this in core/heuristics/plugins/

CXX = g++
CXXFLAGS = -std=c++11 -fPIC -I../../.. -Wall -O3
LDFLAGS = -shared

# Directory structure
PLUGIN_DIR = .
BUILD_DIR = build

# Create build directory
$(shell mkdir -p $(BUILD_DIR))

# Default target: build all plugins
all: $(BUILD_DIR)/plugin_heuristic.so

# Rule to build a plugin from a .h file
$(BUILD_DIR)/%.so: %.h
	@echo "Building plugin: $@"
	$(CXX) $(CXXFLAGS) $(LDFLAGS) -x c++ $< -o $@

# Specific plugin targets
$(BUILD_DIR)/plugin_heuristic.so: PluginHeuristic.h
	@echo "Building PluginHeuristic plugin..."
	$(CXX) $(CXXFLAGS) $(LDFLAGS) -x c++ $< -o $@

# Clean built plugins
clean:
	rm -rf $(BUILD_DIR)

# Rebuild everything
rebuild: clean all

.PHONY: all clean rebuild