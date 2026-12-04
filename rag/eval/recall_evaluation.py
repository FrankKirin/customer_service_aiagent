"""
RAG检索召回率评估脚本
评估向量数据库在top-k检索中召回正确答案片段的能力
"""
import json
import sys
from pathlib import Path
from typing import List, Dict, Any, Tuple
import numpy as np

# 添加项目根目录到Python路径，确保能导入rag模块
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from rag.vector_store import get_vector_store_manager
    from core.logger import logger
except ImportError as e:
    print(f"导入模块失败: {e}")
    print("请确保在项目根目录下运行，或检查依赖是否安装")
    sys.exit(1)

class RecallEvaluator:
    """RAG检索召回率评估器"""
    
    def __init__(self):
        try:
            self.vector_store = get_vector_store_manager()
            self.test_cases = []
        except Exception as e:
            print(f"初始化向量存储失败: {e}")
            print("请确保ChromDB服务已启动且配置正确")
            raise
    
    def load_test_cases(self, jsonl_path: str):
        """加载测试用例"""
        with open(jsonl_path, 'r', encoding='utf-8') as f:
            for line in f:
                self.test_cases.append(json.loads(line.strip()))
        logger.info(f"加载 {len(self.test_cases)} 个测试用例")
        
    def _get_collection_name(self, source_doc: str) -> str:
        """根据source_doc判断使用哪个集合"""
        if 'after_sale' in source_doc or source_doc.endswith('.md'):
            return 'policy'
        elif '冰箱通用说明书' in source_doc or source_doc.endswith('.pdf'):
            return 'manual'
        else:
            logger.warning(f"未知文档类型: {source_doc}，默认使用policy")
            return 'policy'
    
    def _lenient_match(self, retrieved_doc: Dict, test_case: Dict) -> bool:
        """宽松匹配：检查文档来源是否一致"""
        metadata = retrieved_doc.get('metadata', {})
        retrieved_source = metadata.get('source_doc', '')
        expected_source = test_case.get('source_doc', '')
        
        # 文档名匹配（不要求完全一致，允许路径差异）
        if not retrieved_source or not expected_source:
            return False
            
        expected_basename = Path(expected_source).stem.lower()
        retrieved_basename = Path(retrieved_source).stem.lower()
        
        return (expected_basename in retrieved_basename or 
                retrieved_basename in expected_basename)
    
    def _strict_match(self, retrieved_doc: Dict, test_case: Dict) -> bool:
        """严格匹配：检查文本重叠率"""
        retrieved_text = retrieved_doc.get('page_content', '')
        ground_truth = test_case.get('source_span', '')
        
        if not retrieved_text or not ground_truth:
            return False
        
        # 简化版重叠率计算
        ground_truth_words = set(ground_truth.split())
        retrieved_words = set(retrieved_text.split())
        
        if not ground_truth_words:
            return False
            
        # 计算Jaccard相似度
        intersection = ground_truth_words.intersection(retrieved_words)
        union = ground_truth_words.union(retrieved_words)
        
        if not union:
            return False
            
        similarity = len(intersection) / len(union)
        return similarity > 0.3  # 30%相似度视为匹配
    
    def evaluate_query(self, test_case: Dict, top_k: int = 5) -> Tuple[bool, bool]:
        """评估单个查询的召回情况"""
        question = test_case.get('question', '')
        source_doc = test_case.get('source_doc', '')
        
        if not question:
            return False, False
        
        if not source_doc:
            print("source_doc为None, 程序报错退出")
            raise

        collection_type = self._get_collection_name(source_doc)
        
        try:
            # 执行检索
            if collection_type == 'policy':
                docs = self.vector_store.search_policy_documents(question, top_k=top_k)
            else:  # manual
                docs = self.vector_store.search_manual_documents(question, top_k=top_k)
            
            # 转换为字典列表以便处理
            retrieved_docs = []
            for doc in docs:
                retrieved_docs.append({
                    'page_content': doc.page_content,
                    'metadata': doc.metadata or {}
                })
            
            # 检查是否匹配
            lenient_hit = any(self._lenient_match(doc, test_case) for doc in retrieved_docs)
            strict_hit = any(self._strict_match(doc, test_case) for doc in retrieved_docs)
            
            return lenient_hit, strict_hit
            
        except Exception as e:
            logger.error(f"查询失败: {question}, 错误: {e}")
            return False, False
    
    def run_evaluation(self, top_ks: List[int] = [1, 3, 5, 10]):
        """运行完整的召回率评估"""
        results = {}
        
        for top_k in top_ks:
            logger.info(f"评估 top_k={top_k}")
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
            
            for idx, test_case in enumerate(self.test_cases, 1):
                if idx % 10 == 0:
                    logger.info(f"处理第 {idx}/{len(self.test_cases)} 个查询")
                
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
            
            # 计算召回率
            total_cases = len(self.test_cases)
            lenient_recall = total_lenient_hits / total_cases if total_cases > 0 else 0
            strict_recall = total_strict_hits / total_cases if total_cases > 0 else 0
            
            results[top_k] = {
                'total_cases': total_cases,
                'lenient_recall': lenient_recall,
                'strict_recall': strict_recall,
                'collection_stats': collection_stats,
                'difficulty_stats': difficulty_stats
            }
            
            logger.info(f"top_k={top_k} 结果: 宽松召回率={lenient_recall:.2%}, 严格召回率={strict_recall:.2%}")
        
        return results
    
    def print_results(self, results: Dict):
        """打印评估结果"""
        print("\n" + "="*60)
        print("RAG检索召回率评估报告")
        print("="*60)
        
        for top_k, stats in results.items():
            print(f"\nTop-{top_k} 召回率:")
            print(f"  宽松匹配召回率: {stats['lenient_recall']:.2%} ({stats['total_cases']}个查询)")
            print(f"  严格匹配召回率: {stats['strict_recall']:.2%} ({stats['total_cases']}个查询)")
            
            print(f"\n  按集合统计:")
            for coll, coll_stats in stats['collection_stats'].items():
                if coll_stats['total'] > 0:
                    lenient_rate = coll_stats['lenient_hits'] / coll_stats['total']
                    strict_rate = coll_stats['strict_hits'] / coll_stats['total']
                    print(f"    {coll}: {lenient_rate:.2%} (宽松) / {strict_rate:.2%} (严格) [{coll_stats['total']}个]")
            
            print(f"\n  按难度统计:")
            for diff, diff_stats in stats['difficulty_stats'].items():
                if diff_stats['total'] > 0:
                    lenient_rate = diff_stats['lenient_hits'] / diff_stats['total']
                    strict_rate = diff_stats['strict_hits'] / diff_stats['total']
                    print(f"    {diff}: {lenient_rate:.2%} (宽松) / {strict_rate:.2%} (严格) [{diff_stats['total']}个]")
        
        print("\n" + "="*60)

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
    
    # 运行评估
    print("开始运行RAG检索召回率评估...")
    results = evaluator.run_evaluation(top_ks=[1, 3, 5, 10])
    
    # 打印结果
    evaluator.print_results(results)
    
    # 保存结果到文件
    output_file = project_root / "rag/eval/recall_results.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n详细结果已保存到: {output_file}")
    
    # 生成失败案例分析
    print("\n生成失败案例分析...")
    analyze_failures(evaluator, results, test_file)

def analyze_failures(evaluator: RecallEvaluator, results: Dict, test_file: Path):
    """分析召回失败的案例"""
    failures = []
    
    with open(test_file, 'r', encoding='utf-8') as f:
        test_cases = [json.loads(line) for line in f]
    
    # 检查top-5的严格匹配失败案例
    for test_case in test_cases:
        lenient_hit, strict_hit = evaluator.evaluate_query(test_case, top_k=5)
        if not strict_hit:
            failures.append({
                'id': test_case.get('id'),
                'question': test_case.get('question'),
                'source_doc': test_case.get('source_doc'),
                'difficulty': test_case.get('difficulty'),
                'lenient_match': lenient_hit,
                'category': test_case.get('category')
            })
    
    if failures:
        print(f"\n发现 {len(failures)} 个严格匹配失败案例:")
        for fail in failures[:10]:  # 显示前10个
            print(f"  ID: {fail['id']}, 问题: {fail['question'][:50]}...")
            print(f"     文档类型: {fail['source_doc']}, 宽松匹配: {fail['lenient_match']}")
            print()
        
        # 保存失败案例
        failures_file = test_file.parent / "recall_failures.json"
        with open(failures_file, 'w', encoding='utf-8') as f:
            json.dump(failures, f, ensure_ascii=False, indent=2)
        print(f"失败案例详情已保存到: {failures_file}")

if __name__ == "__main__":
    main()
