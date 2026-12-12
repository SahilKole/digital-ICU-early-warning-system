"""
Consistency Check Script for FINAL_REPORT.md

Scans the final report for all numbers and verifies each appears in evidence files.
Reports any unmatched numbers that need correction or removal.
"""

import re
import os
from pathlib import Path

def extract_numbers_from_text(text, source_file):
    """Extract all numbers from text with context."""
    # Pattern to match numbers: integers, decimals, percentages
    pattern = r'\b(\d+\.?\d*)\b'
    matches = []

    for match in re.finditer(pattern, text):
        number = match.group(1)
        # Get surrounding context (50 chars before and after)
        start = max(0, match.start() - 50)
        end = min(len(text), match.end() + 50)
        context = text[start:end].replace('\n', ' ')

        matches.append({
            'number': number,
            'context': context,
            'source': source_file
        })

    return matches

def load_evidence_files():
    """Load all evidence files into memory."""
    evidence_dir = Path('.')
    evidence_files = []

    # Evidence file patterns
    patterns = [
        'reports/**/*.md',
        'reports/**/*.csv',
        'reports/**/*.txt',
        'docs/security_checklist.md',
        'docs/deployment_validation.md'
    ]

    evidence_content = {}

    for pattern in patterns:
        for filepath in evidence_dir.glob(pattern):
            if filepath.name == 'FINAL_REPORT.md':
                continue  # Skip the report itself

            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    evidence_content[str(filepath)] = content
            except Exception as e:
                print(f"Warning: Could not read {filepath}: {e}")

    return evidence_content

def check_number_in_evidence(number, evidence_content):
    """Check if a number appears in any evidence file."""
    found_in = []

    for filepath, content in evidence_content.items():
        if number in content:
            found_in.append(filepath)

    return found_in

def main():
    print("=" * 80)
    print("CONSISTENCY CHECK: FINAL_REPORT.md")
    print("=" * 80)
    print()

    # Load final report
    report_path = Path('reports/FINAL_REPORT.md')

    if not report_path.exists():
        print(f"ERROR: {report_path} not found")
        return 1

    print(f"Loading report: {report_path}")

    with open(report_path, 'r', encoding='utf-8') as f:
        report_text = f.read()

    print(f"Report size: {len(report_text)} characters")
    print()

    # Extract all numbers from report
    print("Extracting numbers from report...")
    numbers_in_report = extract_numbers_from_text(report_text, str(report_path))
    print(f"Found {len(numbers_in_report)} number instances in report")
    print()

    # Load evidence files
    print("Loading evidence files...")
    evidence_content = load_evidence_files()
    print(f"Loaded {len(evidence_content)} evidence files")
    print()

    # Check each number
    print("Checking numbers against evidence files...")
    print()

    unmatched = []
    matched_count = 0

    for item in numbers_in_report:
        number = item['number']

        # Skip very common numbers that appear everywhere (years, versions, etc.)
        skip_numbers = ['2026', '2025', '2024', '2023', '2022', '2021', '2020',
                       '2019', '2018', '2017', '2016', '2015', '2014', '2013',
                       '2012', '2011', '2010', '2009', '2008', '2007',
                       '1', '2', '3', '4', '5', '6', '7', '8', '9', '10',
                       '0', '100', '1000', '10000']

        if number in skip_numbers:
            continue

        # Check if number exists in any evidence file
        found_in = check_number_in_evidence(number, evidence_content)

        if found_in:
            matched_count += 1
        else:
            unmatched.append(item)

    # Report results
    print("=" * 80)
    print("RESULTS")
    print("=" * 80)
    print()
    print(f"Total significant numbers checked: {len(numbers_in_report) - len(['2026', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '0', '100'])}")
    print(f"Matched: {matched_count}")
    print(f"Unmatched: {len(unmatched)}")
    print()

    if unmatched:
        print("=" * 80)
        print("UNMATCHED NUMBERS - REQUIRE ATTENTION")
        print("=" * 80)
        print()

        for item in unmatched:
            print(f"Number: {item['number']}")
            print(f"Context: ...{item['context']}...")
            print()

    else:
        print("✓ SUCCESS: All significant numbers are backed by evidence files")
        print()

    return len(unmatched)

if __name__ == '__main__':
    exit_code = main()
    exit(exit_code)
