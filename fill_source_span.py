import json
import pdfplumber

def main():
    pdf_path = 'raw_data/manual_docs/家用冰箱通用说明书_N.30-2-31.pdf'
    golden_path = 'rag/eval/golden_set.jsonl'
    
    # Load cases
    with open(golden_path, 'r', encoding='utf-8') as f:
        cases = [json.loads(line) for line in f]
    
    # Open PDF once
    pdf = pdfplumber.open(pdf_path)
    pages_cache = {}
    
    updated = 0
    for case in cases:
        if not case['id'].startswith('pdf-'):
            continue
        # Extract page number from source_section
        section = case.get('source_section', '')
        page_num = None
        if section.startswith('第') and '页' in section:
            try:
                page_num = int(section[1:section.index('页')])
            except:
                pass
        if not page_num:
            # fallback to page field if present
            page_num = case.get('page')
        if not page_num:
            continue
        
        # Get page text
        if page_num not in pages_cache:
            try:
                text = pdf.pages[page_num - 1].extract_text()
                pages_cache[page_num] = text
            except:
                pages_cache[page_num] = ''
        
        text = pages_cache[page_num]
        # Truncate to first 1000 chars
        if text:
            case['source_span'] = text[:1000] + ('...' if len(text) > 1000 else '')
            updated += 1
    
    pdf.close()
    
    # Write back
    with open(golden_path, 'w', encoding='utf-8') as f:
        for case in cases:
            f.write(json.dumps(case, ensure_ascii=False) + '\n')
    
    print(f'Updated source_span for {updated} PDF cases.')

if __name__ == '__main__':
    main()
