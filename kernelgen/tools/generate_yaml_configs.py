#!/usr/bin/env python3
"""
Script to generate YAML configuration files for Tensile operations
Based on the rocBLAS kernelgen system, adapted for Tensile
"""

import os
import re
import yaml
from pathlib import Path
from typing import List, Dict, Set

def generate_tensile_gemm_yaml(operation: str, transpose_a: str, transpose_b: str, 
                                output_dir: Path) -> str:
    """Generate YAML for GEMM operation with specific transpose options"""
    
    config = {
        'source_file_path': [
            'Tensile/Source/lib/source/ContractionSolution.cpp',
            'Tensile/Source/lib/source/ContractionProblem.cpp',
            'Tensile/Source/lib/source/hip/HipSolutionAdapter.cpp',
            'Tensile/Source/client/source/ClientProblemFactory.cpp',
            'Tensile/Source/client/source/Reference.cpp',
            'Tensile/KernelWriter.py',
            'Tensile/KernelWriterAssembly.py',
            'Tensile/KernelWriterSource.py',
            'Tensile/SolutionStructs.py',
            'Tensile/Common.py',
            'Tensile/Contractions.py',
        ],
        'gen_file_path': None,  # Will be set to same as source_file_path
        'target_kernel_functions': [
            f'Cijk_Alik_Bljk_{transpose_a}{transpose_b}',
            'kernelContraction',
            'globalReadA',
            'globalReadB',
            'localWriteA',
            'localWriteB',
            'localReadA',
            'localReadB',
            'computeThreadValues',
            'globalWrite',
        ],
        'compile_command': [
            'cd Tensile && python3 Tensile.py --architecture gfx942 --merge-files --short-file-names --library-print-debug',
            'mkdir -p build && cd build && cmake -DCMAKE_BUILD_TYPE=Release ../HostLibraryTests && make -j$(nproc)',
        ],
        'correctness_command': [
            f'cd build && ./TensileTests --gtest_filter="*GEMM*{transpose_a}{transpose_b}*"',
            'cd build && ./TensileTests --gtest_filter="*ContractionProblem*"',
        ],
        'performance_command': [
            f'rocprof-compute profile -n tensile_gemm_{transpose_a.lower()}{transpose_b.lower()} --path rocprof_compute_profile --no-roof --join-type kernel -b SQ -b TCP -b TCC -- ./build/tensile-client benchmark --problem-size 4096,4096,4096 --num-benchmarks 100 --num-warmups 10 --transpose-a {transpose_a} --transpose-b {transpose_b}',
            'rocprof-compute analyze --path rocprof_compute_profile -b 2',
        ],
    }
    
    # Set gen_file_path to reference source_file_path
    config['gen_file_path'] = config['source_file_path']
    
    # Write YAML file
    filename = f'tensile_gemm_{transpose_a.lower()}{transpose_b.lower()}.yaml'
    filepath = output_dir / filename
    
    with open(filepath, 'w') as f:
        # Write with anchor for source_file_path
        f.write('source_file_path: &id001\n')
        for path in config['source_file_path']:
            f.write(f'- {path}\n')
        f.write('gen_file_path: *id001\n')
        
        f.write('target_kernel_functions:\n')
        for func in config['target_kernel_functions']:
            f.write(f'- {func}\n')
        
        f.write('compile_command:\n')
        for cmd in config['compile_command']:
            f.write(f'- {cmd}\n')
        
        f.write('correctness_command:\n')
        for cmd in config['correctness_command']:
            f.write(f'- {cmd}\n')
        
        f.write('performance_command:\n')
        for cmd in config['performance_command']:
            f.write(f'- {cmd}\n')
    
    return filename

def generate_specialized_tensile_yaml(operation_type: str, output_dir: Path) -> str:
    """Generate YAML for specialized Tensile operations"""
    
    configs = {
        'batched_gemm': {
            'source_file_path': [
                'Tensile/Source/lib/source/ContractionSolution.cpp',
                'Tensile/Source/lib/source/ContractionProblem.cpp',
                'Tensile/Source/lib/source/hip/HipSolutionAdapter.cpp',
                'Tensile/KernelWriter.py',
                'Tensile/KernelWriterAssembly.py',
                'Tensile/BenchmarkStructs.py',
                'Tensile/Common.py',
            ],
            'target_kernel_functions': [
                'Cijk_Alik_Bljk_BSS',
                'kernelBatchedContraction',
                'batchedGlobalReadA',
                'batchedGlobalReadB',
                'batchedGlobalWrite',
                'setupBatchOffsets',
            ],
            'performance_args': '--problem-size 1024,1024,1024 --batch-size 128 --strided-batched',
        },
        'streamk_gemm': {
            'source_file_path': [
                'Tensile/Source/lib/source/ContractionSolution.cpp',
                'Tensile/KernelWriter.py',
                'Tensile/KernelWriterAssembly.py',
                'Tensile/KernelWriterStreamKInit.py',
                'Tensile/SolutionStructs.py',
            ],
            'target_kernel_functions': [
                'StreamK_Cijk_Alik_Bljk',
                'StreamKGlobalWritePartial',
                'StreamKTileAssignment',
                'StreamKPartialReduce',
                'StreamKWorkDistribution',
            ],
            'performance_args': '--problem-size 4096,4096,4096 --stream-k',
        },
        'mfma_gemm': {
            'source_file_path': [
                'Tensile/Source/lib/source/ContractionSolution.cpp',
                'Tensile/Source/lib/source/AMDGPU.cpp',
                'Tensile/KernelWriter.py',
                'Tensile/KernelWriterAssembly.py',
                'Tensile/AsmMemoryInstruction.py',
            ],
            'target_kernel_functions': [
                'MFMA_32x32x1_F32',
                'MFMA_32x32x2_F32',
                'MFMA_16x16x4_F32',
                'mfmaIter',
                'mfmaCompute',
            ],
            'performance_args': '--problem-size 8192,8192,8192 --use-mfma',
        },
    }
    
    if operation_type not in configs:
        raise ValueError(f"Unknown operation type: {operation_type}")
    
    cfg = configs[operation_type]
    
    config = {
        'source_file_path': cfg['source_file_path'],
        'gen_file_path': cfg['source_file_path'],
        'target_kernel_functions': cfg['target_kernel_functions'],
        'compile_command': [
            'cd Tensile && python3 Tensile.py --architecture gfx942 --merge-files --short-file-names --library-print-debug',
            'mkdir -p build && cd build && cmake -DCMAKE_BUILD_TYPE=Release ../HostLibraryTests && make -j$(nproc)',
        ],
        'correctness_command': [
            f'cd build && ./TensileTests --gtest_filter="*{operation_type.upper()}*"',
        ],
        'performance_command': [
            f'rocprof-compute profile -n tensile_{operation_type} --path rocprof_compute_profile --no-roof --join-type kernel -b SQ -b TCP -b TCC -- ./build/tensile-client benchmark {cfg["performance_args"]} --num-benchmarks 100 --num-warmups 10',
            'rocprof-compute analyze --path rocprof_compute_profile -b 2',
        ],
    }
    
    filename = f'tensile_{operation_type}.yaml'
    filepath = output_dir / filename
    
    with open(filepath, 'w') as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)
    
    return filename

def main():
    """Main generation function"""
    # Get kernelgen directory
    script_dir = Path(__file__).parent
    kernelgen_dir = script_dir.parent
    
    print("Tensile KernelGen YAML Configuration Generator")
    print("=" * 60)
    print()
    
    # Create kernelgen directory if it doesn't exist
    kernelgen_dir.mkdir(exist_ok=True)
    
    generated_files = []
    
    # Generate GEMM configurations for all transpose combinations
    print("Generating GEMM configurations...")
    for ta in ['N', 'T']:
        for tb in ['N', 'T']:
            filename = generate_tensile_gemm_yaml('gemm', ta, tb, kernelgen_dir)
            generated_files.append(filename)
            print(f"  ✓ {filename}")
    
    # Generate specialized configurations
    print("\nGenerating specialized configurations...")
    specialized_ops = ['batched_gemm', 'streamk_gemm', 'mfma_gemm']
    for op in specialized_ops:
        filename = generate_specialized_tensile_yaml(op, kernelgen_dir)
        generated_files.append(filename)
        print(f"  ✓ {filename}")
    
    print("\n" + "=" * 60)
    print(f"Generated {len(generated_files)} YAML configuration files")
    print(f"Output directory: {kernelgen_dir}")
    print("\nNext steps:")
    print("  1. Review and customize the generated YAML files")
    print("  2. Run validation: python3 tools/validate_yaml_configs.py")
    print("  3. Run analysis: python3 tools/analyze_yaml_configs.py")
    
    return 0

if __name__ == "__main__":
    import sys
    sys.exit(main())

