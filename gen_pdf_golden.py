import json

def generate_pdf_cases():
    cases = []
    
    # Helper to create case
    def add_case(case_id, category, difficulty, question, ground_truth, must_include, 
                 must_not_include, page, retrieval_keywords, notes=''):
        case = {
            'id': case_id,
            'category': category,
            'difficulty': difficulty,
            'question': question,
            'history': [],
            'ground_truth': ground_truth,
            'must_include': must_include,
            'must_not_include': must_not_include,
            'answerable': True,
            'expected_behavior': 'answer',
            'source_doc': '家用冰箱通用说明书_N.30-2-31.pdf',
            'source_section': f'第{page}页',
            'source_span': '',  # Will fill later if needed
            'retrieval_keywords': retrieval_keywords,
            'requires_manual': False,
            'notes': notes
        }
        cases.append(case)
    
    # Temperature settings (page 19)
    add_case(
        'pdf-temp-001', 'numeric_boundary', 'easy',
        '冷藏室的温度调节范围是多少？',
        '冷藏温度可在8℃~2℃之间连续循环调节。',
        ['8℃~2℃'], [], 19,
        ['冷藏室', '温度', '范围']
    )
    add_case(
        'pdf-temp-002', 'numeric_boundary', 'easy',
        '变温室的温度调节范围是多少？',
        '变温温度可在-20℃~8℃之间连续循环调节。',
        ['-20℃~8℃'], [], 19,
        ['变温室', '温度', '范围']
    )
    add_case(
        'pdf-temp-003', 'numeric_boundary', 'easy',
        '冷冻室的温度调节范围是多少？',
        '冷冻温度可在-15℃~-25℃之间连续循环调节。',
        ['-15℃~-25℃'], [], 19,
        ['冷冻室', '温度', '范围']
    )
    add_case(
        'pdf-temp-004', 'procedural', 'easy',
        '如何解锁LED触摸屏？',
        '按住模式键（解锁键）约3秒以上，蜂鸣器响一声，锁图标熄灭，按键解锁。',
        ['模式键', '3秒', '解锁'], [], 19,
        ['LED触摸屏', '解锁', '模式键']
    )
    add_case(
        'pdf-temp-005', 'single_hop_fact', 'medium',
        '解锁后多长时间会自动上锁？',
        '解锁后，无任何按键操作约15秒后自动上锁。',
        ['15秒', '自动上锁'], [], 19,
        ['自动上锁', '15秒']
    )
    
    # Non-fault judgment (page 35)
    add_case(
        'pdf-nf-001', 'troubleshooting', 'easy',
        '冰箱运行时听到流水声或沸腾声音，是否正常？',
        '是正常现象，流水声或沸腾声音是制冷剂在管路内流动的正常声音，停机时也会出现。',
        ['流水声', '沸腾声音', '正常'], [], 35,
        ['流水声', '沸腾声音', '正常']
    )
    add_case(
        'pdf-nf-002', 'troubleshooting', 'medium',
        '冰箱发出清脆的响声是什么原因？',
        '清脆的响声是冰箱内注塑件膨胀或收缩时发出的声响。',
        ['清脆', '响声', '注塑件', '膨胀', '收缩'], [], 35,
        ['清脆', '响声', '注塑件']
    )
    add_case(
        'pdf-nf-003', 'troubleshooting', 'easy',
        '压缩机开机声音较大是否正常？',
        '正常，压缩机运转会有电机声音，开、关机时稍大，属正常现象。',
        ['压缩机', '开机声音', '正常'], [], 35,
        ['压缩机', '开机声音', '正常']
    )
    add_case(
        'pdf-nf-004', 'troubleshooting', 'medium',
        '冰箱外侧或门边四周有潮湿现象，可能是什么原因？',
        '梅雨季节等空气湿度过大时会有轻微凝露现象，这与冰水杯子表面附有水滴的道理相同。',
        ['潮湿', '凝露', '空气湿度'], [], 35,
        ['潮湿', '凝露', '空气湿度']
    )
    add_case(
        'pdf-nf-005', 'troubleshooting', 'easy',
        '冰箱两侧和冷冻室门四周边框发热是否正常？',
        '正常，开机运转和夏天后背发热的感觉会明显，这个冰箱在正常工作，对箱内食品毫无影响。',
        ['发热', '正常工作', '无影响'], [], 35,
        ['发热', '正常工作']
    )
    
    # Fault diagnosis (page 34)
    add_case(
        'pdf-fault-001', 'troubleshooting', 'medium',
        '冰箱不工作，可能有哪些原因？',
        '可能原因包括：电源是否接通，电压是否过低，插头是否插牢；温控器旋钮是否在“0”档位；温控器旋钮上的档位数字是否调的太小。',
        ['电源', '电压', '插头', '温控器', '0档'], [], 34,
        ['冰箱不工作', '电源', '温控器']
    )
    add_case(
        'pdf-fault-002', 'troubleshooting', 'medium',
        '制冷效果差可能是什么原因？',
        '可能原因包括：食品是否放置过多、过于拥挤；是否放入热的食品过多；门的关闭是否过于频繁；冰箱是否受日光直射过近处有热源；冰箱周围有无散热空间。',
        ['食品放置', '热食品', '门关闭', '日光直射', '散热空间'], [], 34,
        ['制冷效果差', '食品放置', '热源']
    )
    add_case(
        'pdf-fault-003', 'troubleshooting', 'medium',
        '冰箱出现异常噪声可能是什么原因？',
        '可能原因包括：压缩机上的接水盘是否脱落；压缩机室内制冷管路是否互碰；冰箱是否碰到墙壁或其他物体；地面是否平坦，冰箱放置是否平稳；冰箱附件是否放在正确位置。',
        ['接水盘', '制冷管路', '墙壁', '地面平坦', '附件位置'], [], 34,
        ['异常噪声', '接水盘', '地面平坦']
    )
    add_case(
        'pdf-fault-004', 'troubleshooting', 'hard',
        '冷藏室食品被冻结可能是什么原因？',
        '可能原因包括：温控器旋钮上的档位数字是否调的太大；箱门是否未关好或门封条有损伤、变形；是否含水量较多的食物太靠近后壁；冰箱外部通风不良，冷凝器散热不充分。',
        ['温控器档位', '箱门未关好', '门封条', '食物靠近后壁', '通风不良'], [], 34,
        ['冷藏室', '食品冻结', '温控器']
    )
    
    # Maintenance (page 30)
    add_case(
        'pdf-maint-001', 'procedural', 'medium',
        '冷冻室何时需要人工除霜？',
        '霜层达到5mm以上时，应及时除霜。',
        ['5mm', '除霜'], [], 30,
        ['除霜', '霜层', '5mm']
    )
    add_case(
        'pdf-maint-002', 'procedural', 'hard',
        '除霜时应该注意什么？',
        '切勿用尖锐锋利的器具或用电吹风直接加热，以免对冷冻室壁面造成损坏。除了制造商推荐的方式外，不得使用机械设备或其他方式加速除霜过程。',
        ['尖锐器具', '电吹风', '加速除霜'], [], 30,
        ['除霜', '尖锐器具', '电吹风']
    )
    add_case(
        'pdf-maint-003', 'single_hop_fact', 'easy',
        '冷藏室一般是自动除霜还是人工除霜？',
        '冷藏室一般为自动化霜。',
        ['自动化霜'], [], 30,
        ['冷藏室', '自动除霜']
    )
    add_case(
        'pdf-maint-004', 'procedural', 'medium',
        '如何更换冰箱内的普通灯泡？',
        '首先拔下电源插头，用力往外抽出灯罩，逆时针旋出旧灯泡，换上新灯泡，最后将温控罩托上即可。',
        ['拔下电源插头', '抽出灯罩', '旋出旧灯泡', '换上新灯泡'], [], 30,
        ['灯更换', '灯泡', '灯罩']
    )
    
    # Safety (page 35, notes section)
    add_case(
        'pdf-safe-001', 'procedural', 'medium',
        '使用冰箱时有哪些安全注意事项？',
        '冰箱使用的电源必须与铭牌上标定的电源一致，并单独使用标准三孔插座（10A以上），插座必须接地。',
        ['电源', '铭牌', '三孔插座', '接地'], [], 35,
        ['安全注意事项', '电源', '插座']
    )
    add_case(
        'pdf-safe-002', 'procedural', 'medium',
        '冰箱顶部可以放置重物或加热器具吗？',
        '不可以。冰箱顶部不要放置重物，也不要放置热水壶，电炉、调压器、点燃的蜡烛等加热器具。',
        ['不要放置重物', '不要放置加热器具'], [], 35,
        ['冰箱顶部', '重物', '加热器具']
    )
    
    # Recycling (page 35, earlier part)
    add_case(
        'pdf-recycle-001', 'procedural', 'easy',
        '冰箱报废后应如何处理？',
        '本产品超过使用期限或经过维修无法正常工作后，不应随意丢弃，请交由有废弃电器电子产品处理资格的企业处理。',
        ['废弃', '处理', '企业处理'], [], 35,
        ['回收', '废弃', '处理']
    )
    
    # Unanswerable question (outside scope)
    add_case(
        'pdf-unans-001', 'unanswerable', 'hard',
        '冰箱的能效等级是多少？',
        '文档未提供具体能效等级信息，建议查阅产品铭牌或联系厂家。',
        [], [], 35,
        ['能效等级'], 
        notes='文档未包含此信息，测试模型拒绝回答的能力'
    )
    
    return cases

def main():
    # Generate PDF cases
    pdf_cases = generate_pdf_cases()
    
    # Load existing golden set (keg-AS-*)
    existing_path = 'rag/eval/golden_set.jsonl'
    try:
        with open(existing_path, 'r', encoding='utf-8') as f:
            existing = [json.loads(line) for line in f]
    except FileNotFoundError:
        existing = []
    
    # Combine
    all_cases = existing + pdf_cases
    
    # Write back to golden_set.jsonl
    with open(existing_path, 'w', encoding='utf-8') as f:
        for case in all_cases:
            f.write(json.dumps(case, ensure_ascii=False) + '\n')
    
    print(f'Added {len(pdf_cases)} PDF test cases.')
    print(f'Total cases now: {len(all_cases)}')
    print(f'Updated {existing_path}')

if __name__ == '__main__':
    main()
