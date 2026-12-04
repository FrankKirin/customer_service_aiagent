import json
import re
from collections import defaultdict

def load_cases(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        return [json.loads(line) for line in f]

def assess_case(case):
    issues = []
    
    # 1. Missing fields
    required = ['id', 'question', 'ground_truth', 'category', 'difficulty', 'answerable']
    for field in required:
        if field not in case:
            issues.append(f"missing {field}")
    
    # 2. Question quality
    q = case.get('question', '').strip()
    if len(q) < 5:
        issues.append("question too short")
    
    # 3. Ground truth quality
    gt = case.get('ground_truth', '').strip()
    if len(gt) < 2:
        issues.append("ground truth too short")
    # Check if ground truth is just a reference like "根据第X页..."
    if re.match(r'根据第\d+页', gt):
        issues.append("ground truth is only a page reference")
    if '某个模式' in gt:
        issues.append("ground truth contains placeholder '某个模式'")
    
    # 4. must_include empty for answerable
    if case.get('answerable', True) and not case.get('must_include'):
        issues.append("answerable but must_include empty")
    
    # 5. source_span too long (maybe > 2000 chars)
    span = case.get('source_span')
    if span and len(span) > 2000:
        issues.append("source_span excessively long")
    
    # 6. source_doc missing
    if not case.get('source_doc'):
        issues.append("source_doc missing")
    
    # 7. notes missing for ambiguous cases
    if case.get('category') in ['ambiguous', 'trap', 'unanswerable'] and not case.get('notes'):
        issues.append("missing notes for tricky category")
    
    return issues

def find_semantic_duplicates(cases):
    groups = defaultdict(list)
    for idx, case in enumerate(cases):
        key = (case['category'], tuple(sorted(case.get('must_include', []))))
        groups[key].append(idx)
    
    duplicates = {}
    for key, idxs in groups.items():
        if len(idxs) > 1:
            duplicates[key] = idxs
    return duplicates

def main():
    filepath = '/Users/frank/Documents/customer_service_aiagent/rag/eval/golden_set.jsonl'
    cases = load_cases(filepath)
    
    print(f"Total cases: {len(cases)}")
    
    # Separate pdfq and keg
    pdfq_cases = [c for c in cases if c['id'].startswith('pdfq-')]
    keg_cases = [c for c in cases if c['id'].startswith('keg-')]
    other_cases = [c for c in cases if not (c['id'].startswith('pdfq-') or c['id'].startswith('keg-'))]
    
    print(f"pdfq cases: {len(pdfq_cases)}")
    print(f"keg cases: {len(keg_cases)}")
    print(f"other cases: {len(other_cases)}")
    
    # Assess all cases
    low_quality = []
    for case in cases:
        issues = assess_case(case)
        if issues:
            low_quality.append((case['id'], issues))
    
    print("\n=== Low quality cases ===")
    for id, issues in low_quality:
        print(f"{id}: {', '.join(issues)}")
    
    # Semantic duplicates
    print("\n=== Semantic duplicates (same category and must_include) ===")
    dups = find_semantic_duplicates(cases)
    for (cat, must), idxs in dups.items():
        print(f"\nCategory: {cat}, Must include: {must}")
        for idx in idxs:
            case = cases[idx]
            print(f"  {case['id']}: {case['question'][:60]}...")
    
    # Count issues by type
    print("\n=== Summary ===")
    print(f"Total low quality cases: {len(low_quality)}")
    print(f"Total duplicate groups: {len(dups)}")
    
    # Breakdown by issue type
    print("\n=== Issue breakdown ===")
    issue_counts = defaultdict(int)
    for _, issues in low_quality:
        for issue in issues:
            issue_counts[issue] += 1
    for issue, cnt in sorted(issue_counts.items(), key=lambda x: -x[1]):
        print(f"{issue}: {cnt}")
    
    # Recommendations
    print("\n=== Recommendations ===")
    pdfq_low = [id for id, _ in low_quality if id.startswith('pdfq-')]
    if pdfq_low:
        print(f"Consider removing {len(pdfq_low)} pdfq cases for poor ground truth quality.")
        print("Example IDs:", ', '.join(pdfq_low[:5]))
    
    keg_low = [id for id, _ in low_quality if id.startswith('keg-')]
    if keg_low:
        print(f"Review {len(keg_low)} keg cases for issues.")
        print("Example IDs:", ', '.join(keg_low[:5]))
    
    # Show example of poor pdfq cases
    if pdfq_cases:
        sample = pdfq_cases[0]
        print(f"\nSample pdfq case (id: {sample['id']}):")
        print(f"  Question: {sample['question']}")
        print(f"  Ground truth: {sample['ground_truth']}")
        print(f"  Must include: {sample.get('must_include')}")

if __name__ == '__main__':
    main()
