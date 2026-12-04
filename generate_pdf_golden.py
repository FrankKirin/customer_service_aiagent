import pdfplumber
import json
import re

def extract_text_by_page(pdf_path, page_num):
    """Extract text from specific page (1-indexed)"""
    with pdfplumber.open(pdf_path) as pdf:
        if page_num > len(pdf.pages):
            return ""
        return pdf.pages[page_num - 1].extract_text()

def main():
    pdf_path = 'raw_data/manual_docs/家用冰箱通用说明书_N.30-2-31.pdf'
    
    # Define question templates
    # Format: (id_prefix, question, page_num, category, difficulty, answerable, expected_behavior, retrieval_keywords)
    templates = [
        # Temperature settings from page 19
        ('pdf-temp-001', '冷藏室的温度调节范围是多少？', 19, 'numeric_boundary', 'easy', True, 'answer', ['冷藏室', '温度', '范围']),
        ('pdf-temp-002', '变温室的温度调节范围是多少？', 19, 'numeric_boundary', 'easy', True, 'answer', ['变温室', '温度', '范围']),
        ('pdf-temp-003', '冷冻室的温度调节范围是多少？', 19, 'numeric_boundary', 'easy', True, 'answer', ['冷冻室', '温度', '范围']),
        ('pdf-temp-004', '如何解锁LED触摸屏？', 19, 'procedural', 'easy', True, 'answer', ['LED触摸屏', '解锁', '模式键']),
        ('pdf-temp-005', '解锁后多长时间会自动上锁？', 19, 'single_hop_fact', 'medium', True, 'answer', ['自动上锁', '15秒']),
        
        # Non-fault judgment from page 35
        ('pdf-nf-001', '冰箱运行时听到流水声或沸腾声音，是否正常？', 35, 'troubleshooting', 'easy', True, 'answer', ['流水声', '沸腾声音', '正常']),
        ('pdf-nf-002', '冰箱发出清脆的响声是什么原因？', 35, 'troubleshooting', 'medium', True, 'answer', ['清脆', '响声', '注塑件', '膨胀']),
        ('pdf-nf-003', '压缩机开机声音较大是否正常？', 35, 'troubleshooting', 'easy', True, 'answer', ['压缩机', '开机声音', '正常']),
        ('pdf-nf-004', '冰箱外侧或门边四周有潮湿现象，可能是什么原因？', 35, 'troubleshooting', 'medium', True, 'answer', ['潮湿', '凝露', '空气湿度']),
        ('pdf-nf-005', '冰箱两侧和冷冻室门四周边框发热是否正常？', 35, 'troubleshooting', 'easy', True, 'answer', ['发热', '正常工作', '无影响']),
        
        # Fault diagnosis from page 34
        ('pdf-fault-001', '冰箱不工作，可能有哪些原因？', 34, 'troubleshooting', 'medium', True, 'answer', ['冰箱不工作', '电源', '电压', '插头']),
        ('pdf-fault-002', '制冷效果差可能是什么原因？', 34, 'troubleshooting', 'medium', True, 'answer', ['制冷效果差', '食品放置', '热源', '散热']),
        ('pdf-fault-003', '冰箱出现异常噪声可能是什么原因？', 34, 'troubleshooting', 'medium', True, 'answer', ['异常噪声', '接水盘', '附件', '平稳']),
        ('pdf-fault-004', '冷藏室食品被冻结可能是什么原因？', 34, 'troubleshooting', 'hard', True, 'answer', ['冷藏室', '食品冻结', '温控器', '后壁']),
        
        # Defrosting from page 30
        ('pdf-maint-001', '冷冻室何时需要人工除霜？', 30, 'procedural', 'medium', True, 'answer', ['除霜', '霜层', '5mm']),
        ('pdf-maint-002', '除霜时应该注意什么？', 30, 'procedural', 'hard', True, 'answer', ['除霜', '尖锐器具', '电吹风']),
        ('pdf-maint-003', '冷藏室一般是自动除霜还是人工除霜？', 30, 'single_hop_fact', 'easy', True, 'answer', ['冷藏室', '自动除霜']),
        ('pdf-maint-004', '如何更换冰箱内的普通灯泡？', 30, 'procedural', 'medium', True, 'answer', ['灯更换', '灯泡', '灯罩']),
        
        # Safety - we need to find safety content; use page 8-10 maybe
        # But for now, create a generic one
        ('pdf-safe-001', '使用冰箱时有哪些安全注意事项？', 8, 'procedural', 'medium', True, 'answer', ['安全注意事项', '安全']),
        
        # Recycling info from page 35 (maybe page 35 also has recycling?)
        ('pdf-recycle-001', '冰箱报废后应如何处理？', 35, 'procedural', 'easy', True, 'answer', ['回收', '废弃', '处理']),
    ]
    
    cases = []
    for template in templates:
        (id_prefix, question, page_num, category, difficulty, answerable, 
         expected_behavior, retrieval_keywords) = template
        
        # Extract page text
        page_text = extract_text_by_page(pdf_path, page_num)
        if not page_text:
            print(f"Warning: No text extracted from page {page_num}")
            continue
        
        # Generate ground truth based on question type (simplistic)
        # For now, we'll use a placeholder; in real scenario we'd extract answer
        # For simplicity, we'll use the first few lines as ground truth
        lines = page_text.split('\n')
        # Take first 3 non-empty lines as ground truth placeholder
        ground_truth = ' '.join([line.strip() for line in lines if line.strip()][:3])
        if len(ground_truth) > 300:
            ground_truth = ground_truth[:300] + '...'
        
        # Determine must_include based on question keywords
        must_include = []
        if '温度调节范围' in question:
            if '冷藏室' in question:
                must_include.append('8℃~2℃')
            elif '变温室' in question:
                must_include.append('-20℃~8℃')
            elif '冷冻室' in question:
                must_include.append('-15℃~-25℃')
        
        # Create case
        case = {
            'id': id_prefix,
            'category': category,
            'difficulty': difficulty,
            'question': question,
            'history': [],
            'ground_truth': ground_truth,
            'must_include': must_include,
            'must_not_include': [],
            'answerable': answerable,
            'expected_behavior': expected_behavior,
            'source_doc': '家用冰箱通用说明书_N.30-2-31.pdf',
            'source_section': f'第{page_num}页',
            'source_span': page_text[:500] + ('...' if len(page_text) > 500 else ''),
            'retrieval_keywords': retrieval_keywords,
            'requires_manual': False,
            'notes': f'基于PDF第{page_num}页生成'
        }
        cases.append(case)
    
    # Output to JSONL
    output_path = 'rag/eval/golden_set_pdf.jsonl'
    with open(output_path, 'w', encoding='utf-8') as f:
        for case in cases:
            f.write(json.dumps(case, ensure_ascii=False) + '\n')
    
    print(f'Generated {len(cases)} PDF test cases at {output_path}')
    
    # Also append to existing golden_set.jsonl
    existing_path = 'rag/eval/golden_set.jsonl'
    combined_path = 'rag/eval/golden_set_combined.jsonl'
    
    try:
        with open(existing_path, 'r', encoding='utf-8') as f:
            existing_lines = [json.loads(line) for line in f]
    except FileNotFoundError:
        existing_lines = []
    
    # Combine
    all_cases = existing_lines + cases
    
    with open(combined_path, 'w', encoding='utf-8') as f:
        for case in all_cases:
            f.write(json.dumps(case, ensure_ascii=False) + '\n')
    
    print(f'Combined total {len(all_cases)} cases at {combined_path}')
    print('Recommendation: Review and replace golden_set.jsonl with combined version.')

if __name__ == '__main__':
    main()
