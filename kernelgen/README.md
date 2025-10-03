# Tensile KernelGen

This directory contains tools and configurations for generating and optimizing Tensile kernels for kernel-to-kernel optimization workflows.

## Overview

The Tensile KernelGen system is designed to:
1. Define Tensile kernel operations in a structured YAML format
2. Enable kernel-level performance analysis and optimization
3. Integrate with kernel2kernel optimization pipelines
4. Support various GEMM and tensor contraction operations

This system follows the same pattern as rocBLAS and rocSOLVER kernelgen, allowing consistent kernel optimization across different ROCm libraries.

## Directory Structure

```
Tensile/kernelgen/
├── README.md                           # This file
├── tools/                              # Kernel generation and management tools
│   ├── setup_dependencies.sh          # Dependency installation script
│   ├── generate_yaml_configs.py       # YAML configuration generator
│   ├── validate_yaml_configs.py       # YAML validation tool
│   ├── analyze_yaml_configs.py        # YAML analysis tool
│   └── update_yaml_configs.py         # Batch update utility
├── tensile_gemm_nn.yaml               # GEMM with no transpose (N,N)
├── tensile_gemm_nt.yaml               # GEMM with B transpose (N,T)
├── tensile_gemm_tn.yaml               # GEMM with A transpose (T,N)
├── tensile_gemm_tt.yaml               # GEMM with both transpose (T,T)
├── tensile_batched_gemm.yaml          # Batched/Strided-Batched GEMM
├── tensile_streamk_gemm.yaml          # StreamK GEMM implementation
├── tensile_mfma_gemm.yaml             # MFMA-based GEMM
└── tensile_tensor_contraction.yaml    # General tensor contractions
```

## YAML Configuration Format

Each YAML file contains:

```yaml
source_file_path:          # List of source files to analyze
  - Tensile/Source/lib/source/ContractionSolution.cpp
  - Tensile/KernelWriter.py
  - Tensile/KernelWriterAssembly.py
gen_file_path:            # Files to generate (usually same as source)
target_kernel_functions:  # List of kernel functions to optimize
  - Cijk_Alik_Bljk_SB
  - kernelContraction
  - globalReadA
  - globalReadB
compile_command:         # Build commands
  - cd Tensile && python3 Tensile.py --architecture gfx942 --merge-files --short-file-names
  - mkdir -p build && cd build && cmake -DCMAKE_BUILD_TYPE=Release ../HostLibraryTests && make -j$(nproc)
correctness_command:     # Test commands
  - cd build && ./TensileTests --gtest_filter="*GEMM*NN*"
performance_command:     # Benchmark commands with profiling
  - rocprof-compute profile -n tensile_gemm_nn --path rocprof_compute_profile --no-roof --join-type kernel -b SQ -b TCP -b TCC -- ./build/tensile-client benchmark --problem-size 4096,4096,4096 --num-benchmarks 100 --num-warmups 10 --transpose-a N --transpose-b N
  - rocprof-compute analyze --path rocprof_compute_profile -b 2
```

## Usage

### 1. Setup Dependencies

First, install all required dependencies:

```bash
cd kernel-agentic/Tensile/kernelgen/tools
./setup_dependencies.sh
```

This will:
- Check ROCm installation
- Verify Python version (3.6+ required)
- Install Python dependencies (PyYAML, msgpack)
- Verify profiling tools (rocprof-compute, rocprof)
- Build Tensile and HostLibraryTests
- Validate existing YAML configurations

### 2. Validate YAML Configurations

Check that all YAML files are properly formatted and contain valid data:

```bash
cd kernel-agentic/Tensile/kernelgen
python3 tools/validate_yaml_configs.py
```

This will:
- Parse all YAML files
- Check for required fields
- Validate file paths
- Report errors and warnings

### 3. Analyze YAML Configurations

Get statistics and insights about the kernel configurations:

```bash
cd kernel-agentic/Tensile/kernelgen
python3 tools/analyze_yaml_configs.py
```

This will:
- Analyze each YAML file
- Report per-file statistics
- Show aggregate statistics
- Identify shared kernels and source files
- Categorize operations by type

### 4. Update YAML Configurations

Batch update configurations (e.g., change architecture):

```bash
cd kernel-agentic/Tensile/kernelgen

# Update architecture for all configs
python3 tools/update_yaml_configs.py --architecture gfx90a

# Update performance test parameters
python3 tools/update_yaml_configs.py --performance --problem-size 2048,2048,2048 --num-benchmarks 50
```

### 5. Generate New YAML Configurations

Generate YAML files programmatically:

```bash
cd kernel-agentic/Tensile/kernelgen
python3 tools/generate_yaml_configs.py
```

This will generate all standard GEMM and specialized operation configs.

## Kernel Categories

### GEMM Operations
- **tensile_gemm_nn.yaml**: C = A × B (no transpose)
- **tensile_gemm_nt.yaml**: C = A × B^T (transpose B)
- **tensile_gemm_tn.yaml**: C = A^T × B (transpose A)
- **tensile_gemm_tt.yaml**: C = A^T × B^T (both transpose)

### Specialized Operations
- **tensile_batched_gemm.yaml**: Batched and strided-batched GEMM
- **tensile_streamk_gemm.yaml**: StreamK GEMM for load balancing
- **tensile_mfma_gemm.yaml**: MFMA-based matrix operations
- **tensile_tensor_contraction.yaml**: General N-dimensional tensor contractions

## Kernel Function Categories

### Core GEMM Kernels
- **Cijk_Alik_Bljk_XX**: Main contraction kernels with various layouts
- **kernelContraction**: Primary contraction implementation

### Memory Operations
- **globalReadA/B**: Global memory reads for matrices A and B
- **globalWrite**: Global memory writes for matrix C
- **localWriteA/B**: LDS writes for matrices A and B
- **localReadA/B**: LDS reads for matrices A and B

### Compute Operations
- **computeThreadValues**: Per-thread computation
- **mfmaIter**: MFMA instruction iteration
- **mfmaCompute**: MFMA computation kernel

### Specialized Kernels
- **StreamKTileAssignment**: StreamK tile distribution
- **StreamKPartialReduce**: StreamK partial reduction
- **batchedGlobalRead/Write**: Batched memory operations

## Performance Analysis

Each YAML config includes commands for:
1. **Compilation**: Builds Tensile with specified architecture
2. **Correctness**: Runs unit tests to verify functional correctness
3. **Performance**: Runs benchmarks with rocprof-compute profiling

### Profiling with rocprof-compute

The performance commands use rocprof-compute for detailed profiling:

```bash
# Profile kernel execution
rocprof-compute profile -n kernel_name \
  --path rocprof_compute_profile \
  --no-roof \
  --join-type kernel \
  -b SQ -b TCP -b TCC \
  -- ./build/tensile-client benchmark [args]

# Analyze results
rocprof-compute analyze --path rocprof_compute_profile -b 2
```

This provides:
- Kernel-level performance metrics
- Memory bandwidth utilization
- SQ (Shader Queue), TCP (L1 cache), TCC (L2 cache) statistics
- Performance bottleneck analysis

## Integration with Kernel2Kernel Optimization

These YAML files are designed to integrate with kernel-to-kernel optimization pipelines:

1. **Input Format**: Each YAML specifies source files, target functions, and build/test commands
2. **Optimization Target**: Target kernel functions are explicitly listed
3. **Validation**: Correctness and performance commands ensure optimized kernels are valid
4. **Consistency**: Same format as rocBLAS/rocSOLVER for unified tooling

### Example Optimization Workflow

```bash
# 1. Select kernel to optimize
KERNEL_CONFIG="tensile_gemm_nn.yaml"

# 2. Extract kernel information
python3 -c "import yaml; print(yaml.safe_load(open('$KERNEL_CONFIG')))"

# 3. Run baseline performance
# (extract commands from YAML and execute)

# 4. Apply optimization (using your optimization pipeline)
# ...

# 5. Validate correctness
# (run correctness_command from YAML)

# 6. Measure performance improvement
# (run performance_command from YAML and compare)
```

## Dependencies

- Python 3.6+
- PyYAML
- msgpack (for Tensile)
- ROCm 5.0+ (with HIP)
- rocprof-compute (for profiling)
- CMake 3.5+
- C++14 compiler

## Architecture Support

Default architecture: **gfx942** (MI300 series)

Supported architectures:
- gfx908 (MI100)
- gfx90a (MI200 series)
- gfx940, gfx941, gfx942 (MI300 series)
- gfx1030, gfx1100, gfx1101 (RDNA2/3)

Update architecture using:
```bash
python3 tools/update_yaml_configs.py --architecture gfx90a
```

## Customization

### Adding New Operations

1. Create a new YAML file following the template
2. Specify source files and target kernels
3. Define compile, correctness, and performance commands
4. Validate: `python3 tools/validate_yaml_configs.py`

### Modifying Existing Configs

1. Edit YAML file directly, or
2. Use batch update tool: `python3 tools/update_yaml_configs.py`

### Custom Kernel Functions

Add kernel function names to `target_kernel_functions` list. These can be:
- Python functions in KernelWriter*.py
- C++ functions in Source/lib/source/*.cpp
- Generated kernel names (e.g., Cijk_Alik_Bljk_*)

## Troubleshooting

### Build Issues

If CMake fails:
```bash
# Check ROCm installation
rocminfo

# Verify HIP
hipconfig --version

# Clean and rebuild
cd kernel-agentic/Tensile
rm -rf build
./tools/setup_dependencies.sh
```

### Profiling Issues

If rocprof-compute is not found:
```bash
# Install rocprofiler-compute
apt-get install rocprofiler-compute  # Ubuntu/Debian
# or
yum install rocprofiler-compute      # RHEL/CentOS
```

### YAML Validation Errors

Common issues:
- Missing required fields: Add all required fields
- Invalid file paths: Use paths relative to Tensile root
- Empty commands: Ensure all command lists are non-empty

Run validation to identify issues:
```bash
python3 tools/validate_yaml_configs.py
```

## Contributing

When adding new YAML configurations:
1. Follow the existing format
2. Use relative paths from Tensile root
3. Include all three command types (compile, correctness, performance)
4. Test with validation tool
5. Document any special requirements

## Notes

- YAML files use anchors (&id001) to avoid duplication between source_file_path and gen_file_path
- Kernel function names may be generated during Tensile compilation
- Performance results vary by architecture and problem size
- StreamK is optimal for small/irregular problem sizes
- MFMA kernels require CDNA architecture (gfx908+)

## References

- [Tensile Documentation](https://rocm.docs.amd.com/projects/Tensile/en/latest/)
- [rocBLAS KernelGen](../rocBLAS/kernelgen/README.md)
- [rocSOLVER KernelGen](../rocSOLVER/kernelgen/README.md)
- [ROCm Documentation](https://rocm.docs.amd.com/)
- [rocprof-compute User Guide](https://rocm.docs.amd.com/projects/rocprofiler-compute/en/latest/)

