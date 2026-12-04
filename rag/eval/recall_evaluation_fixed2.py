"""
RAG检索召回率评估脚本 - 修复版2
修复导入问题和source_doc为None的问题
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
    # 检查实际的类名
    from rag.vector_store import VectorStoreManager
    VectorStore = VectorStoreManager  # 使用别名保持兼容
    from core.logger import logger
except ImportError as e:
    print(f"导入模块失败: {e}")
    print("尝试直接导入VectorStoreManager...")
    try:
        import rag.vector_store as vs
        VectorStore = vs.VectorStoreManager
        from core.logger import logger
    except Exception as e2:
        print(f"再次导入失败: {e2}")
        print("请检查vector_store.py中的类名")
        sys.exit(1)

class RecallEvaluator:
    """RAG检索召回率评估器（修复版）"""
    
    def __init__(self, offline_mode=False):
        self.offline_mode = offline_mode
        if not offline_mode:
            try:
                self.vector_store = VectorStore()
                logger.info("向量存储初始化成功")
            except Exception as e:
                print(f"初始化向量存储失败: {e}")
                print("切换到离线模式（仅分析数据）")
                self.offline_mode = True
                self.vector_store = None
        else:
            self.vector_store = None
            logger.info("运行在离线模式")
        self.test_cases = []
        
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
                continue
            
            # 2. 跳过没有source_doc的问题（无法确定检索哪个集合）
            source_doc = case.get('source_doc')
            if not source_doc:
                skipped_stats['missing_source_doc'] += 1
                continue
            
            # 3. 跳过没有source_span的问题（无法进行严格匹配）
            source_span = case.get('source_span')
            if not source_span or len(str(source_span).strip()) < 10:
                skipped_stats['missing_source_span'] += 1
                continue
            
            relevant_cases.append(case)
        
        print(f"过滤后保留 {len(relevant_cases)} 个适合评估的用例")
        print(f"跳过统计: {skipped_stats}")
        return relevant_cases
    
    def _get_collection_name(self, source_doc: str) -> str:
        """根据source_doc判断使用哪个集合（修复None问题）"""
        if not source_doc:
            return 'policy'
        
        # 转换为小写进行比较
        source_doc_lower = source_doc.lower()
        
        if 'after_sale' in source_doc_lower or source_doc_lower.endswith('.md'):
            return 'policy'
        elif '冰箱通用说明书' in source_doc_lower or source_doc_lower.endswith('.pdf'):
            return 'manual'
        else:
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
        ground_words = set([w for w in ground_truth.split() if len(w) > 1])
        retrieved_words = set([w for w in retrieved_text.split() if len(w) > 1])
        
        if not ground_words:
            return False
        
        # 计算重叠比例
        common_words = ground_words.intersection(retrieved_words)
        overlap_ratio = len(common_words) / len(ground_words)
        
        # 如果重叠率超过40%或至少有3个共同关键词，视为匹配
        return overlap_ratio > 0.4 or len(common_words) >= 3
    
    def evaluate_query(self, test_case: Dict, top_k: int = 5) -> Tuple[bool, bool]:
        """评估单个查询的召回情况"""
        if self.offline_mode:
            print(f"离线模式，跳过查询: {test_case.get('question')[:50]}...")
            return False, False
        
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
            print(f"查询失败: {question[:50]}..., 错误: {str(e)[:100]}")
            return False, False
    
    def analyze_test_data(self, relevant_cases: List[Dict]):
        """分析测试数据，不实际运行检索"""
        print("\n" + "="*70)
        print("测试数据分析报告")
        print("="*70)
        
        # 统计集合分布
        collection_counts = {'policy': 0, 'manual': 0, 'unknown': 0}
        for case in relevant_cases:
            coll = self._get_collection_name(case.get('source_doc', ''))
            collection_counts[coll] += 1
        
        print(f"\n集合分布:")
        for coll, count in collection_counts.items():
            if count > 0:
                print(f"  {coll}: {count}个 ({count/len(relevant_cases):.1%})")
        
        # 统计难度分布
        difficulty_counts = {'easy': 0, 'medium': 0, 'hard': 0, 'unknown': 0}
        for case in relevant_cases:
            diff = case.get('difficulty', 'unknown')
            difficulty_counts[diff if diff in difficulty_counts else 'unknown'] += 1
        
        print(f"\n难度分布:")
        for diff, count in difficulty_counts.items():
            if count > 0:
                print(f"  {diff}: {count}个 ({count/len(relevant_cases):.1%})")
        
        # 统计类别分布
        category_counts = {}
        for case in relevant_cases:
            cat = case.get('category', 'unknown')
            category_counts[cat] = category_counts.get(cat, 0) + 1
        
        print(f"\n类别分布（前10）:")
        sorted_cats = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
        for cat, count in sorted_cats[:10]:
            print(f"  {cat}: {count}个 ({count/len(relevant_cases):.1%})")
        
        # 检查source_span长度分布
        span_lengths = [len(str(case.get('source_span', ''))) for case in relevant_cases]
        if span_lengths:
            avg_len = sum(span_lengths) / len(span_lengths)
            max_len = max(span_lengths)
            min_len = min(span_lengths)
            print(f"\nsource_span长度:")
            print(f"  平均: {avg_len:.0f}字符")
            print(f"  最小: {min_len}字符")
            print(f"  最大: {max_len}字符")
        
        print("\n" + "="*70)

def main():
    """主函数"""
    # 设置简单的日志
    import logging
    logging.basicConfig(level=logging.WARNING)
    
    # 加载测试数据
    project_root = Path(__file__).parent.parent.parent
    test_file = project_root / "rag/eval/golden_set_v1.0.jsonl"
    if not test_file.exists():
        print(f"测试文件不存在: {test_file}")
        return
    
    # 创建评估器（先尝试离线模式，避免API连接问题）
    offline_mode = True  # 先只分析数据
    evaluator = RecallEvaluator(offline_mode=offline_mode)
    
    evaluator.load_test_cases(str(test_file))
    
    # 过滤出适合评估的用例
    relevant_cases = evaluator.filter_relevant_cases()
    
    if not relevant_cases:
        print("没有找到适合评估的测试用例！")
        return
    
    # 分析测试数据
    evaluator.analyze_test_data(relevant_cases)
    
    if offline_mode:
        print("\n当前为离线模式，只分析数据，不进行实际检索。")
        print("要运行实际检索，请将脚本中的offline_mode设为False，并确保API连接正常。")
        
        # 显示几个示例用例
        print(f"\n示例用例（前3个）:")
        for i, case in enumerate(relevant_cases[:3]):
            print(f"\n{i+1}. ID: {case.get('id')}")
            print(f"   问题: {case.get('question')}")
            print(f"   集合: {evaluator._get_collection_name(case.get('source_doc'))}")
            print(f"   难度: {case.get('difficulty')}")
            print(f"   类别: {case.get('category')}")
            print(f"   答案预览: {str(case.get('source_span', ''))[:80]}...")

if __name__ == "__main__":
    main()
