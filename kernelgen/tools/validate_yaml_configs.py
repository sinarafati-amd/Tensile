#!/usr/bin/env python3
"""
Script to validate YAML configuration files for Tensile kernelgen
"""

import os
import sys
import yaml
from pathlib import Path
from typing import Dict, List

def validate_yaml_file(file_path: str, tensile_root: str = None) -> Dict[str, List[str]]:
    """
    Validate a single YAML configuration file.
    Returns a dictionary with 'errors' and 'warnings' lists.
    """
    errors = []
    warnings = []
    
    try:
        with open(file_path, 'r') as f:
            config = yaml.safe_load(f)
    except Exception as e:
        errors.append(f"Failed to parse YAML: {e}")
        return {'errors': errors, 'warnings': warnings}
    
    # Check required fields
    required_fields = ['source_file_path', 'gen_file_path', 'target_kernel_functions', 
                      'compile_command', 'correctness_command', 'performance_command']
    
    for field in required_fields:
        if field not in config:
            errors.append(f"Missing required field: {field}")
        elif not config[field]:
            warnings.append(f"Empty field: {field}")
    
    # Validate source files exist (relative to Tensile root)
    if 'source_file_path' in config and tensile_root:
        for file_path_rel in config['source_file_path']:
            full_path = os.path.join(tensile_root, file_path_rel)
            if not os.path.exists(full_path):
                warnings.append(f"Source file does not exist: {file_path_rel}")
    
    # Validate gen files exist
    if 'gen_file_path' in config and tensile_root:
        for file_path_rel in config['gen_file_path']:
            full_path = os.path.join(tensile_root, file_path_rel)
            if not os.path.exists(full_path):
                warnings.append(f"Gen file does not exist: {file_path_rel}")
    
    # Validate commands
    if 'compile_command' in config:
        for cmd in config['compile_command']:
            if not cmd.strip():
                warnings.append("Empty compile command")
    
    if 'correctness_command' in config:
        for cmd in config['correctness_command']:
            if not cmd.strip():
                warnings.append("Empty correctness command")
    
    if 'performance_command' in config:
        for cmd in config['performance_command']:
            if not cmd.strip():
                warnings.append("Empty performance command")
    
    # Validate kernel functions
    if 'target_kernel_functions' in config:
        if len(config['target_kernel_functions']) == 0:
            warnings.append("No target kernel functions specified")
        elif len(config['target_kernel_functions']) > 50:
            warnings.append(f"Large number of kernel functions ({len(config['target_kernel_functions'])})")
    
    return {'errors': errors, 'warnings': warnings}

def main():
    """Main validation function"""
    # Get Tensile root directory
    script_dir = Path(__file__).parent
    kernelgen_dir = script_dir.parent
    tensile_root = kernelgen_dir.parent
    
    if not os.path.exists(kernelgen_dir):
        print(f"Error: {kernelgen_dir} directory not found")
        return 1
    
    yaml_files = list(Path(kernelgen_dir).glob("*.yaml"))
    
    if not yaml_files:
        print("No YAML files found in kernelgen directory")
        return 0
    
    print(f"Validating {len(yaml_files)} YAML configuration files...")
    print(f"Tensile root: {tensile_root}")
    print()
    
    total_errors = 0
    total_warnings = 0
    
    for yaml_file in sorted(yaml_files):
        result = validate_yaml_file(str(yaml_file), str(tensile_root))
        
        if result['errors'] or result['warnings']:
            print(f"\n{yaml_file.name}:")
            
            if result['errors']:
                print(f"  Errors ({len(result['errors'])}):")
                for error in result['errors']:
                    print(f"    - {error}")
                total_errors += len(result['errors'])
            
            if result['warnings']:
                print(f"  Warnings ({len(result['warnings'])}):")
                for warning in result['warnings']:
                    print(f"    - {warning}")
                total_warnings += len(result['warnings'])
    
    print("\n" + "="*60)
    print(f"Validation complete:")
    print(f"  Files checked: {len(yaml_files)}")
    print(f"  Total errors: {total_errors}")
    print(f"  Total warnings: {total_warnings}")
    
    if total_errors > 0:
        print("\n❌ Validation failed with errors")
        return 1
    elif total_warnings > 0:
        print("\n⚠️  Validation passed with warnings")
        return 0
    else:
        print("\n✅ All files validated successfully")
        return 0

if __name__ == "__main__":
    sys.exit(main())

