#!/usr/bin/env python3
"""
Time Estimation Calibrator for GitLab Activity Analyzer

This tool helps you calibrate the time estimation parameters based on your actual work patterns.
Run this with different parameters to see how they affect the total estimated time.
"""

import os
from dotenv import load_dotenv

def calculate_estimated_time(changes, complexity='medium', category='other', 
                           base_minutes_per_line=0.15, complexity_multipliers=None, 
                           category_multipliers=None, overhead_factor=1.2,
                           min_time=5, max_time=120):
    """Calculate estimated time with given parameters"""
    
    if complexity_multipliers is None:
        complexity_multipliers = {'low': 0.8, 'medium': 1.0, 'high': 1.5}
    
    if category_multipliers is None:
        category_multipliers = {
            'feature': 1.3, 'bugfix': 1.0, 'refactor': 1.2, 'docs': 0.4,
            'style': 0.5, 'test': 0.8, 'config': 0.6, 'update': 0.7,
            'remove': 0.5, 'other': 1.0
        }
    
    base_time = max(changes * base_minutes_per_line, min_time)
    complexity_mult = complexity_multipliers.get(complexity, 1.0)
    category_mult = category_multipliers.get(category, 1.0)
    
    estimated = base_time * complexity_mult * category_mult * overhead_factor
    
    return max(min_time, min(max_time, estimated))

def analyze_sample_commits():
    """Analyze some sample commits to help calibrate"""
    
    print("GitLab Time Estimation Calibrator")
    print("="*50)
    print("\nLet's analyze some typical commits to help you calibrate the time estimation:")
    print("\nSample scenarios:")
    
    scenarios = [
        {"name": "Small bugfix", "changes": 10, "complexity": "low", "category": "bugfix", "actual_time": "10-20 min"},
        {"name": "Medium feature", "changes": 50, "complexity": "medium", "category": "feature", "actual_time": "30-60 min"},
        {"name": "Large refactor", "changes": 200, "complexity": "high", "category": "refactor", "actual_time": "2-4 hours"},
        {"name": "Documentation update", "changes": 30, "complexity": "low", "category": "docs", "actual_time": "5-15 min"},
        {"name": "Style changes", "changes": 80, "complexity": "low", "category": "style", "actual_time": "15-30 min"},
        {"name": "Configuration update", "changes": 15, "complexity": "medium", "category": "config", "actual_time": "10-20 min"},
    ]
    
    # Load current settings
    load_dotenv()
    
    current_settings = {
        'base_minutes_per_line': float(os.getenv('TIME_BASE_MINUTES_PER_LINE', '0.15')),
        'complexity_multipliers': {
            'low': float(os.getenv('TIME_COMPLEXITY_LOW', '0.8')),
            'medium': float(os.getenv('TIME_COMPLEXITY_MEDIUM', '1.0')),
            'high': float(os.getenv('TIME_COMPLEXITY_HIGH', '1.5'))
        },
        'category_multipliers': {
            'feature': float(os.getenv('TIME_CATEGORY_FEATURE', '1.3')),
            'bugfix': float(os.getenv('TIME_CATEGORY_BUGFIX', '1.0')),
            'refactor': float(os.getenv('TIME_CATEGORY_REFACTOR', '1.2')),
            'docs': float(os.getenv('TIME_CATEGORY_DOCS', '0.4')),
            'style': float(os.getenv('TIME_CATEGORY_STYLE', '0.5')),
            'test': float(os.getenv('TIME_CATEGORY_TEST', '0.8')),
            'config': float(os.getenv('TIME_CATEGORY_CONFIG', '0.6')),
            'update': float(os.getenv('TIME_CATEGORY_UPDATE', '0.7')),
            'remove': float(os.getenv('TIME_CATEGORY_REMOVE', '0.5')),
            'other': float(os.getenv('TIME_CATEGORY_OTHER', '1.0'))
        },
        'overhead_factor': float(os.getenv('TIME_OVERHEAD_FACTOR', '1.2')),
        'min_time': int(os.getenv('TIME_MIN_COMMIT_MINUTES', '5')),
        'max_time': int(os.getenv('TIME_MAX_COMMIT_MINUTES', '120'))
    }
    
    print("\nCurrent Settings Analysis:")
    print("-" * 50)
    
    for scenario in scenarios:
        estimated = calculate_estimated_time(
            scenario['changes'],
            scenario['complexity'],
            scenario['category'],
            **current_settings
        )
        
        print(f"\n{scenario['name']}:")
        print(f"  Changes: {scenario['changes']} lines")
        print(f"  Complexity: {scenario['complexity']}")
        print(f"  Category: {scenario['category']}")
        print(f"  Typical actual time: {scenario['actual_time']}")
        print(f"  Current estimated time: {estimated:.0f} minutes ({estimated/60:.1f} hours)")
    
    print("\n" + "="*50)
    print("Calibration Suggestions:")
    print("="*50)
    
    print("\nIf estimates are too HIGH:")
    print("- Reduce TIME_BASE_MINUTES_PER_LINE (try 0.05 or 0.03)")
    print("- Reduce TIME_OVERHEAD_FACTOR (try 1.1)")
    print("- Reduce complexity multipliers")
    print("- Reduce category multipliers for common work types")
    
    print("\nIf estimates are too LOW:")
    print("- Increase TIME_BASE_MINUTES_PER_LINE (try 0.25 or 0.5)")
    print("- Increase TIME_OVERHEAD_FACTOR (try 1.5)")
    print("- Increase complexity multipliers")
    
    print(f"\nCurrent base rate: {current_settings['base_minutes_per_line']} minutes per line")
    print(f"That's {current_settings['base_minutes_per_line']*60:.0f} seconds per line of code")
    
    print(f"\nFor a typical 50-line change:")
    print(f"Base time: {50 * current_settings['base_minutes_per_line']:.1f} minutes")
    print(f"With overhead: {50 * current_settings['base_minutes_per_line'] * current_settings['overhead_factor']:.1f} minutes")

def interactive_calibration():
    """Interactive calibration tool"""
    
    print("\n" + "="*50)
    print("Interactive Calibration")
    print("="*50)
    
    print("\nThink about a recent commit you made:")
    
    try:
        actual_time = float(input("How long did it actually take? (in minutes): "))
        changes = int(input("How many lines changed? (additions + deletions): "))
        
        if changes > 0 and actual_time > 0:
            suggested_rate = actual_time / changes
            print(f"\nBased on your input:")
            print(f"Suggested TIME_BASE_MINUTES_PER_LINE: {suggested_rate:.3f}")
            print(f"That's {suggested_rate*60:.1f} seconds per line")
            
            # Account for overhead
            base_rate = suggested_rate / 1.2  # assuming 20% overhead
            print(f"With 20% overhead factored out: {base_rate:.3f}")
            
    except (ValueError, KeyboardInterrupt):
        print("Invalid input or cancelled.")

if __name__ == '__main__':
    analyze_sample_commits()
    
    try:
        response = input("\nWould you like to do interactive calibration? (y/n): ")
        if response.lower().startswith('y'):
            interactive_calibration()
    except KeyboardInterrupt:
        print("\nExiting...")
