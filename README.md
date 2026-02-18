# Output Diversity Checker

I didn't quite know where to upload this, so I decided to make a repo. This is a small utility for checking output diversity in [Kattis problem packages](https://www.kattis.com/problem-package-format/spec/legacy.html).

## Background

When preparing competitive programming problems in the Kattis format, it's important that test data produces diverse outputs. If all (or nearly all) test cases have the same answer, this can indicate:

- Missing edge cases in the test data.
- Overly uniform test generation.
- A problem where contestants can hardcode the answer and still pass.

## The Tool

This repo contains `check_output_diversity.py`, a command-line utility that reads `.ans` files across sample and secret test groups, counts the number of unique output values, and warns when diversity is below a configurable threshold (default: fewer than 3 unique values).

Interactive problems are automatically detected and skipped via `problem.yaml`.

## Usage

```bash
# Check a single problem
python3 check_output_diversity.py path/to/problem

# Check all problems in a directory
python3 check_output_diversity.py --all path/to/contest

# Require at least 5 unique outputs
python3 check_output_diversity.py --min-unique 5 path/to/problem

# Verbose output with sample values
python3 check_output_diversity.py --verbose path/to/problem

# Per-group diversity breakdown
python3 check_output_diversity.py --per-group path/to/problem

# Combine flags
python3 check_output_diversity.py --all --verbose --per-group path/to/contest
```

## Expected Output

A passing problem looks like:

```
Checking: path/to/problem
  Found 42 test cases
  Unique outputs: 18
  ✓ OK: Output diversity sufficient
```

A warning looks like:

```
Checking: path/to/problem
  Found 30 test cases
  Unique outputs: 2
  ⚠ WARNING: Low output diversity (only 2 unique values)
  Values: ["NO", "YES"]
```

When using `--all`, a summary is printed at the end:

```
Summary: Checked 12 problems
  Skipped: 1 (interactive/multi-pass)
  Warnings: 2 problems with low diversity
```

## Exit Codes

| Code | Meaning |
|------|---------|
| 0    | All checks passed (or warnings only) |
| 1    | Error (missing files, invalid paths, etc.) |

## Dependencies

- Python 3
- `pyyaml` (`pip install pyyaml`)
