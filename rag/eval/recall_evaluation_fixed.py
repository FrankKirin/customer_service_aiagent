"""
RAG检索召回率评估脚本 - 修复版
修复source_doc为None的问题，并改进评估逻辑
"""
import json
import sys
from pathlib import Path
from typing import List, Dict, Any, Tuple
import traceback

# 添加项目根目录到Python路径，确保能导入rag模块
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from rag.vector_store import VectorStore
    from core.logger import logger
except ImportError as e:
    print(f"导入模块失败: {e}")
    print("请确保在项目根目录下运行，或检查依赖是否安装")
    sys.exit(1)

class RecallEvaluator:
    """RAG检索召回率评估器（修复版）"""
    
    def __init__(self):
        try:
            self.vector_store = VectorStore()
            self.test_cases = []
        except Exception as e:
            print(f"初始化向量存储失败: {e}")
            print("请确保ChromDB服务已启动且配置正确")
            raise
    
    def load_test_cases(self, jsonl_path: str):
        """加载测试用例，过滤掉不适合评估的用例"""
        with open(jsonl_path, 'r', encoding='utf-8') as f:
            for line in f:
                self.test_cases.append(json.loads(line.strip()))
        logger.info(f"加载 {len(self.test_cases)} 个原始测试用例")
        
    def filter_relevant_cases(self) -> List[Dict]:
        """过滤出适合评估的测试用例"""
        relevant_cases = []
        skipped_stats = {
            'unanswerable': 0,
            'missing_source_doc': 0,
            'missing_source_span': 0,
            'other': 0
        }
        
        for case in self.test_cases:
            case_id = case.get('id', 'unknown')
            
            # 1. 跳过不可回答的问题（这些本来就不是测试检索的）
            if not case.get('answerable', True):
                skipped_stats['unanswerable'] += 1
                logger.debug(f"跳过不可回答用例 {case_id}")
                continue
            
            # 2. 跳过没有source_doc的问题（无法确定检索哪个集合）
            source_doc = case.get('source_doc')
            if not source_doc:
                skipped_stats['missing_source_doc'] += 1
                logger.debug(f"跳过无source_doc用例 {case_id}")
                continue
            
            # 3. 跳过没有source_span的问题（无法进行严格匹配）
            source_span = case.get('source_span')
            if not source_span or len(str(source_span).strip()) < 10:
                skipped_stats['missing_source_span'] += 1
                logger.debug(f"跳过无有效source_span用例 {case_id}")
                continue
            
            relevant_cases.append(case)
        
        logger.info(f"过滤后保留 {len(relevant_cases)} 个适合评估的用例")
        logger.info(f"跳过统计: {skipped_stats}")
        return relevant_cases
    
    def _get_collection_name(self, source_doc: str) -> str:
        """根据source_doc判断使用哪个集合（修复None问题）"""
        if not source_doc:
            logger.warning("source_doc为空，默认使用policy")
            return 'policy'
        
        # 转换为小写进行比较
        source_doc_lower = source_doc.lower()
        
        if 'after_sale' in source_doc_lower or source_doc_lower.endswith('.md'):
            return 'policy'
        elif '冰箱通用说明书' in source_doc_lower or source_doc_lower.endswith('.pdf'):
            return 'manual'
        else:
            logger.warning(f"未知文档类型: {source_doc}，默认使用policy")
            return 'policy'
    
    def _lenient_match(self, retrieved_doc: Dict, test_case: Dict) -> bool:
        """宽松匹配：检查文档来源是否一致（修复None问题）"""
        metadata = retrieved_doc.get('metadata', {})
        retrieved_source = metadata.get('source_doc', '')
        expected_source = test_case.get('source_doc', '')
        
        if not retrieved_source or not expected_source:
            return False
        
        # 提取基础文件名（不含路径和扩展名）
        try:
            expected_basename = Path(expected_source).stem.lower()
            retrieved_basename = Path(retrieved_source).stem.lower()
        except (AttributeError, TypeError):
            # 如果路径无效，直接比较原始字符串
            expected_basename = str(expected_source).lower()
            retrieved_basename = str(retrieved_source).lower()
        
        # 允许部分匹配（因为路径可能不同）
        return (expected_basename in retrieved_basename or 
                retrieved_basename in expected_basename)
    
    def _strict_match(self, retrieved_text: str, ground_truth: str) -> bool:
        """严格匹配：检查文本重叠率（优化版）"""
        if not retrieved_text or not ground_truth:
            return False
        
        # 转换为字符串并修剪
        retrieved_text = str(retrieved_text).strip()
        ground_truth = str(ground_truth).strip()
        
        if len(retrieved_text) < 10 or len(ground_truth) < 10:
            return False
        
        # 方法1：直接包含检查（最严格）
        if ground_truth in retrieved_text or retrieved_text in ground_truth:
            return True
        
        # 方法2：关键词重叠检查
        # 提取ground_truth中的关键词语（非停用词）
        # 这里简化：检查是否有足够多的共同词语
        ground_words = set([w for w in ground_truth.split() if len(w) > 1])
        retrieved_words = set([w for w in retrieved_text.split() if len(w) > 1])
        
        if not ground_words:
            return False
        
        # 计算重叠比例
        common_words = ground_words.intersection(retrieved_words)
        overlap_ratio = len(common_words) / len(ground_words)
        
        # 如果重叠率超过40%或至少有3个共同关键词，视为匹配
        if overlap_ratio > 0.4 or len(common_words) >= 3:
            return True
        
        return False
    
    def evaluate_query(self, test_case: Dict, top_k: int = 5) -> Tuple[bool, bool]:
        """评估单个查询的召回情况"""
        question = test_case.get('question', '')
        source_doc = test_case.get('source_doc', '')
        
        if not question or not source_doc:
            return False, False
        
        collection_type = self._get_collection_name(source_doc)
        ground_truth = test_case.get('source_span', '')
        
        try:
            # 执行检索
            if collection_type == 'policy':
                docs = self.vector_store.search_policy_documents(question, top_k=top_k)
            else:  # manual
                docs = self.vector_store.search_manual_documents(question, top_k=top_k)
            
            # 检查是否匹配
            any_lenient_hit = False
            any_strict_hit = False
            
            for doc in docs:
                retrieved_info = {
                    'page_content': doc.page_content,
                    'metadata': doc.metadata or {}
                }
                
                # 宽松匹配
                if self._lenient_match(retrieved_info, test_case):
                    any_lenient_hit = True
                    
                    # 如果宽松匹配成功，再检查严格匹配
                    if self._strict_match(doc.page_content, ground_truth):
                        any_strict_hit = True
                        break  # 一旦找到严格匹配，就可以停止了
            
            return any_lenient_hit, any_strict_hit
            
        except Exception as e:
            logger.error(f"查询失败: {question[:50]}..., 错误: {str(e)[:100]}")
            logger.debug(traceback.format_exc())
            return False, False
    
    def run_evaluation(self, relevant_cases: List[Dict], top_ks: List[int] = [1, 3, 5, 10]):
        """运行完整的召回率评估"""
        results = {}
        
        for top_k in top_ks:
            logger.info(f"评估 top_k={top_k}，共{len(relevant_cases)}个查询")
            total_lenient_hits = 0
            total_strict_hits = 0
            
            # 按集合统计
            collection_stats = {
                'policy': {'total': 0, 'lenient_hits': 0, 'strict_hits': 0},
                'manual': {'total': 0, 'lenient_hits': 0, 'strict_hits': 0}
            }
            
            # 按难度统计
            difficulty_stats = {
                'easy': {'total': 0, 'lenient_hits': 0, 'strict_hits': 0},
                'medium': {'total': 0, 'lenient_hits': 0, 'strict_hits': 0},
                'hard': {'total': 0, 'lenient_hits': 0, 'strict_hits': 0}
            }
            
            # 按类别统计
            category_stats = {}
            
            for idx, test_case in enumerate(relevant_cases, 1):
                if idx % 10 == 0:
                    logger.info(f"处理第 {idx}/{len(relevant_cases)} 个查询")
                
                lenient_hit, strict_hit = self.evaluate_query(test_case, top_k)
                
                # 总统计
                total_lenient_hits += 1 if lenient_hit else 0
                total_strict_hits += 1 if strict_hit else 0
                
                # 集合统计
                collection_type = self._get_collection_name(test_case.get('source_doc', ''))
                if collection_type in collection_stats:
                    collection_stats[collection_type]['total'] += 1
                    if lenient_hit:
                        collection_stats[collection_type]['lenient_hits'] += 1
                    if strict_hit:
                        collection_stats[collection_type]['strict_hits'] += 1
                
                # 难度统计
                difficulty = test_case.get('difficulty', 'medium')
                if difficulty in difficulty_stats:
                    difficulty_stats[difficulty]['total'] += 1
                    if lenient_hit:
                        difficulty_stats[difficulty]['lenient_hits'] += 1
                    if strict_hit:
                        difficulty_stats[difficulty]['strict_hits'] += 1
                
                # 类别统计
                category = test_case.get('category', 'unknown')
                if category not in category_stats:
                    category_stats[category] = {'total': 0, 'lenient_hits': 0, 'strict_hits': 0}
                category_stats[category]['total'] += 1
                if lenient_hit:
                    category_stats[category]['lenient_hits'] += 1
                if strict_hit:
                    category_stats[category]['strict_hits'] += 1
            
            # 计算召回率
            total_cases = len(relevant_cases)
            lenient_recall = total_lenient_hits / total_cases if total_cases > 0 else 0
            strict_recall = total_strict_hits / total_cases if total_cases > 0 else 0
            
            results[top_k] = {
                'total_cases': total_cases,
                'lenient_recall': lenient_recall,
                'strict_recall': strict_recall,
                'collection_stats': collection_stats,
                'difficulty_stats': difficulty_stats,
                'category_stats': category_stats,
                'top_k': top_k
            }
            
            logger.info(f"top_k={top_k} 结果: 宽松召回率={lenient_recall:.2%}, 严格召回率={strict_recall:.2%}")
        
        return results
    
    def print_results(self, results: Dict, relevant_cases_count: int):
        """打印评估结果"""
        print("\n" + "="*70)
        print("RAG检索召回率评估报告（修复版）")
        print(f"评估用例: {relevant_cases_count}个（已过滤掉不适合检索评估的用例）")
        print("="*70)
        
        for top_k in sorted(results.keys()):
            stats = results[top_k]
            print(f"\nTop-{top_k} 召回率:")
            print(f"  宽松匹配召回率: {stats['lenient_recall']:.2%} ({stats['total_cases']}个查询)")
            print(f"  严格匹配召回率: {stats['strict_recall']:.2%} ({stats['total_cases']}个查询)")
            
            print(f"\n  按集合统计:")
            for coll in ['policy', 'manual']:
                coll_stats = stats['collection_stats'][coll]
                if coll_stats['total'] > 0:
                    lenient_rate = coll_stats['lenient_hits'] / coll_stats['total']
                    strict_rate = coll_stats['strict_hits'] / coll_stats['total']
                    print(f"    {coll}: {lenient_rate:.2%} (宽松) / {strict_rate:.2%} (严格) [{coll_stats['total']}个]")
            
            print(f"\n  按难度统计:")
            for diff in ['easy', 'medium', 'hard']:
                diff_stats = stats['difficulty_stats'][diff]
                if diff_stats['total'] > 0:
                    lenient_rate = diff_stats['lenient_hits'] / diff_stats['total']
                    strict_rate = diff_stats['strict_hits'] / diff_stats['total']
                    print(f"    {diff}: {lenient_rate:.2%} (宽松) / {strict_rate:.2%} (严格) [{diff_stats['total']}个]")
            
            # 显示类别统计（只显示有数据的类别）
            print(f"\n  按类别统计（部分）:")
            category_items = list(stats['category_stats'].items())
            category_items.sort(key=lambda x: x[1]['total'], reverse=True)
            for category, cat_stats in category_items[:8]:  # 显示前8个
                if cat_stats['total'] > 0:
                    lenient_rate = cat_stats['lenient_hits'] / cat_stats['total']
                    strict_rate = cat_stats['strict_hits'] / cat_stats['total']
                    print(f"    {category}: {lenient_rate:.2%} (宽松) / {strict_rate:.2%} (严格) [{cat_stats['total']}个]")
        
        print("\n" + "="*70)

def main():
    """主函数"""
    try:
        evaluator = RecallEvaluator()
    except Exception as e:
        print(f"初始化失败，请检查向量数据库配置: {e}")
        return
    
    # 加载测试数据
    project_root = Path(__file__).parent.parent.parent
    test_file = project_root / "rag/eval/golden_set_v1.0.jsonl"
    if not test_file.exists():
        print(f"测试文件不存在: {test_file}")
        return
    
    evaluator.load_test_cases(str(test_file))
    
    # 过滤出适合评估的用例
    relevant_cases = evaluator.filter_relevant_cases()
    
    if not relevant_cases:
        print("没有找到适合评估的测试用例！")
        print("可能原因：")
        print("1. 大部分用例是unanswerable（不可回答）")
        print("2. 用例缺少source_doc或source_span字段")
        print("3. 测试数据格式不符合预期")
        return
    
    # 运行评估
    print(f"开始运行RAG检索召回率评估，使用{len(relevant_cases)}个有效测试用例...")
    
    # 先测试单个用例以确保基本功能正常
    print("\n测试单个查询...")
    if relevant_cases:
        test_case = relevant_cases[0]
        print(f"测试用例: {test_case.get('question')[:60]}...")
        lenient_hit, strict_hit = evaluator.evaluate_query(test_case, top_k=5)
        print(f"结果: 宽松匹配={lenient_hit}, 严格匹配={strict_hit}")
    
    # 运行完整评估
    results = evaluator.run_evaluation(relevant_cases, top_ks=[1, 3, 5, 10])
    
    # 打印结果
    evaluator.print_results(results, len(relevant_cases))
    
    # 保存结果到文件
    output_file = project_root / "rag/eval/recall_results_fixed.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump({
            'evaluation_date': str(Path(__file__).name),
            'relevant_cases_count': len(relevant_cases),
            'results': results
        }, f, ensure_ascii=False, indent=2)
    print(f"\n详细结果已保存到: {output_file}")
    
    # 生成失败案例分析
    print("\n生成失败案例分析...")
    analyze_failures(evaluator, relevant_cases)

def analyze_failures(evaluator: RecallEvaluator, relevant_cases: List[Dict]):
    """分析召回失败的案例"""
    failures = []
    
    # 检查top-5的严格匹配失败案例
    for test_case in relevant_cases:
        lenient_hit, strict_hit = evaluator.evaluate_query(test_case, top_k=5)
        if not strict_hit:
            failures.append({
                'id': test_case.get('id'),
                'question': test_case.get('question'),
                'source_doc': test_case.get('source_doc'),
                'difficulty': test_case.get('difficulty'),
                'category': test_case.get('category'),
                'lenient_match': lenient_hit,
                'expected_answer_preview': str(test_case.get('source_span', ''))[:100]
            })
    
    if failures:
        print(f"\n发现 {len(failures)} 个严格匹配失败案例（共{len(relevant_cases)}个）:")
        
        # 按失败原因分组
        lenient_hit_failures = [f for f in failures if f['lenient_match']]
        lenient_miss_failures = [f for f in failures if not f['lenient_match']]
        
        print(f"  - 宽松匹配成功但严格匹配失败: {len(lenient_hit_failures)}个")
        print(f"  - 宽松匹配也失败: {len(lenient_miss_failures)}个")
        
        # 显示一些典型案例
        print(f"\n典型案例分析:")
        if lenient_hit_failures:
            print(f"\n1. 宽松匹配成功但严格匹配失败（可能检索到了相关文档，但不是正确答案片段）:")
            for fail in lenient_hit_failures[:3]:
                print(f"   ID: {fail['id']}")
                print(f"   问题: {fail['question'][:60]}...")
                print()
        
        if lenient_miss_failures:
            print(f"\n2. 宽松匹配也失败（可能检索到了错误的文档或没有检索到相关文档）:")
            for fail in lenient_miss_failures[:3]:
                print(f"   ID: {fail['id']}")
                print(f"   问题: {fail['question'][:60]}...")
                print(f"   文档: {fail['source_doc']}")
                print()
        
        # 保存失败案例
        failures_file = test_file.parent / "recall_failures_fixed.json"
        with open(failures_file, 'w', encoding='utf-8') as f:
            json.dump({
                'total_failures': len(failures),
                'lenient_hit_failures': len(lenient_hit_failures),
                'lenient_miss_failures': len(lenient_miss_failures),
                'failures': failures
            }, f, ensure_ascii=False, indent=2)
        print(f"\n失败案例详情已保存到: {failures_file}")

if __name__ == "__main__":
    # 设置日志级别，避免过多输出
    import logging
    logging.getLogger().setLevel(logging.WARNING)
    
    main()
