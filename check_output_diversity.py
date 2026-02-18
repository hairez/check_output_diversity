#!/usr/bin/env python3
"""
Check output diversity across test cases in Kattis-formatted problems.

Ensures that test data has sufficient diversity by verifying that
the set of unique output values is not too small (default: > 2 unique values).

Skips interactive and multi-pass problems automatically.

Usage:
    # Check single problem
    python3 check_output_diversity.py qual1/tradhugg

    # Check all problems in a directory
    python3 check_output_diversity.py --all qual1

    # Custom threshold
    python3 check_output_diversity.py --min-unique 5 qual1/tradhugg

    # Verbose with per-group analysis
    python3 check_output_diversity.py --verbose --per-group qual1/tradhugg

Exit codes:
    0 - Success (all checks passed, or warnings only)
    1 - Error (missing files, invalid paths, etc.)
"""

import sys
import argparse
import yaml
from pathlib import Path
from typing import List, Tuple, Optional, Set, Dict
from collections import defaultdict

# ANSI color codes
class Colors:
    RESET = '\033[0m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    GRAY = '\033[90m'
    BOLD = '\033[1m'

# Symbols
SYMBOL_OK = '✓'
SYMBOL_WARNING = '⚠'
SYMBOL_SKIPPED = '⊘'


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Check output diversity for Kattis-formatted problems',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        'problemdir',
        type=Path,
        help='Path to problem directory or parent directory (with --all)'
    )

    parser.add_argument(
        '--all',
        action='store_true',
        help='Check all problems in the specified directory'
    )

    parser.add_argument(
        '--min-unique',
        type=int,
        default=3,
        metavar='N',
        help='Minimum number of unique outputs required (default: 3, meaning > 2)'
    )

    parser.add_argument(
        '--per-group',
        action='store_true',
        help='Also show per-group diversity breakdown'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Show sample unique values'
    )

    parser.add_argument(
        '--quiet',
        action='store_true',
        help='Only show warnings and errors'
    )

    return parser.parse_args()


def should_skip_problem(problem_dir: Path) -> Tuple[bool, str]:
    """
    Check if a problem should be skipped (e.g., interactive problems).

    Returns:
        (should_skip, reason) tuple
    """
    problem_yaml = problem_dir / 'problem.yaml'

    if not problem_yaml.exists():
        return False, ""

    try:
        with open(problem_yaml, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        validation = config.get('validation', '')
        if 'interactive' in str(validation).lower():
            return True, f"Interactive problem (validation: {validation})"

        return False, ""

    except Exception as e:
        # If we can't parse problem.yaml, don't skip
        return False, ""


def find_ans_files(problem_dir: Path) -> List[Path]:
    """
    Find all .ans files in sample and secret test groups.

    Returns:
        Sorted list of .ans file paths
    """
    ans_files = []
    data_dir = problem_dir / 'data'

    if not data_dir.exists():
        return []

    # Sample files
    sample_dir = data_dir / 'sample'
    if sample_dir.exists():
        ans_files.extend(sample_dir.glob('*.ans'))

    # Secret files (directly in secret/ for pass-fail problems, or in subdirectories)
    secret_dir = data_dir / 'secret'
    if secret_dir.exists():
        ans_files.extend(secret_dir.glob('*.ans'))
        for group_dir in secret_dir.iterdir():
            if group_dir.is_dir():
                ans_files.extend(group_dir.glob('*.ans'))

    return sorted(ans_files)


def find_ans_files_by_group(problem_dir: Path) -> Dict[str, List[Path]]:
    """
    Find all .ans files organized by test group.

    Returns:
        Dictionary mapping group name to list of .ans files
    """
    groups = defaultdict(list)
    data_dir = problem_dir / 'data'

    if not data_dir.exists():
        return groups

    # Sample files
    sample_dir = data_dir / 'sample'
    if sample_dir.exists():
        groups['sample'].extend(sample_dir.glob('*.ans'))

    # Secret files (directly in secret/ for pass-fail problems, or in subdirectories)
    secret_dir = data_dir / 'secret'
    if secret_dir.exists():
        direct_ans = list(secret_dir.glob('*.ans'))
        if direct_ans:
            groups['secret'].extend(direct_ans)
        for group_dir in sorted(secret_dir.iterdir()):
            if group_dir.is_dir():
                group_name = group_dir.name
                groups[group_name].extend(group_dir.glob('*.ans'))

    # Sort files within each group
    for group_name in groups:
        groups[group_name] = sorted(groups[group_name])

    return dict(groups)


def read_output_value(ans_file: Path) -> str:
    """
    Read and normalize output from .ans file.

    Returns:
        File content with trailing whitespace stripped
    """
    try:
        with open(ans_file, 'r', encoding='utf-8') as f:
            content = f.read()
        # Strip trailing whitespace but preserve internal structure
        return content.rstrip()
    except UnicodeDecodeError:
        # Try with latin-1 as fallback
        with open(ans_file, 'r', encoding='latin-1') as f:
            content = f.read()
        return content.rstrip()
    except Exception as e:
        # Return error marker
        return f"<ERROR: {e}>"


def check_diversity(
    problem_dir: Path,
    min_unique: int = 3,
    per_group: bool = False,
    verbose: bool = False,
    quiet: bool = False
) -> Tuple[bool, Dict]:
    """
    Check output diversity for a problem.

    Returns:
        (has_warnings, result_dict) tuple
    """
    # Check if problem should be skipped
    should_skip, skip_reason = should_skip_problem(problem_dir)

    if should_skip:
        if not quiet:
            print(f"Checking: {problem_dir}")
            print(f"  {Colors.GRAY}{SYMBOL_SKIPPED} SKIPPED: {skip_reason}{Colors.RESET}")
        return False, {'skipped': True, 'reason': skip_reason}

    # Find all answer files
    ans_files = find_ans_files(problem_dir)

    if not ans_files:
        if not quiet:
            print(f"Checking: {problem_dir}")
            print(f"  {Colors.YELLOW}{SYMBOL_WARNING} WARNING: No .ans files found{Colors.RESET}")
        return True, {'warning': True, 'message': 'No .ans files found'}

    # Collect unique outputs
    unique_outputs = set()
    for ans_file in ans_files:
        output = read_output_value(ans_file)
        unique_outputs.add(output)

    # Check diversity
    num_unique = len(unique_outputs)
    has_warning = num_unique < min_unique

    # Print results
    if not quiet:
        print(f"Checking: {problem_dir}")
        print(f"  Found {len(ans_files)} test case{'s' if len(ans_files) != 1 else ''}")
        print(f"  Unique outputs: {num_unique}")

        if verbose and num_unique > 0:
            # Show sample unique values (first 10)
            sample_values = sorted(unique_outputs)[:10]
            sample_str = ', '.join(f'"{v}"' if v else '""' for v in sample_values)
            if num_unique > 10:
                sample_str += f', ... ({num_unique - 10} more)'
            print(f"  Sample values: [{sample_str}]")

        if has_warning:
            values_str = ', '.join(f'"{v}"' if v else '""' for v in sorted(unique_outputs))
            print(f"  {Colors.YELLOW}{SYMBOL_WARNING} WARNING: Low output diversity (only {num_unique} unique value{'s' if num_unique != 1 else ''}){Colors.RESET}")
            if num_unique <= 5:  # Only show values if there are few of them
                print(f"  Values: [{values_str}]")
        else:
            print(f"  {Colors.GREEN}{SYMBOL_OK} OK: Output diversity sufficient{Colors.RESET}")

    # Per-group analysis
    if per_group and not quiet:
        groups = find_ans_files_by_group(problem_dir)
        if groups:
            print(f"  Per-group analysis:")
            for group_name, group_files in groups.items():
                group_outputs = set()
                for ans_file in group_files:
                    output = read_output_value(ans_file)
                    group_outputs.add(output)

                group_unique = len(group_outputs)
                group_warning = group_unique < min_unique

                if group_warning:
                    print(f"    {group_name}: {group_unique} unique value{'s' if group_unique != 1 else ''} {Colors.YELLOW}(low){Colors.RESET}")
                else:
                    print(f"    {group_name}: {group_unique} unique value{'s' if group_unique != 1 else ''}")

    return has_warning, {
        'total_cases': len(ans_files),
        'unique_count': num_unique,
        'has_warning': has_warning
    }


def find_problems(root_dir: Path) -> List[Path]:
    """
    Find all problem directories containing problem.yaml.

    Returns:
        Sorted list of problem directories
    """
    problems = []
    for problem_yaml in root_dir.rglob('problem.yaml'):
        problems.append(problem_yaml.parent)
    return sorted(problems)


def main():
    """Main entry point."""
    args = parse_args()

    # Validate problem directory
    if not args.problemdir.exists():
        print(f"Error: Path does not exist: {args.problemdir}", file=sys.stderr)
        return 1

    # Determine which problems to check
    if args.all:
        problems = find_problems(args.problemdir)
        if not problems:
            print(f"Error: No problems found in {args.problemdir}", file=sys.stderr)
            return 1
    else:
        # Check if it's a valid problem directory
        if not (args.problemdir / 'problem.yaml').exists():
            print(f"Error: Not a problem directory (no problem.yaml found): {args.problemdir}", file=sys.stderr)
            return 1
        problems = [args.problemdir]

    # Check each problem
    total_problems = len(problems)
    total_warnings = 0
    total_skipped = 0

    for i, problem_dir in enumerate(problems):
        if i > 0 and not args.quiet:
            print()  # Blank line between problems

        try:
            has_warning, result = check_diversity(
                problem_dir,
                min_unique=args.min_unique,
                per_group=args.per_group,
                verbose=args.verbose,
                quiet=args.quiet
            )

            if result.get('skipped'):
                total_skipped += 1
            elif has_warning:
                total_warnings += 1

        except Exception as e:
            print(f"Error checking {problem_dir}: {e}", file=sys.stderr)
            return 1

    # Summary
    if not args.quiet and total_problems > 1:
        print()
        print(f"Summary: Checked {total_problems} problem{'s' if total_problems != 1 else ''}")
        if total_skipped > 0:
            print(f"  Skipped: {total_skipped} (interactive/multi-pass)")
        if total_warnings > 0:
            print(f"  {Colors.YELLOW}Warnings: {total_warnings} problem{'s' if total_warnings != 1 else ''} with low diversity{Colors.RESET}")
        else:
            print(f"  {Colors.GREEN}All problems have sufficient output diversity{Colors.RESET}")

    return 0


if __name__ == '__main__':
    sys.exit(main())
