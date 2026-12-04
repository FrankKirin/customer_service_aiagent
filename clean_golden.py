import json
import re

def is_low_quality(case):
    # Remove all pdfq- cases
    if case['id'].startswith('pdfq-'):
        return True
    # Additional low quality checks
    gt = case.get('ground_truth', '')
    if re.match(r'根据第\d+页', gt):
        return True
    if '某个模式' in gt:
        return True
    # Optionally remove keg cases with missing source_doc? Keep them.
    return False

def main():
    input_path = '/Users/frank/Documents/customer_service_aiagent/rag/eval/golden_set.jsonl'
    output_path = '/Users/frank/Documents/customer_service_aiagent/rag/eval/golden_set_clean.jsonl'
    backup_path = '/Users/frank/Documents/customer_service_aiagent/rag/eval/golden_set_backup.jsonl'
    
    # Read all cases
    with open(input_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Backup original
    import shutil
    shutil.copy2(input_path, backup_path)
    print(f"Backup created at {backup_path}")
    
    kept = []
    removed = []
    for line in lines:
        case = json.loads(line)
        if is_low_quality(case):
            removed.append(case['id'])
        else:
            kept.append(line.strip())
    
    # Write cleaned file
    with open(output_path, 'w', encoding='utf-8') as f:
        for line in kept:
            f.write(line + '\n')
    
    print(f"Removed {len(removed)} cases: {removed}")
    print(f"Kept {len(kept)} cases.")
    print(f"Cleaned file written to {output_path}")
    
    # Optionally replace original (uncomment if you want to overwrite)
    # shutil.copy2(output_path, input_path)
    # print("Original file replaced with cleaned version.")

if __name__ == '__main__':
    main()
