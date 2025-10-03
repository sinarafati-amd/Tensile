#!/bin/bash
################################################################################
# Setup script for Tensile kernelgen dependencies
# This script installs and configures all required dependencies for
# kernel-to-kernel optimization with Tensile
################################################################################

set -e  # Exit on error

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}=================================${NC}"
echo -e "${GREEN}Tensile KernelGen Setup${NC}"
echo -e "${GREEN}=================================${NC}"
echo ""

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
KERNELGEN_DIR="$(dirname "$SCRIPT_DIR")"
TENSILE_ROOT="$(dirname "$KERNELGEN_DIR")"

echo "Script directory: $SCRIPT_DIR"
echo "KernelGen directory: $KERNELGEN_DIR"
echo "Tensile root: $TENSILE_ROOT"
echo ""

# Check if running on ROCm system
echo -e "${YELLOW}[1/6] Checking ROCm installation...${NC}"
if command -v rocminfo &> /dev/null; then
    echo "✓ ROCm found"
    rocminfo | grep -E "Name|Marketing Name" | head -5
else
    echo -e "${RED}✗ ROCm not found. Please install ROCm first.${NC}"
    exit 1
fi
echo ""

# Check Python version
echo -e "${YELLOW}[2/6] Checking Python version...${NC}"
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

if [ "$PYTHON_MAJOR" -ge 3 ] && [ "$PYTHON_MINOR" -ge 6 ]; then
    echo "✓ Python $PYTHON_VERSION found"
else
    echo -e "${RED}✗ Python 3.6+ required, found $PYTHON_VERSION${NC}"
    exit 1
fi
echo ""

# Install Python dependencies
echo -e "${YELLOW}[3/6] Installing Python dependencies...${NC}"
cd "$TENSILE_ROOT"

if [ -f "requirements.txt" ]; then
    echo "Installing from requirements.txt..."
    pip3 install --user -r requirements.txt
    echo "✓ Base requirements installed"
else
    echo -e "${YELLOW}⚠ requirements.txt not found, installing minimal dependencies${NC}"
fi

# Install additional dependencies for kernelgen
echo "Installing kernelgen-specific dependencies..."
pip3 install --user pyyaml msgpack

echo "✓ Python dependencies installed"
echo ""

# Check for rocprof-compute
echo -e "${YELLOW}[4/6] Checking profiling tools...${NC}"
if command -v rocprof-compute &> /dev/null; then
    echo "✓ rocprof-compute found"
    ROCPROF_VERSION=$(rocprof-compute --version 2>&1 | head -1)
    echo "  Version: $ROCPROF_VERSION"
else
    echo -e "${YELLOW}⚠ rocprof-compute not found. Profiling features will be limited.${NC}"
    echo "  Install with: apt-get install rocprofiler-compute or similar"
fi

if command -v rocprof &> /dev/null; then
    echo "✓ rocprof found"
else
    echo -e "${YELLOW}⚠ rocprof not found. Legacy profiling will not work.${NC}"
fi
echo ""

# Build Tensile
echo -e "${YELLOW}[5/6] Building Tensile...${NC}"
cd "$TENSILE_ROOT"

echo "Creating build directory..."
mkdir -p build
cd build

echo "Configuring CMake..."
if cmake -DCMAKE_BUILD_TYPE=Release ../HostLibraryTests; then
    echo "✓ CMake configuration successful"
else
    echo -e "${RED}✗ CMake configuration failed${NC}"
    exit 1
fi

echo "Building Tensile (this may take a while)..."
if make -j$(nproc); then
    echo "✓ Build successful"
else
    echo -e "${RED}✗ Build failed${NC}"
    exit 1
fi
echo ""

# Validate YAML configurations
echo -e "${YELLOW}[6/6] Validating YAML configurations...${NC}"
cd "$KERNELGEN_DIR"

if [ -f "tools/validate_yaml_configs.py" ]; then
    chmod +x tools/validate_yaml_configs.py
    if python3 tools/validate_yaml_configs.py; then
        echo "✓ YAML validation passed"
    else
        echo -e "${YELLOW}⚠ YAML validation found issues (see above)${NC}"
    fi
else
    echo -e "${YELLOW}⚠ Validation script not found${NC}"
fi
echo ""

# Summary
echo -e "${GREEN}=================================${NC}"
echo -e "${GREEN}Setup Complete!${NC}"
echo -e "${GREEN}=================================${NC}"
echo ""
echo "Next steps:"
echo "  1. Review YAML configurations in: $KERNELGEN_DIR"
echo "  2. Customize configurations for your kernels"
echo "  3. Run validation: python3 $KERNELGEN_DIR/tools/validate_yaml_configs.py"
echo "  4. Run analysis: python3 $KERNELGEN_DIR/tools/analyze_yaml_configs.py"
echo "  5. Update configs: python3 $KERNELGEN_DIR/tools/update_yaml_configs.py --help"
echo ""
echo "For kernel optimization, use the YAML files with your optimization pipeline."
echo ""

exit 0

