import json
from collections import defaultdict

def load_golden_set(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        return [json.loads(line) for line in f]

def find_duplicates(cases):
    # Group by question (exact match)
    question_groups = defaultdict(list)
    for idx, case in enumerate(cases):
        question_groups[case['question'].strip()].append(idx)
    
    duplicates = {q: idxs for q, idxs in question_groups.items() if len(idxs) > 1}
    return duplicates

def find_similar_by_category(cases):
    # Group by category and ground_truth (or must_include)
    category_groups = defaultdict(list)
    for idx, case in enumerate(cases):
        key = (case['category'], tuple(sorted(case.get('must_include', []))))
        category_groups[key].append(idx)
    
    similar = {k: idxs for k, idxs in category_groups.items() if len(idxs) > 1}
    return similar

def assess_quality(case):
    # Define low quality criteria
    issues = []
    
    # 1. Missing required fields
    required = ['id', 'question', 'ground_truth', 'category', 'difficulty', 'answerable']
    for field in required:
        if field not in case:
            issues.append(f"Missing field: {field}")
    
    # 2. Very short ground truth (less than 2 characters) or empty
    gt = case.get('ground_truth', '')
    if len(gt.strip()) < 2:
        issues.append(f"Ground truth too short: '{gt}'")
    
    # 3. Question too short or unclear
    q = case.get('question', '')
    if len(q.strip()) < 3:
        issues.append(f"Question too short: '{q}'")
    
    # 4. Must_include empty for answerable questions
    if case.get('answerable', True) and not case.get('must_include'):
        issues.append("Answerable but must_include empty")
    
    # 5. Category not in standard list? We'll skip for now
    
    return issues

def main():
    filepath = '/Users/frank/Documents/customer_service_aiagent/rag/eval/golden_set.jsonl'
    cases = load_golden_set(filepath)
    print(f"Total cases: {len(cases)}")
    
    # Duplicates by exact question
    dups = find_duplicates(cases)
    if dups:
        print("\n=== Exact duplicate questions ===")
        for q, idxs in dups.items():
            print(f"Question: {q[:80]}...")
            for idx in idxs:
                case = cases[idx]
                print(f"  ID: {case['id']}, Category: {case['category']}")
    else:
        print("\nNo exact duplicate questions.")
    
    # Similar by category and must_include
    similar = find_similar_by_category(cases)
    if similar:
        print("\n=== Similar cases (same category and must_include) ===")
        for (cat, must), idxs in similar.items():
            print(f"Category: {cat}, Must_include: {must}")
            for idx in idxs:
                case = cases[idx]
                print(f"  ID: {case['id']}, Question: {case['question'][:60]}...")
    else:
        print("\nNo similar cases by category and must_include.")
    
    # Quality assessment
    print("\n=== Quality assessment ===")
    low_quality = []
    for case in cases:
        issues = assess_quality(case)
        if issues:
            low_quality.append((case['id'], issues))
    
    if low_quality:
        for id, issues in low_quality:
            print(f"ID {id}:")
            for issue in issues:
                print(f"  - {issue}")
    else:
        print("All cases pass basic quality checks.")
    
    # Output summary
    print(f"\nSummary:")
    print(f"Total cases: {len(cases)}")
    print(f"Exact duplicates: {sum(len(idxs) for idxs in dups.values())} cases involved")
    print(f"Similar cases: {sum(len(idxs) for idxs in similar.values())} cases involved")
    print(f"Low quality cases: {len(low_quality)}")

if __name__ == '__main__':
    main()
