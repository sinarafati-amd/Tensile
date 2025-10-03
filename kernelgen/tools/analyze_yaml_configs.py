#!/usr/bin/env python3
"""
Script to analyze YAML configuration files for Tensile kernelgen
Provides statistics and insights about the kernel configurations
"""

import os
import sys
import yaml
from pathlib import Path
from typing import Dict, List, Set
from collections import defaultdict

def analyze_yaml_file(file_path: str) -> Dict:
    """
    Analyze a single YAML configuration file.
    Returns statistics about the configuration.
    """
    try:
        with open(file_path, 'r') as f:
            config = yaml.safe_load(f)
    except Exception as e:
        return {'error': str(e)}
    
    stats = {
        'name': Path(file_path).stem,
        'num_source_files': len(config.get('source_file_path', [])),
        'num_gen_files': len(config.get('gen_file_path', [])),
        'num_kernel_functions': len(config.get('target_kernel_functions', [])),
        'num_compile_commands': len(config.get('compile_command', [])),
        'num_correctness_commands': len(config.get('correctness_command', [])),
        'num_performance_commands': len(config.get('performance_command', [])),
        'kernel_functions': config.get('target_kernel_functions', []),
        'source_files': config.get('source_file_path', []),
    }
    
    return stats

def main():
    """Main analysis function"""
    # Get kernelgen directory
    script_dir = Path(__file__).parent
    kernelgen_dir = script_dir.parent
    
    if not os.path.exists(kernelgen_dir):
        print(f"Error: {kernelgen_dir} directory not found")
        return 1
    
    yaml_files = list(Path(kernelgen_dir).glob("*.yaml"))
    
    if not yaml_files:
        print("No YAML files found in kernelgen directory")
        return 0
    
    print(f"Analyzing {len(yaml_files)} YAML configuration files...")
    print("="*80)
    print()
    
    all_stats = []
    all_kernel_functions = set()
    all_source_files = set()
    kernel_to_configs = defaultdict(list)
    source_to_configs = defaultdict(list)
    
    for yaml_file in sorted(yaml_files):
        stats = analyze_yaml_file(str(yaml_file))
        
        if 'error' in stats:
            print(f"❌ {yaml_file.name}: Error - {stats['error']}")
            continue
        
        all_stats.append(stats)
        
        # Collect kernel functions
        for func in stats['kernel_functions']:
            all_kernel_functions.add(func)
            kernel_to_configs[func].append(stats['name'])
        
        # Collect source files
        for src in stats['source_files']:
            all_source_files.add(src)
            source_to_configs[src].append(stats['name'])
    
    # Print per-file statistics
    print("Per-file statistics:")
    print("-" * 80)
    for stats in all_stats:
        print(f"\n{stats['name']}:")
        print(f"  Source files: {stats['num_source_files']}")
        print(f"  Gen files: {stats['num_gen_files']}")
        print(f"  Kernel functions: {stats['num_kernel_functions']}")
        print(f"  Compile commands: {stats['num_compile_commands']}")
        print(f"  Correctness commands: {stats['num_correctness_commands']}")
        print(f"  Performance commands: {stats['num_performance_commands']}")
    
    # Print aggregate statistics
    print("\n" + "="*80)
    print("Aggregate statistics:")
    print("-" * 80)
    print(f"Total YAML configurations: {len(all_stats)}")
    print(f"Total unique kernel functions: {len(all_kernel_functions)}")
    print(f"Total unique source files: {len(all_source_files)}")
    
    avg_source_files = sum(s['num_source_files'] for s in all_stats) / len(all_stats) if all_stats else 0
    avg_kernel_functions = sum(s['num_kernel_functions'] for s in all_stats) / len(all_stats) if all_stats else 0
    
    print(f"Average source files per config: {avg_source_files:.2f}")
    print(f"Average kernel functions per config: {avg_kernel_functions:.2f}")
    
    # Find shared kernel functions
    shared_kernels = {k: v for k, v in kernel_to_configs.items() if len(v) > 1}
    if shared_kernels:
        print(f"\nShared kernel functions across configs: {len(shared_kernels)}")
        for func, configs in sorted(shared_kernels.items(), key=lambda x: len(x[1]), reverse=True)[:10]:
            print(f"  {func}: used in {len(configs)} configs")
    
    # Find shared source files
    shared_sources = {k: v for k, v in source_to_configs.items() if len(v) > 1}
    if shared_sources:
        print(f"\nShared source files across configs: {len(shared_sources)}")
        for src, configs in sorted(shared_sources.items(), key=lambda x: len(x[1]), reverse=True)[:10]:
            print(f"  {Path(src).name}: used in {len(configs)} configs")
    
    # Categorize by operation type
    operation_types = defaultdict(list)
    for stats in all_stats:
        name = stats['name']
        if 'gemm' in name:
            operation_types['GEMM'].append(name)
        elif 'batched' in name:
            operation_types['Batched'].append(name)
        elif 'contraction' in name:
            operation_types['Tensor Contraction'].append(name)
        elif 'streamk' in name:
            operation_types['StreamK'].append(name)
        elif 'mfma' in name:
            operation_types['MFMA'].append(name)
        else:
            operation_types['Other'].append(name)
    
    print("\nOperation types:")
    print("-" * 80)
    for op_type, configs in sorted(operation_types.items()):
        print(f"  {op_type}: {len(configs)} configs")
        for config in configs:
            print(f"    - {config}")
    
    print("\n" + "="*80)
    print("✅ Analysis complete")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())

