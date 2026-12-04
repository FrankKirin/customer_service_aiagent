import json
from collections import defaultdict

def load_golden_set(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        return [json.loads(line) for line in f]

def main():
    filepath = '/Users/frank/Documents/customer_service_aiagent/rag/eval/golden_set.jsonl'
    cases = load_golden_set(filepath)
    
    # Group by question
    question_groups = defaultdict(list)
    for idx, case in enumerate(cases):
        question_groups[case['question'].strip()].append(idx)
    
    dups = {q: idxs for q, idxs in question_groups.items() if len(idxs) > 1}
    if dups:
        print("Detailed duplicate analysis:")
        for q, idxs in dups.items():
            print(f"\nQuestion: {q}")
            print("-" * 80)
            for idx in idxs:
                case = cases[idx]
                print(f"ID: {case['id']}")
                print(f"Category: {case['category']}")
                print(f"Difficulty: {case['difficulty']}")
                print(f"Ground truth: {case['ground_truth'][:100]}...")
                print(f"Must include: {case.get('must_include', [])}")
                print(f"Must not include: {case.get('must_not_include', [])}")
                print(f"Source doc: {case.get('source_doc', '')}")
                print(f"Notes: {case.get('notes', '')}")
                print()
    else:
        print("No duplicates.")

if __name__ == '__main__':
    main()
