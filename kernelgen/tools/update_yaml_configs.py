#!/usr/bin/env python3
"""
Script to update YAML configuration files for Tensile kernelgen
Useful for batch updates to configurations
"""

import os
import sys
import yaml
from pathlib import Path
from typing import Dict, List

def update_yaml_file(file_path: str, updates: Dict) -> bool:
    """
    Update a single YAML configuration file with provided updates.
    Returns True if successful, False otherwise.
    """
    try:
        with open(file_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Apply updates
        for key, value in updates.items():
            if key in config:
                print(f"  Updating {key}")
                config[key] = value
            else:
                print(f"  Adding {key}")
                config[key] = value
        
        # Write back
        with open(file_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)
        
        return True
    except Exception as e:
        print(f"  Error: {e}")
        return False

def update_architecture(yaml_files: List[Path], new_arch: str):
    """Update architecture in all compile commands"""
    print(f"Updating architecture to {new_arch}...")
    
    for yaml_file in yaml_files:
        print(f"\n{yaml_file.name}:")
        try:
            with open(yaml_file, 'r') as f:
                config = yaml.safe_load(f)
            
            if 'compile_command' in config:
                updated = []
                for cmd in config['compile_command']:
                    # Replace architecture flag
                    new_cmd = cmd.replace('--architecture gfx942', f'--architecture {new_arch}')
                    new_cmd = new_cmd.replace('gfx942', new_arch)
                    updated.append(new_cmd)
                config['compile_command'] = updated
                
                with open(yaml_file, 'w') as f:
                    yaml.dump(config, f, default_flow_style=False, sort_keys=False)
                
                print(f"  ✓ Updated compile commands")
            else:
                print(f"  ⚠ No compile commands found")
        except Exception as e:
            print(f"  ✗ Error: {e}")

def update_performance_parameters(yaml_files: List[Path], problem_size: str = None, 
                                  num_benchmarks: int = None, num_warmups: int = None):
    """Update performance test parameters"""
    print("Updating performance parameters...")
    
    for yaml_file in yaml_files:
        print(f"\n{yaml_file.name}:")
        try:
            with open(yaml_file, 'r') as f:
                config = yaml.safe_load(f)
            
            if 'performance_command' in config:
                updated = []
                for cmd in config['performance_command']:
                    new_cmd = cmd
                    
                    # Update problem size
                    if problem_size and '--problem-size' in cmd:
                        import re
                        new_cmd = re.sub(r'--problem-size \d+,\d+,\d+', 
                                       f'--problem-size {problem_size}', new_cmd)
                    
                    # Update benchmarks
                    if num_benchmarks and '--num-benchmarks' in cmd:
                        import re
                        new_cmd = re.sub(r'--num-benchmarks \d+', 
                                       f'--num-benchmarks {num_benchmarks}', new_cmd)
                    
                    # Update warmups
                    if num_warmups and '--num-warmups' in cmd:
                        import re
                        new_cmd = re.sub(r'--num-warmups \d+', 
                                       f'--num-warmups {num_warmups}', new_cmd)
                    
                    updated.append(new_cmd)
                
                config['performance_command'] = updated
                
                with open(yaml_file, 'w') as f:
                    yaml.dump(config, f, default_flow_style=False, sort_keys=False)
                
                print(f"  ✓ Updated performance commands")
            else:
                print(f"  ⚠ No performance commands found")
        except Exception as e:
            print(f"  ✗ Error: {e}")

def main():
    """Main update function"""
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
    
    print(f"Found {len(yaml_files)} YAML configuration files")
    print()
    
    # Example usage - update architecture
    if len(sys.argv) > 1:
        if sys.argv[1] == '--architecture':
            if len(sys.argv) < 3:
                print("Usage: update_yaml_configs.py --architecture <arch>")
                return 1
            update_architecture(yaml_files, sys.argv[2])
        
        elif sys.argv[1] == '--performance':
            # Parse optional parameters
            problem_size = None
            num_benchmarks = None
            num_warmups = None
            
            for i, arg in enumerate(sys.argv[2:]):
                if arg == '--problem-size' and i+3 < len(sys.argv):
                    problem_size = sys.argv[i+3]
                elif arg == '--num-benchmarks' and i+3 < len(sys.argv):
                    num_benchmarks = int(sys.argv[i+3])
                elif arg == '--num-warmups' and i+3 < len(sys.argv):
                    num_warmups = int(sys.argv[i+3])
            
            update_performance_parameters(yaml_files, problem_size, num_benchmarks, num_warmups)
        
        else:
            print("Unknown command")
            print("Usage:")
            print("  update_yaml_configs.py --architecture <arch>")
            print("  update_yaml_configs.py --performance [--problem-size M,N,K] [--num-benchmarks N] [--num-warmups N]")
            return 1
    else:
        print("Usage:")
        print("  update_yaml_configs.py --architecture <arch>")
        print("  update_yaml_configs.py --performance [--problem-size M,N,K] [--num-benchmarks N] [--num-warmups N]")
        return 1
    
    print("\n✅ Update complete")
    return 0

if __name__ == "__main__":
    sys.exit(main())

