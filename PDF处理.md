# 项目中的 PDF 处理流程

**Session ID:** ses_db1a96c47ffeHH4x30zDan5XxX
**Created:** 12/7/2026, 10:30:26 AM
**Updated:** 12/7/2026, 10:32:03 AM

---

## User

分析一下项目PDF是怎么处理的

---

## Assistant

_Thinking:_

The user asks in Chinese: "Analyze how the project handles PDFs." Let me explore the codebase.

**Tool: shell**

**Input:**
```json
{
  "command": "ls -la"
}
```

total 1368
drwxr-xr-x@  4 frank  staff     128  4 Dec 10:41 __pycache__
drwxr-xr-x@ 44 frank  staff    1408  7 Dec 10:27 .
drwx------@ 72 frank  staff    2304 16 Nov 15:41 ..
drwxr-xr-x@ 21 frank  staff     672  4 Dec 18:09 .chroma_db
-rw-r--r--   1 frank  staff    2084 25 Nov 19:09 .clinerules
-rw-r--r--@  1 frank  staff    8196 13 Nov 09:48 .DS_Store
-rw-r--r--   1 frank  staff    1134  4 Dec 11:36 .env.dev
-rw-r--r--   1 frank  staff    1205  4 Dec 11:36 .env.prod
drwxr-xr-x  16 frank  staff     512  7 Dec 10:27 .git
-rw-r--r--@  1 frank  staff    2062 12 Nov 09:41 .gitignore
drwxr-xr-x@  6 frank  staff     192 27 Oct 19:17 .pytest_cache
-rw-r--r--   1 frank  staff       5 21 Aug 10:02 .python-version
drwxr-xr-x@ 10 frank  staff     320  9 Aug 22:03 .venv
drwxr-xr-x  14 frank  staff     448 26 Nov 11:04 agent
-rw-r--r--   1 frank  staff    3772  4 Dec 14:14 analyze_golden.py
-rw-r--r--   1 frank  staff    4469  4 Dec 14:19 analyze_quality.py
-rw-r--r--   1 frank  staff    4691  4 Dec 14:20 analyze_quality2.py
drwxr-xr-x   8 frank  staff     256 26 Nov 14:48 api
drwxr-xr-x@  3 frank  staff      96 11 Nov 10:05 assets
-rw-r--r--@  1 frank  staff   18223 11 Nov 10:26 caption_cache.json
-rw-r--r--   1 frank  staff    1408  4 Dec 14:15 check_duplicates.py
-rw-r--r--   1 frank  staff    2892  9 Nov 16:46 check_pdf_metadata.py
-rw-r--r--   1 frank  staff    1687  4 Dec 14:22 clean_golden.py
drwxr-xr-x   3 frank  staff      96 27 Oct 17:14 config
drwxr-xr-x   7 frank  staff     224 30 Nov 21:11 core
drwxr-xr-x   6 frank  staff     192 13 Nov 16:23 docs
-rw-r--r--   1 frank  staff    1717  4 Dec 14:47 fill_source_span.py
-rw-r--r--   1 frank  staff   10018  4 Dec 14:46 gen_pdf_golden.py
-rw-r--r--   1 frank  staff    7384  4 Dec 14:40 generate_pdf_golden.py
drwxr-xr-x   6 frank  staff     192 13 Nov 09:38 llm
-rw-r--r--   1 frank  staff    8628 30 Nov 21:19 main.py
-rw-r--r--@  1 frank  staff  111229 11 Nov 15:35 manual.md
drwxr-xr-x   5 frank  staff     160 25 Nov 20:17 memory
-rw-r--r--   1 frank  staff    4707  7 Dec 10:27 pyproject.toml
drwxr-xr-x  12 frank  staff     384 11 Nov 20:07 rag
drwxr-xr-x   5 frank  staff     160  9 Nov 17:29 raw_data
-rw-r--r--   1 frank  staff    2462  7 Dec 10:27 README-CONFIGURATION.md
-rw-r--r--   1 frank  staff      54  9 Aug 19:54 README.md
drwxr-xr-x@  4 frank  staff     128 30 Nov 21:10 reports
drwxr-xr-x   6 frank  staff     192  7 Dec 10:27 scripts
-rw-r--r--   1 frank  staff    2112  4 Dec 10:40 settings.py
drwxr-xr-x   8 frank  staff     256  4 Nov 16:50 src
drwxr-xr-x   7 frank  staff     224 30 Nov 21:10 tests
-rw-r--r--   1 frank  staff  439238  7 Dec 10:27 uv.lock


**Tool: grep**

**Input:**
```json
{
  "pattern": "pdf|PDF|Pdf",
  "include": "*.{py,ts,tsx,js,jsx,json,toml,txt,md}",
  "limit": 100
}
```

Found 100 matches
/Users/frank/Documents/customer_service_aiagent/analyze_quality.py:
  Line 76:     # Separate pdfq and keg

  Line 77:     pdfq_cases = [c for c in cases if c['id'].startswith('pdfq-')]

  Line 79:     other_cases = [c for c in cases if not (c['id'].startswith('pdfq-') or c['id'].startswith('keg-'))]

  Line 81:     print(f"pdfq cases: {len(pdfq_cases)}")

  Line 112:     pdfq_low = [id for id, _ in low_quality if id.startswith('pdfq-')]

  Line 113:     if pdfq_low:

  Line 114:         print(f"Consider removing {len(pdfq_low)} pdfq cases for poor ground truth quality.")

  Line 120:     # Show example of poor pdfq cases

  Line 121:     if pdfq_cases:

  Line 122:         sample = pdfq_cases[0]

  Line 123:         print(f"\nSample pdfq case (id: {sample['id']}):")


/Users/frank/Documents/customer_service_aiagent/fill_source_span.py:
  Line 2: import pdfplumber

  Line 5:     pdf_path = 'raw_data/manual_docs/家用冰箱通用说明书_N.30-2-31.pdf'

  Line 12:     # Open PDF once

  Line 13:     pdf = pdfplumber.open(pdf_path)

  Line 18:         if not case['id'].startswith('pdf-'):

  Line 37:                 text = pdf.pages[page_num - 1].extract_text()

  Line 48:     pdf.close()

  Line 55:     print(f'Updated source_span for {updated} PDF cases.')


/Users/frank/Documents/customer_service_aiagent/gen_pdf_golden.py:
  Line 3: def generate_pdf_cases():

  Line 20:             'source_doc': '家用冰箱通用说明书_N.30-2-31.pdf',

  Line 31:         'pdf-temp-001', 'numeric_boundary', 'easy',

  Line 38:         'pdf-temp-002', 'numeric_boundary', 'easy',

  Line 45:         'pdf-temp-003', 'numeric_boundary', 'easy',

  Line 52:         'pdf-temp-004', 'procedural', 'easy',

  Line 59:         'pdf-temp-005', 'single_hop_fact', 'medium',

  Line 68:         'pdf-nf-001', 'troubleshooting', 'easy',

  Line 75:         'pdf-nf-002', 'troubleshooting', 'medium',

  Line 82:         'pdf-nf-003', 'troubleshooting', 'easy',

  Line 89:         'pdf-nf-004', 'troubleshooting', 'medium',

  Line 96:         'pdf-nf-005', 'troubleshooting', 'easy',

  Line 105:         'pdf-fault-001', 'troubleshooting', 'medium',

  Line 112:         'pdf-fault-002', 'troubleshooting', 'medium',

  Line 119:         'pdf-fault-003', 'troubleshooting', 'medium',

  Line 126:         'pdf-fault-004', 'troubleshooting', 'hard',

  Line 135:         'pdf-maint-001', 'procedural', 'medium',

  Line 142:         'pdf-maint-002', 'procedural', 'hard',

  Line 149:         'pdf-maint-003', 'single_hop_fact', 'easy',

  Line 156:         'pdf-maint-004', 'procedural', 'medium',

  Line 165:         'pdf-safe-001', 'procedural', 'medium',

  Line 172:         'pdf-safe-002', 'procedural', 'medium',

  Line 181:         'pdf-recycle-001', 'procedural', 'easy',

  Line 190:         'pdf-unans-001', 'unanswerable', 'hard',

  Line 201:     # Generate PDF cases

  Line 202:     pdf_cases = generate_pdf_cases()

  Line 213:     all_cases = existing + pdf_cases

  Line 220:     print(f'Added {len(pdf_cases)} PDF test cases.')


/Users/frank/Documents/customer_service_aiagent/analyze_quality2.py:
  Line 70:     # Separate pdfq and keg

  Line 71:     pdfq_cases = [c for c in cases if c['id'].startswith('pdfq-')]

  Line 73:     other_cases = [c for c in cases if not (c['id'].startswith('pdfq-') or c['id'].startswith('keg-'))]

  Line 75:     print(f"pdfq cases: {len(pdfq_cases)}")

  Line 115:     pdfq_low = [id for id, _ in low_quality if id.startswith('pdfq-')]

  Line 116:     if pdfq_low:

  Line 117:         print(f"Consider removing {len(pdfq_low)} pdfq cases for poor ground truth quality.")

  Line 118:         print("Example IDs:", ', '.join(pdfq_low[:5]))

  Line 125:     # Show example of poor pdfq cases

  Line 126:     if pdfq_cases:

  Line 127:         sample = pdfq_cases[0]

  Line 128:         print(f"\nSample pdfq case (id: {sample['id']}):")


/Users/frank/Documents/customer_service_aiagent/generate_pdf_golden.py:
  Line 1: import pdfplumber

  Line 5: def extract_text_by_page(pdf_path, page_num):

  Line 7:     with pdfplumber.open(pdf_path) as pdf:

  Line 8:         if page_num > len(pdf.pages):

  Line 10:         return pdf.pages[page_num - 1].extract_text()

  Line 13:     pdf_path = 'raw_data/manual_docs/家用冰箱通用说明书_N.30-2-31.pdf'

  Line 19:         ('pdf-temp-001', '冷藏室的温度调节范围是多少？', 19, 'numeric_boundary', 'easy', True, 'answer', ['冷藏室', '温度', '范围']),

  Line 20:         ('pdf-temp-002', '变温室的温度调节范围是多少？', 19, 'numeric_boundary', 'easy', True, 'answer', ['变温室', '温度', '范围']),

  Line 21:         ('pdf-temp-003', '冷冻室的温度调节范围是多少？', 19, 'numeric_boundary', 'easy', True, 'answer', ['冷冻室', '温度', '范围']),

  Line 22:         ('pdf-temp-004', '如何解锁LED触摸屏？', 19, 'procedural', 'easy', True, 'answer', ['LED触摸屏', '解锁', '模式键']),

  Line 23:         ('pdf-temp-005', '解锁后多长时间会自动上锁？', 19, 'single_hop_fact', 'medium', True, 'answer', ['自动上锁', '15秒']),

  Line 26:         ('pdf-nf-001', '冰箱运行时听到流水声或沸腾声音，是否正常？', 35, 'troubleshooting', 'easy', True, 'answer', ['流水声', '沸腾声音', '正常']),

  Line 27:         ('pdf-nf-002', '冰箱发出清脆的响声是什么原因？', 35, 'troubleshooting', 'medium', True, 'answer', ['清脆', '响声', '注塑件', '膨胀']),

  Line 28:         ('pdf-nf-003', '压缩机开机声音较大是否正常？', 35, 'troubleshooting', 'easy', True, 'answer', ['压缩机', '开机声音', '正常']),

  Line 29:         ('pdf-nf-004', '冰箱外侧或门边四周有潮湿现象，可能是什么原因？', 35, 'troubleshooting', 'medium', True, 'answer', ['潮湿', '凝露', '空气湿度']),

  Line 30:         ('pdf-nf-005', '冰箱两侧和冷冻室门四周边框发热是否正常？', 35, 'troubleshooting', 'easy', True, 'answer', ['发热', '正常工作', '无影响']),

  Line 33:         ('pdf-fault-001', '冰箱不工作，可能有哪些原因？', 34, 'troubleshooting', 'medium', True, 'answer', ['冰箱不工作', '电源', '电压', '插头']),

  Line 34:         ('pdf-fault-002', '制冷效果差可能是什么原因？', 34, 'troubleshooting', 'medium', True, 'answer', ['制冷效果差', '食品放置', '热源', '散热']),

  Line 35:         ('pdf-fault-003', '冰箱出现异常噪声可能是什么原因？', 34, 'troubleshooting', 'medium', True, 'answer', ['异常噪声', '接水盘', '附件', '平稳']),

  Line 36:         ('pdf-fault-004', '冷藏室食品被冻结可能是什么原因？', 34, 'troubleshooting', 'hard', True, 'answer', ['冷藏室', '食品冻结', '温控器', '后壁']),

  Line 39:         ('pdf-maint-001', '冷冻室何时需要人工除霜？', 30, 'procedural', 'medium', True, 'answer', ['除霜', '霜层', '5mm']),

  Line 40:         ('pdf-maint-002', '除霜时应该注意什么？', 30, 'procedural', 'hard', True, 'answer', ['除霜', '尖锐器具', '电吹风']),

  Line 41:         ('pdf-maint-003', '冷藏室一般是自动除霜还是人工除霜？', 30, 'single_hop_fact', 'easy', True, 'answer', ['冷藏室', '自动除霜']),

  Line 42:         ('pdf-maint-004', '如何更换冰箱内的普通灯泡？', 30, 'procedural', 'medium', True, 'answer', ['灯更换', '灯泡', '灯罩']),

  Line 46:         ('pdf-safe-001', '使用冰箱时有哪些安全注意事项？', 8, 'procedural', 'medium', True, 'answer', ['安全注意事项', '安全']),

  Line 49:         ('pdf-recycle-001', '冰箱报废后应如何处理？', 35, 'procedural', 'easy', True, 'answer', ['回收', '废弃', '处理']),

  Line 58:         page_text = extract_text_by_page(pdf_path, page_num)

  Line 94:             'source_doc': '家用冰箱通用说明书_N.30-2-31.pdf',

  Line 99:             'notes': f'基于PDF第{page_num}页生成'

  Line 104:     output_path = 'rag/eval/golden_set_pdf.jsonl'

  Line 109:     print(f'Generated {len(cases)} PDF test cases at {output_path}')


/Users/frank/Documents/customer_service_aiagent/clean_golden.py:
  Line 5:     # Remove all pdfq- cases

  Line 6:     if case['id'].startswith('pdfq-'):


/Users/frank/Documents/customer_service_aiagent/manual.md:
  Line 4: ![](assets/images/家用冰箱通用说明书_N.30-2-31.pdf-0001-01.png)

  Line 48: ![](assets/images/家用冰箱通用说明书_N.30-2-31.pdf-0003-02.png)

  Line 55: ![](assets/images/家用冰箱通用说明书_N.30-2-31.pdf-0003-03.png)

  Line 66: ![](assets/images/家用冰箱通用说明书_N.30-2-31.pdf-0004-02.png)

  Line 73: ![](assets/images/家用冰箱通用说明书_N.30-2-31.pdf-0004-03.png)

  Line 80: ![](assets/images/家用冰箱通用说明书_N.30-2-31.pdf-0004-04.png)

  Line 93: ![](assets/images/家用冰箱通用说明书_N.30-2-31.pdf-0005-02.png)

  Line 102: ![](assets/images/家用冰箱通用说明书_N.30-2-31.pdf-0006-01.png)


(Results are truncated: showing first 100 results. Consider using a more specific path or pattern.)

---

## Assistant

_Thinking:_

Let me explore the rag directory and scripts, src, core to understand PDF ingestion pipeline.

**Tool: shell**

**Input:**
```json
{
  "command": "find rag scripts src core api agent -type f -name '*.py' | head -100; echo; ls raw_data; echo; ls raw_data/*"
}
```

rag/chunker.py
rag/vector_store.py
rag/document_processor.py
rag/__init__.py
rag/eval/rag_retrieve_perf.py
rag/eval/recall_evaluation.py
rag/eval/recall_evaluation_fixed.py
rag/eval/recall_evaluation_fixed2.py
rag/document_quality.py
rag/document_parser.py
scripts/evaluate_rag.py
scripts/build_knowledge_base.py
scripts/__init__.py
src/customer_service_aiagent/__init__.py
core/monitoring.py
core/cache.py
core/logger.py
core/exceptions.py
api/customer_service_router.py
api/session_manager.py
api/__init__.py
api/webhook_manager.py
agent/tools/policy_retriever.py
agent/tools/clarification_tool.py
agent/tools/__init__.py
agent/tools/manual_retriever.py
agent/nodes/prepare_node.py
agent/nodes/general_node.py
agent/nodes/subgraph_wrappers.py
agent/nodes/__init__.py
agent/nodes/clarification_node.py
agent/nodes/finalize_node.py
agent/nodes/router_node.py
agent/session.py
agent/__init__.py
agent/utils/documents.py
agent/utils/__init__.py
agent/utils/response_text.py
agent/utils/context.py
agent/utils/safety.py
agent/utils/json_parser.py
agent/main_graph.py
agent/subgraphs/__init__.py
agent/subgraphs/policy_agent.py
agent/subgraphs/manual_agent.py
agent/prompts/manual_prompt.py
agent/prompts/router_prompt.py
agent/prompts/__init__.py
agent/prompts/policy_prompt.py
agent/prompts/general_prompt.py
agent/routing_rules.py
agent/state.py

manual_docs
policy_docs

raw_data/manual_docs:
__pycache__
家用冰箱通用说明书_N.30-2-31.pdf
pdf_quanlity_check.py
quality_report.json
read_quality_report.py

raw_data/policy_docs:
售后服务政策.md


**Tool: grep**

**Input:**
```json
{
  "pattern": "pdfplumber|PyPDF|fitz|pymupdf|marker|mineru|unstructured|pypdf",
  "limit": 80
}
```

Found 80 matches
/Users/frank/Documents/customer_service_aiagent/rag/document_parser.py:
  Line 22: import pymupdf

  Line 443:             document = pymupdf.open(str(path))

  Line 444:         except (pymupdf.FileDataError, RuntimeError) as e:


/Users/frank/Documents/customer_service_aiagent/fill_source_span.py:
  Line 2: import pdfplumber

  Line 13:     pdf = pdfplumber.open(pdf_path)


/Users/frank/Documents/customer_service_aiagent/check_pdf_metadata.py:
  Line 6: from pypdf import PdfReader


/Users/frank/Documents/customer_service_aiagent/pyproject.toml:
  Line 95:     "pdfplumber>=0.11.10",

  Line 105:     "pymupdf>=2.1; sys_platform != 'darwin' or platform_machine == 'arm64'",

  Line 107:     "pymupdf>=1.28.2,<2; sys_platform == 'darwin' and platform_machine == 'x86_64'",

  Line 108:     "pypdf==6.14.2",


/Users/frank/Documents/customer_service_aiagent/docs/delivery/rag_agent_task1.md:
  Line 471: | `rag/document_processor.py` | 重写 | 删除全部示例数据与编造元数据；新增 PDF 解析（pypdf，保留页码与 PDF 标题）；markdown 从 YAML front matter 取真实元数据；新增真异步 `aprocess_*`；CLI 支持 `--reset` / `--policy-dir` / `--manual-dir` |

  Line 561: - `rag/document_processor.py`（重写）：删除示例数据与编造元数据；PDF 解析（pypdf，保留页码+PDF 标题）；markdown 解析 YAML front matter 取真实元数据；切块器抽成 `build_text_splitter()`；向量库懒加载；真异步 `aprocess_*`（文件解析走 `anyio.to_thread.run_sync`，入库走原生异步）；CLI `python -m rag.document_processor --reset`


/Users/frank/Documents/customer_service_aiagent/uv.lock:
  Line 4: resolution-markers = [

  Line 200:     { name = "colorama", marker = "(os_name == 'nt' and platform_machine != 'aarch64' and sys_platform == 'linux') or (os_name == 'nt' and sys_platform != 'darwin' and sys_platform != 'linux')" },

  Line 223:     { name = "pycparser", marker = "implementation_name != 'PyPy'" },

  Line 336:     { name = "colorama", marker = "sys_platform == 'win32'" },

  Line 369:     { name = "cffi", marker = "platform_python_implementation != 'PyPy'" },

  Line 508:     { name = "paddlepaddle", marker = "platform_machine == 'arm64' or sys_platform != 'darwin'" },

  Line 509:     { name = "pdfplumber" },

  Line 519:     { name = "pymupdf", version = "1.28.2", source = { registry = "https://mirrors.aliyun.com/pypi/simple/" }, marker = "platform_machine == 'x86_64' and sys_platform == 'darwin'" },

  Line 520:     { name = "pymupdf", version = "2.1", source = { registry = "https://mirrors.aliyun.com/pypi/simple/" }, marker = "platform_machine == 'arm64' or sys_platform != 'darwin'" },

  Line 521:     { name = "pypdf" },

  Line 657:     { name = "paddlepaddle", marker = "platform_machine == 'arm64' or sys_platform != 'darwin'", specifier = ">=3.0" },

  Line 658:     { name = "paddlepaddle", marker = "platform_machine == 'arm64' or sys_platform != 'darwin'", specifier = ">=3.3.1" },

  Line 659:     { name = "pdfplumber", specifier = ">=0.11.10" },

  Line 669:     { name = "pymupdf", marker = "platform_machine == 'arm64' or sys_platform != 'darwin'", specifier = ">=2.1" },

  Line 670:     { name = "pymupdf", marker = "platform_machine == 'x86_64' and sys_platform == 'darwin'", specifier = ">=1.28.2,<2" },

  Line 671:     { name = "pypdf", specifier = "==6.14.2" },

  Line 1126:     { name = "hf-xet", marker = "platform_machine == 'AMD64' or platform_machine == 'aarch64' or platform_machine == 'amd64' or platform_machine == 'arm64' or platform_machine == 'x86_64'" },

  Line 1143:     { name = "pyreadline3", marker = "sys_platform == 'win32'" },

  Line 1505:     { name = "orjson", marker = "platform_python_implementation != 'PyPy'" },

  Line 1527:     { name = "colorama", marker = "sys_platform == 'win32'" },

  Line 1528:     { name = "win32-setctime", marker = "sys_platform == 'win32'" },

  Line 1753: resolution-markers = [

  Line 1769: resolution-markers = [

  Line 2052:     { name = "networkx", version = "3.6.1", source = { registry = "https://mirrors.aliyun.com/pypi/simple/" }, marker = "python_full_version < '3.12'" },

  Line 2053:     { name = "networkx", version = "3.7", source = { registry = "https://mirrors.aliyun.com/pypi/simple/" }, marker = "python_full_version >= '3.12'" },

  Line 2059:     { name = "setuptools", marker = "python_full_version >= '3.12'" },

  Line 2085: name = "pdfplumber"

  Line 2091:     { name = "pypdfium2" },

  Line 2093: sdist = { url = "https://mirrors.aliyun.com/pypi/packages/05/56/6f450312ba05a27d7713b73857c1a25100dbda04fbc1331b13fb227a607d/pdfplumber-0.11.10.tar.gz", hash = "sha256:b95b2d28c66efb0a794a83b88c6c6aea5987532a445d20a1cbcfa657022e6e57" }

  Line 2095:     { url = "https://mirrors.aliyun.com/pypi/packages/a2/9a/07d658e1e7fad860f1c541ab941348125dbdab773be3a0afaf32361866c7/pdfplumber-0.11.10-py3-none-any.whl", hash = "sha256:7741ea81bf165b474b153e6789d10d18e06b6ddcf3ec84289c3ef2fed6802580" },

  Line 2405: name = "pymupdf"

  Line 2408: resolution-markers = [

  Line 2412: sdist = { url = "https://mirrors.aliyun.com/pypi/packages/a3/fb/b6761fa2d5266f2cdb24c3b91f4023070ab7848381417678e7a289a1d52a/pymupdf-1.28.2.tar.gz", hash = "sha256:5e0be7908a715aa20333caddd73f1d6f01e4cd0c26e869fa2dd0b7f344da2249" }

  Line 2414:     { url = "https://mirrors.aliyun.com/pypi/packages/b4/51/550c9a75c4ff3245cb4ecb7bb95cbe2ab7374230b8e2b7a1f7259444150b/pymupdf-1.28.2-cp310-abi3-macosx_10_15_x86_64.whl", hash = "sha256:5fc315b425ff1f7afdd1ea2f348205cb19b806767daae7ce4d64115799c2bae1" },

  Line 2415:     { url = "https://mirrors.aliyun.com/pypi/packages/58/8c/d897dcd32a25b58186c968b15ce4324ca029e9d96460de12325314e390be/pymupdf-1.28.2-cp313-abi3-pyemscripten_2025_0_wasm32.whl", hash = "sha256:2e1b574c0fd2cb238021033fd3c0f9c4388816638df064e4bfb56d9d81736dc8" },

  Line 2419: name = "pymupdf"

  Line 2422: resolution-markers = [

  Line 2435:     { name = "networkx", version = "3.6.1", source = { registry = "https://mirrors.aliyun.com/pypi/simple/" }, marker = "python_full_version < '3.12'" },

  Line 2436:     { name = "networkx", version = "3.7", source = { registry = "https://mirrors.aliyun.com/pypi/simple/" }, marker = "python_full_version >= '3.12'" },

  Line 2440:     { name = "pymupdf-layout" },

  Line 2441:     { name = "pymupdf4llm" },

  Line 2445: sdist = { url = "https://mirrors.aliyun.com/pypi/packages/13/d9/5ae3cce31a4a62de4f6979331b4d8d5b86a8f2520f06754cf5e69065c887/pymupdf-2.1.tar.gz", hash = "sha256:9ac95f98016e83eafb8f1d786396f9c60e400d559590596e5b2df9eb6384948b" }

  Line 2447:     { url = "https://mirrors.aliyun.com/pypi/packages/36/5c/e636dacbb4d3d39985e20904e3f13712c181e0e9bec6553953583a6723b1/pymupdf-2.1-cp311-abi3-macosx_11_0_arm64.whl", hash = "sha256:1bb2284bde6067f05f83961ea678480060870dc966ad520bcf97da0b0eccf40c" },

  Line 2448:     { url = "https://mirrors.aliyun.com/pypi/packages/10/f9/bf895749cbe37a881f4e3d6eb29b6112bedf366829f3709c94c1e3b6ac22/pymupdf-2.1-cp311-abi3-manylinux_2_28_aarch64.whl", hash = "sha256:5a1a1fee36d5598013614e06eef25aaa68819d828f5401170dbcaf6f2714d1dd" },

  Line 2449:     { url = "https://mirrors.aliyun.com/pypi/packages/f4/dc/e244c162ab621a45bfe36e33fe432264ef7e40592f739474864df66a2dd8/pymupdf-2.1-cp311-abi3-manylinux_2_28_x86_64.whl", hash = "sha256:a9efa2e9e5f469d3b5749199329739cfef1ff1d1846538ced4885c544eecbcd9" },

  Line 2450:     { url = "https://mirrors.aliyun.com/pypi/packages/9d/1a/397ef60ed67c5b99c8584d2f07c3970b0cd693283212a233b06737f7c859/pymupdf-2.1-cp311-abi3-win_amd64.whl", hash = "sha256:e1122bbc3a1212396f0d70d19f78e084991b59ebdfc9d846c28ca8b509de01ad" },

  Line 2454: name = "pymupdf-layout"

  Line 2458:     { name = "pymupdf", version = "2.1", source = { registry = "https://mirrors.aliyun.com/pypi/simple/" } },

  Line 2459:     { name = "pymupdf4llm" },

  Line 2462:     { url = "https://mirrors.aliyun.com/pypi/packages/e4/13/7a1edc4029348e728114cf37837dd121a7439defd668caa087d128b5df2d/pymupdf_layout-2.1-py3-none-any.whl", hash = "sha256:e7e00bc50ec9113d36bdbb0dd5cdafa5f4d61e22e598960fc187ee4f721f5095" },

  Line 2466: name = "pymupdf4llm"

  Line 2470:     { name = "pymupdf", version = "2.1", source = { registry = "https://mirrors.aliyun.com/pypi/simple/" } },

  Line 2471:     { name = "pymupdf-layout" },

  Line 2474:     { url = "https://mirrors.aliyun.com/pypi/packages/38/19/21e262de4e1ddbcd552889e5f04147f83ed219dd13d1e0e0db46ab4d2347/pymupdf4llm-2.1-py3-none-any.whl", hash = "sha256:2fe8bb344444c6a8ef41fd745d2d10f6da59df6e104ef20f35d51dd26914b5fb" },

  Line 2478: name = "pypdf"

  Line 2481: sdist = { url = "https://mirrors.aliyun.com/pypi/packages/03/72/7dfd5ff1c9c37de97a731701f51af091325f123d9d4270361c9c69e4431f/pypdf-6.14.2.tar.gz", hash = "sha256:7873f502fe4385e79539b21d872392dc0c4e3714327c15881cbc7fbfd1f95b25" }

  Line 2483:     { url = "https://mirrors.aliyun.com/pypi/packages/49/e6/136aa8993a2ae7214e0b0ef2edaa0d2e08d1d4e4982635b08a835ff31ec8/pypdf-6.14.2-py3-none-any.whl", hash = "sha256:3f07891af76dc002657e04993ab9b4de81de29f9013b9761d0b7968bff12e946" },

  Line 2487: name = "pypdfium2"

  Line 2490: sdist = { url = "https://mirrors.aliyun.com/pypi/packages/7c/17/5845ffd945c8b2783b04d16000daf83658e37a8efb91d692cb6e3c99b040/pypdfium2-5.15.1.tar.gz", hash = "sha256:b4656a0efce21be7f2429038ce3fbb417644565fc50858e65aaed23801f33d42" }

  Line 2492:     { url = "https://mirrors.aliyun.com/pypi/packages/83/76/3f880bd1514bb933bc662cf55e60878bb19384c375b213024f51937ab8c9/pypdfium2-5.15.1-py3-none-android_23_arm64_v8a.whl", hash = "sha256:203e658ba7aaca003f80e40f30728cc9880a0ba49131330a69477e925205d02c" },

  Line 2493:     { url = "https://mirrors.aliyun.com/pypi/packages/27/83/7b8e356f48313e8cc9d9fb7834007a03adecf8dfba7a0094bf9f76d8d1ee/pypdfium2-5.15.1-py3-none-android_23_armeabi_v7a.whl", hash = "sha256:0369e796ce18863df3530caf3dc3034ccd7064007a18df39e6cfd8304dea7f9a" },

  Line 2494:     { url = "https://mirrors.aliyun.com/pypi/packages/33/c6/9d118ffda2612d65471ccc598c1a0fc4c17222c751fba47f0351d5ba580c/pypdfium2-5.15.1-py3-none-macosx_13_0_arm64.whl", hash = "sha256:8cb84f21ed36428ecf483e136ccbe71fc258ee730eae87d69baa3e178e56c8d6" },

  Line 2495:     { url = "https://mirrors.aliyun.com/pypi/packages/3e/88/7d2f8c158f8ff9ad975e01908942283e465fbde80a7756944fd29360d64b/pypdfium2-5.15.1-py3-none-macosx_13_0_x86_64.whl", hash = "sha256:d3086b72825c3b976d38fa6ca015703e26e615c1de7d6f48e26448268fe1d7aa" },

  Line 2496:     { url = "https://mirrors.aliyun.com/pypi/packages/b6/5b/2b02d9a2027463a997082ca90d6f01a03f4d468563369a712238af88c9d7/pypdfium2-5.15.1-py3-none-manylinux_2_17_aarch64.manylinux2014_aarch64.whl", hash = "sha256:633050b79987ad8aba13294a0ca500f75727e8f2d9be32896d7cb27e0e0a50e6" },

  Line 2497:     { url = "https://mirrors.aliyun.com/pypi/packages/64/24/dc6fd68ce47c146c538dae2b8dc96fc9903f4ac5c0e9f2ed3e88dd84b0cb/pypdfium2-5.15.1-py3-none-manylinux_2_17_armv7l.manylinux2014_armv7l.whl", hash = "sha256:701418fd3e75f8a8e60a68833aa1590feb78be37d73ac69818ee6b1ede902001" },

  Line 2498:     { url = "https://mirrors.aliyun.com/pypi/packages/01/3c/5001d614abf7741a36e849cd305e00fc81b56b9040d746268bbb70f13602/pypdfium2-5.15.1-py3-none-manylinux_2_17_i686.manylinux2014_i686.whl", hash = "sha256:ccfb3e777e7eeec0d4e8c5ca82af4908b725df5a3417fc4b34ac44ae34f61b19" },

  Line 2499:     { url = "https://mirrors.aliyun.com/pypi/packages/c6/d1/cd01a034770e32f8061849ffc5a284a575b97887101333f958ca5d06cc8f/pypdfium2-5.15.1-py3-none-manylinux_2_17_ppc64le.manylinux2014_ppc64le.whl", hash = "sha256:9488aac518ab8161116dbec2dde323818c3d873c61f32b354c08cfe49ecb259a" },

  Line 2500:     { url = "https://mirrors.aliyun.com/pypi/packages/13/2d/ce96360c120a1c20213deef6c8df127aaead5e86360aa370d148bd3514df/pypdfium2-5.15.1-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl", hash = "sha256:e479df7f9260865554f301889bf1afcdf9aaf5e2ad98c69797a2ebaa1c5e3a3b" },


(Results are truncated: showing first 80 results. Consider using a more specific path or pattern.)

---

## Assistant

_Thinking:_

Let me read rag/document_parser.py and document_processor.py and chunker. Also scripts/build_knowledge_base.py, agent/tools/manual_retriever.py, raw_data/manual_docs/pdf_quanlity_check.py.

**Tool: read**

**Input:**
```json
{
  "path": "/Users/frank/Documents/customer_service_aiagent/rag/document_parser.py"
}
```

Read file /Users/frank/Documents/customer_service_aiagent/rag/document_parser.py, lines 1-764
1: """政策/说明书文档解析。
2: 
3: 解析器只负责把真实文件转成带来源、页码、章节的结构化块；
4: 切块、质量过滤和向量化分别由 chunker / document_quality / document_processor 负责。
5: 
6: 支持范围：``.md``、``.txt``、``.pdf``。Word 文档不在本阶段支持范围内。
7: """
8: 
9: from __future__ import annotations
10: 
11: import base64
12: import hashlib
13: import json
14: import os
15: import re
16: from dataclasses import dataclass, field
17: from datetime import date, datetime
18: from pathlib import Path
19: from typing import Any, Iterable, Literal, Mapping
20: 
21: import openai
22: import pymupdf
23: import yaml
24: from openai import OpenAI
25: 
26: from core.logger import logger
27: from rag.document_quality import (
28:     OcrStats,
29:     PageQuality,
30:     assess_page_quality,
31:     summarize_ocr_scores,
32:     with_indexing_decision,
33: )
34: from settings import get_settings
35: 
36: PROJECT_ROOT = Path(__file__).parent.parent
37: DEFAULT_REPORT_DIR = PROJECT_ROOT / "reports" / "knowledge_base"
38: 
39: SUPPORTED_TEXT_SUFFIXES = {".txt", ".md"}
40: SUPPORTED_PDF_SUFFIXES = {".pdf"}
41: SUPPORTED_SUFFIXES = SUPPORTED_TEXT_SUFFIXES | SUPPORTED_PDF_SUFFIXES
42: 
43: SourceType = Literal["policy", "manual"]
44: BlockType = Literal["text", "table", "image_caption"]
45: Scalar = str | int | float | bool
46: 
47: # front matter → 检索元数据 的字段映射。
48: # 只映射政策文档里真实存在的字段，不补任何业务默认值。
49: POLICY_FRONT_MATTER_MAPPING = {
50:     "doc_id": "document_id",
51:     "doc_type": "doc_type",
52:     "policy_type": "policy_type",
53:     "region": "region",
54:     "product_line": "product_line",
55:     "effective_date": "effective_date",
56:     "expiration_date": "expiration_date",
57:     "status": "status",
58:     "source_url": "url",
59: }
60: MANUAL_FRONT_MATTER_MAPPING = {
61:     "doc_id": "document_id",
62:     "product_model": "product_model",
63:     "product_version": "product_version",
64:     "issue_type": "issue_type",
65:     "source_url": "url",
66: }
67: 
68: CAPTION_PROMPT = """这是产品说明书中的示意图。请描述：
69: 1. 图的主题（什么产品/什么场景）
70: 2. 所有标注文字（部件名称），逐个列出
71: 3. 各部件的位置关系（上下、内外、左右）
72: 输出简洁的中文描述，用于检索索引，不要客套话。"""
73: 
74: 
75: @dataclass(frozen=True)
76: class ParsedBlock:
77:     """解析后的文本块。"""
78: 
79:     text: str
80:     page: int | None = None
81:     section: str | None = None
82:     block_type: BlockType = "text"
83:     metadata: Mapping[str, Scalar] = field(default_factory=dict)
84: 
85: 
86: @dataclass(frozen=True)
87: class ParsedDocument:
88:     """一个源文件的完整解析结果。"""
89: 
90:     source_path: str
91:     file_name: str
92:     source_type: SourceType
93:     blocks: tuple[ParsedBlock, ...]
94:     page_qualities: tuple[PageQuality, ...] = ()
95:     doc_metadata: Mapping[str, Any] = field(default_factory=dict)
96: 
97: 
98: 
99: 
100: def read_text_file(file_path: str | Path) -> str:
101:     """读取文本文件，UTF-8 失败时回退 GBK。"""
102:     path = Path(file_path)
103:     try:
104:         return path.read_text(encoding="utf-8")
105:     except UnicodeDecodeError:
106:         logger.warning("UTF-8 解码失败, 回退 GBK", file=str(path))
107:         return path.read_text(encoding="gbk")
108: 
109: 
110: def _strip_trailing_slash_comment(line: str, file_path: str, line_number: int) -> str:
111:     """去除 YAML 行尾的 ``//`` 注释。
112: 
113:     只处理同时满足以下条件的 ``//``：
114:     - 不在单/双引号内；
115:     - 前面有空白；
116:     - 不是 URL 中的 ``://``。
117: 
118:     真实业务文档里出现了 ``status: "active"  // ...`` 这种写法，而 PyYAML
119:     会把 ``//`` 当成正文；这里只做最小容错，YAML 结构错误仍然抛 ValueError。
120:     """
121:     in_single_quote = False
122:     in_double_quote = False
123: 
124:     for index, char in enumerate(line[:-1]):
125:         if char == "'" and not in_double_quote:
126:             in_single_quote = not in_single_quote
127:             continue
128:         if char == '"' and not in_single_quote:
129:             in_double_quote = not in_double_quote
130:             continue
131:         if char != "/" or line[index + 1] != "/":
132:             continue
133:         if in_single_quote or in_double_quote:
134:             continue
135:         if index == 0 or not line[index - 1].isspace():
136:             continue
137:         if index >= 2 and line[index - 2] == ":":
138:             continue
139: 
140:         logger.warning(
141:             "忽略 YAML front matter 行尾 // 注释",
142:             file=file_path,
143:             line=line_number,
144:         )
145:         return line[:index].rstrip()
146: 
147:     return line
148: 
149: 
150: def read_markdown(file_path: str | Path) -> tuple[dict[str, Any], str]:
151:     """读取 Markdown，并解析文件头部 YAML front matter。"""
152:     path = Path(file_path)
153:     content = read_text_file(path)
154:     if content.startswith("\ufeff"):
155:         content = content.lstrip("\ufeff")
156:     lines = content.splitlines(keepends=True)
157: 
158:     if not lines or lines[0].strip() != "---":
159:         return {}, content
160: 
161:     closing_index: int | None = None
162:     for index in range(1, len(lines)):
163:         if lines[index].strip() == "---":
164:             closing_index = index
165:             break
166:     if closing_index is None:
167:         raise ValueError(f"YAML front matter 未闭合: {path}")
168: 
169:     front_matter_lines = [
170:         _strip_trailing_slash_comment(line, str(path), line_number)
171:         for line_number, line in enumerate(lines[1:closing_index], start=2)
172:     ]
173:     front_matter_text = "".join(front_matter_lines)
174: 
175:     try:
176:         parsed = yaml.safe_load(front_matter_text) or {}
177:     except yaml.YAMLError as e:
178:         raise ValueError(f"YAML front matter 解析失败: {path}") from e
179: 
180:     if not isinstance(parsed, dict):
181:         raise ValueError(f"YAML front matter 必须是键值结构: {path}")
182: 
183:     metadata = {str(key): value for key, value in parsed.items()}
184:     return metadata, "".join(lines[closing_index + 1:])
185: 
186: 
187: def _date_value_to_number(value: Any) -> int | None:
188:     """把真实生效日期转换成 YYYYMMDD 整数；无法解析时不补默认值。"""
189:     if isinstance(value, datetime):
190:         return int(value.date().strftime("%Y%m%d"))
191:     if isinstance(value, date):
192:         return int(value.strftime("%Y%m%d"))
193:     if isinstance(value, str):
194:         try:
195:             return int(datetime.fromisoformat(value).date().strftime("%Y%m%d"))
196:         except ValueError:
197:             return None
198:     return None
199: 
200: 
201: def map_front_matter(
202:     front_matter: Mapping[str, Any], mapping: Mapping[str, str]
203: ) -> dict[str, Scalar]:
204:     """把 front matter 中真实存在的标量字段映射成检索元数据。"""
205:     metadata: dict[str, Scalar] = {}
206: 
207:     for source_key, target_key in mapping.items():
208:         value = front_matter.get(source_key)
209:         if value is None or value == "":
210:             continue
211:         if isinstance(value, (dict, list, tuple, set)):
212:             raise ValueError(f"front matter 字段 {source_key} 必须是标量")
213:         if isinstance(value, (str, int, float, bool)):
214:             metadata[target_key] = value
215:         elif hasattr(value, "isoformat"):
216:             metadata[target_key] = value.isoformat()
217:         else:
218:             raise ValueError(f"front matter 字段 {source_key} 不是可写入元数据的类型")
219: 
220:     return metadata
221: 
222: 
223: def _heading_section(heading_stack: list[tuple[int, str]]) -> str | None:
224:     if not heading_stack:
225:         return None
226:     return "/".join(title for _, title in heading_stack)
227: 
228: 
229: def _parse_markdown_blocks(body: str) -> tuple[ParsedBlock, ...]:
230:     """按 Markdown 标题拆章节，并保留表格块。"""
231:     blocks: list[ParsedBlock] = []
232:     heading_stack: list[tuple[int, str]] = []
233:     paragraph_lines: list[str] = []
234:     table_lines: list[str] = []
235: 
236:     def flush_paragraph() -> None:
237:         nonlocal paragraph_lines
238:         text = "\n".join(paragraph_lines).strip()
239:         if text:
240:             blocks.append(
241:                 ParsedBlock(text=text, section=_heading_section(heading_stack), block_type="text")
242:             )
243:         paragraph_lines = []
244: 
245:     def flush_table() -> None:
246:         nonlocal table_lines
247:         text = "\n".join(table_lines).strip()
248:         if text:
249:             blocks.append(
250:                 ParsedBlock(text=text, section=_heading_section(heading_stack), block_type="table")
251:             )
252:         table_lines = []
253: 
254:     for line in body.splitlines():
255:         heading_match = re.match(r"^(#{1,6})\s+(.*\S)\s*$", line)
256:         if heading_match:
257:             flush_paragraph()
258:             flush_table()
259:             level = len(heading_match.group(1))
260:             title = heading_match.group(2).strip()
261:             heading_stack = [
262:                 (old_level, old_title)
263:                 for old_level, old_title in heading_stack
264:                 if old_level < level
265:             ]
266:             heading_stack.append((level, title))
267:             continue
268: 
269:         stripped = line.strip()
270:         if not stripped:
271:             flush_paragraph()
272:             continue
273: 
274:         # Markdown 表格行：至少包含一个竖线；已在表格中时继续收集后续行。
275:         if stripped.startswith("|") or (table_lines and "|" in stripped):
276:             flush_paragraph()
277:             table_lines.append(line)
278:         else:
279:             flush_table()
280:             paragraph_lines.append(line)
281: 
282:     flush_paragraph()
283:     flush_table()
284:     return tuple(blocks)
285: 
286: 
287: def _cell_text(value: Any) -> str:
288:     if value is None:
289:         return ""
290:     return str(value).replace("\n", " ").replace("|", "\\|").strip()
291: 
292: 
293: def _table_to_markdown(table: Any) -> str:
294:     """把 PyMuPDF 表格转成 Markdown，保留行列结构。"""
295:     try:
296:         rows = table.extract() or []
297:     except (RuntimeError, ValueError) as e:
298:         logger.warning("PDF 表格提取失败", table=str(getattr(table, "bbox", "")), error=str(e))
299:         return ""
300: 
301:     cleaned_rows = [[_cell_text(cell) for cell in row] for row in rows]
302:     cleaned_rows = [row for row in cleaned_rows if any(cell for cell in row)]
303:     if not cleaned_rows:
304:         return ""
305: 
306:     column_count = max(len(row) for row in cleaned_rows)
307:     normalized_rows = [row + [""] * (column_count - len(row)) for row in cleaned_rows]
308:     lines = ["| " + " | ".join(row) + " |" for row in normalized_rows]
309:     separator = "| " + " | ".join("---" for _ in range(column_count)) + " |"
310:     lines.insert(1, separator)
311:     return "\n".join(lines)
312: 
313: 
314: def _rect_overlaps(first: Iterable[float], second: Iterable[float]) -> bool:
315:     first_values = list(first)
316:     second_values = list(second)
317:     return not (
318:         first_values[2] <= second_values[0]
319:         or first_values[0] >= second_values[2]
320:         or first_values[3] <= second_values[1]
321:         or first_values[1] >= second_values[3]
322:     )
323: 
324: 
325: 
326: class DocumentParser:
327:     """政策/说明书解析器。
328: 
329:     OCR 与图片 caption 默认关闭，避免在未确认数据质量和模型能力时改变索引内容。
330:     """
331: 
332:     def __init__(
333:         self,
334:         *,
335:         ocr_fallback: bool = False,
336:         caption_images: bool = False,
337:         vision_model: str | None = None,
338:         report_dir: str | Path = DEFAULT_REPORT_DIR,
339:     ) -> None:
340:         self.ocr_fallback = ocr_fallback
341:         self.caption_images = caption_images
342:         self.vision_model = vision_model
343:         self.report_dir = Path(report_dir)
344:         self.caption_cache_path = self.report_dir / "caption_cache.json"
345:         self.image_dir = self.report_dir / "images"
346: 
347:         self._ocr_engine: Any | None = None
348:         self._vision_client: OpenAI | None = None
349:         self._caption_cache: dict[str, str] | None = None
350: 
351:         if caption_images and not self.vision_model:
352:             settings = get_settings()
353:             self.vision_model = getattr(settings, "VISION_MODEL", None)
354:         if caption_images and not self.vision_model:
355:             raise ValueError(
356:                 "启用 --caption-images 需要配置 VISION_MODEL，"
357:                 "或显式传入支持图片输入的视觉模型"
358:             )
359: 
360:     # --------------------------------------------------------------- 公开入口
361:     def parse_document(self, file_path: str | Path, source_type: SourceType) -> ParsedDocument:
362:         """解析单个文件。"""
363:         path = Path(file_path)
364:         if source_type == "policy":
365:             return self.parse_policy_document(path)
366:         if source_type == "manual":
367:             return self.parse_manual_document(path)
368:         raise ValueError(f"未知文档类型: {source_type}")
369: 
370:     def parse_policy_document(self, file_path: str | Path) -> ParsedDocument:
371:         return self._parse_document(file_path, source_type="policy")
372: 
373:     def parse_manual_document(self, file_path: str | Path) -> ParsedDocument:
374:         return self._parse_document(file_path, source_type="manual")
375: 
376:     # --------------------------------------------------------------- 分发处理
377:     def _parse_document(self, file_path: str | Path, source_type: SourceType) -> ParsedDocument:
378:         path = Path(file_path)
379:         suffix = path.suffix.lower()
380:         if suffix not in SUPPORTED_SUFFIXES:
381:             raise ValueError(f"不支持的文档格式: {path.suffix} ({path})")
382: 
383:         mapping = (
384:             POLICY_FRONT_MATTER_MAPPING
385:             if source_type == "policy"
386:             else MANUAL_FRONT_MATTER_MAPPING
387:         )
388:         common_metadata: dict[str, Any] = {
389:             "source_type": source_type,
390:             "file_name": path.name,
391:             "file_path": str(path),
392:             "source": path.stem,
393:         }
394: 
395:         if suffix in SUPPORTED_TEXT_SUFFIXES:
396:             if suffix == ".md":
397:                 front_matter, body = read_markdown(path)
398:                 mapped = map_front_matter(front_matter, mapping)
399:             else:
400:                 body = read_text_file(path)
401:                 mapped = {}
402: 
403:             document_id = str(mapped.get("document_id") or path.stem)
404:             doc_metadata = {
405:                 **common_metadata,
406:                 **mapped,
407:                 "document_id": document_id,
408:             }
409:             # Chroma 1.x 的区间过滤只接受数字；保留原 effective_date 字符串
410:             # 用于展示，同时从真实值派生可过滤的 YYYYMMDD 整数。
411:             effective_date_num = _date_value_to_number(mapped.get("effective_date"))
412:             if effective_date_num is not None:
413:                 doc_metadata["effective_date_num"] = effective_date_num
414:             if suffix == ".md":
415:                 blocks = _parse_markdown_blocks(body)
416:             else:
417:                 text = body.strip()
418:                 blocks = (ParsedBlock(text=text, section=None, block_type="text"),) if text else ()
419: 
420:             if not blocks:
421:                 raise ValueError(f"文档没有可解析内容: {path}")
422: 
423:             return ParsedDocument(
424:                 source_path=str(path),
425:                 file_name=path.name,
426:                 source_type=source_type,
427:                 blocks=blocks,
428:                 doc_metadata=doc_metadata,
429:             )
430: 
431:         return self._parse_pdf(path, source_type=source_type, common_metadata=common_metadata)
432: 
433: 
434:     # ------------------------------------------------------------------- PDF
435:     def _parse_pdf(
436:         self,
437:         path: Path,
438:         *,
439:         source_type: SourceType,
440:         common_metadata: Mapping[str, Any],
441:     ) -> ParsedDocument:
442:         try:
443:             document = pymupdf.open(str(path))
444:         except (pymupdf.FileDataError, RuntimeError) as e:
445:             raise ValueError(f"PDF 解析失败: {path}") from e
446: 
447:         try:
448:             if document.needs_pass:
449:                 raise ValueError(f"PDF 已加密, 无法解析: {path}")
450:             if document.page_count == 0:
451:                 raise ValueError(f"PDF 没有页面: {path}")
452: 
453:             pdf_metadata = document.metadata or {}
454:             pdf_title = str(pdf_metadata.get("title") or "").strip()
455:             document_id = str(common_metadata.get("document_id") or path.stem)
456:             doc_metadata = {
457:                 **common_metadata,
458:                 "document_id": document_id,
459:             }
460:             if pdf_title:
461:                 doc_metadata["pdf_title"] = pdf_title
462: 
463:             blocks: list[ParsedBlock] = []
464:             page_qualities: list[PageQuality] = []
465: 
466:             for page_number, page in enumerate(document, start=1):
467:                 try:
468:                     page_text = page.get_text("text") or ""
469:                     tables = self._find_tables(page)
470:                     has_images = bool(page.get_images(full=True))
471:                 except (RuntimeError, ValueError) as e:
472:                     raise ValueError(
473:                         f"PDF 第 {page_number} 页文本提取失败: {path}"
474:                     ) from e
475: 
476:                 native_quality = assess_page_quality(
477:                     page_text,
478:                     page_number,
479:                     source="native",
480:                     has_images=has_images,
481:                 )
482:                 if self.ocr_fallback and self._needs_ocr(native_quality):
483:                     page_text, ocr_stats = self._ocr_page(page, page_number, path)
484:                     quality = assess_page_quality(
485:                         page_text,
486:                         page_number,
487:                         source="ocr",
488:                         ocr_stats=ocr_stats,
489:                         has_images=has_images,
490:                     )
491:                 else:
492:                     quality = native_quality
493: 
494:                 caption_blocks = self._build_caption_blocks(document, page, page_number, path)
495:                 quality = with_indexing_decision(
496:                     quality,
497:                     has_table=bool(tables),
498:                     has_caption=bool(caption_blocks),
499:                 )
500:                 page_qualities.append(quality)
501: 
502:                 if not quality.indexed:
503:                     logger.info(
504:                         "跳过低质量 PDF 页面",
505:                         file=str(path),
506:                         page=page_number,
507:                         issues=quality.issues,
508:                         reason=quality.skip_reason,
509:                     )
510:                     continue
511: 
512:                 page_blocks = self._extract_page_blocks(page, page_text, tables, page_number)
513:                 if not page_blocks and not caption_blocks:
514:                     logger.warning("PDF 页面没有可索引内容", file=str(path), page=page_number)
515:                     continue
516:                 blocks.extend(page_blocks)
517:                 blocks.extend(caption_blocks)
518: 
519:             return ParsedDocument(
520:                 source_path=str(path),
521:                 file_name=path.name,
522:                 source_type=source_type,
523:                 blocks=tuple(blocks),
524:                 page_qualities=tuple(page_qualities),
525:                 doc_metadata=doc_metadata,
526:             )
527:         finally:
528:             document.close()
529: 
530:     def _find_tables(self, page: Any) -> list[Any]:
531:         try:
532:             return list(page.find_tables().tables)
533:         except (RuntimeError, ValueError) as e:
534:             logger.warning("PDF 表格检测失败", page=str(getattr(page, "number", "")), error=str(e))
535:             return []
536: 
537: 
538:     def _extract_page_blocks(
539:         self,
540:         page: Any,
541:         page_text: str,
542:         tables: list[Any],
543:         page_number: int,
544:     ) -> list[ParsedBlock]:
545:         """提取页面块，表格区域只保留结构化表格文本，避免与正文重复。"""
546:         if not tables:
547:             text = page_text.strip()
548:             return [ParsedBlock(text=text, page=page_number, block_type="text")] if text else []
549: 
550:         table_texts: list[tuple[float, float, ParsedBlock]] = []
551:         table_rects: list[list[float]] = []
552:         for table_index, table in enumerate(tables):
553:             table_text = _table_to_markdown(table)
554:             if not table_text:
555:                 continue
556:             bbox = list(table.bbox)
557:             table_rects.append(bbox)
558:             table_texts.append(
559:                 (
560:                     float(bbox[1]),
561:                     float(bbox[0]),
562:                     ParsedBlock(
563:                         text=table_text,
564:                         page=page_number,
565:                         block_type="table",
566:                         metadata={"table_index": table_index},
567:                     ),
568:                 )
569:             )
570: 
571:         text_blocks: list[tuple[float, float, ParsedBlock]] = []
572:         try:
573:             raw_blocks = page.get_text("blocks")
574:         except RuntimeError as e:
575:             raise ValueError(f"PDF 页面文本块提取失败, 第 {page_number} 页") from e
576: 
577:         for raw_block in raw_blocks:
578:             # PyMuPDF block: (x0, y0, x1, y1, text, block_no, block_type)
579:             if len(raw_block) < 7 or raw_block[6] != 0:
580:                 continue
581:             block_bbox = list(raw_block[:4])
582:             if any(_rect_overlaps(block_bbox, table_rect) for table_rect in table_rects):
583:                 continue
584:             text = str(raw_block[4]).strip()
585:             if not text:
586:                 continue
587:             text_blocks.append(
588:                 (
589:                     float(block_bbox[1]),
590:                     float(block_bbox[0]),
591:                     ParsedBlock(text=text, page=page_number, block_type="text"),
592:                 )
593:             )
594: 
595:         ordered = sorted(text_blocks + table_texts, key=lambda item: (item[0], item[1]))
596:         blocks = [item[2] for item in ordered]
597: 
598:         # 表格检测存在边界情况：若没有识别出表格且正文块为空，回退整页文本。
599:         if not blocks and page_text.strip():
600:             blocks = [ParsedBlock(text=page_text.strip(), page=page_number, block_type="text")]
601:         return blocks
602: 
603:     def _needs_ocr(self, quality: PageQuality) -> bool:
604:         recoverable_issues = {
605:             "blank",
606:             "page_num_only",
607:             "garbled",
608:             "too_short",
609:             "image_only",
610:         }
611:         return bool(set(quality.issues) & recoverable_issues)
612: 
613: 
614:     def _ocr_page(self, page: Any, page_number: int, path: Path) -> tuple[str, OcrStats | None]:
615:         """对单页执行 OCR，返回文本与逐行识别分的统计结果。"""
616:         os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
617:         try:
618:             from paddleocr import PaddleOCR
619:         except ImportError as e:
620:             raise ValueError("启用 OCR 需要安装 paddleocr") from e
621: 
622:         if self._ocr_engine is None:
623:             self._ocr_engine = PaddleOCR(
624:                 use_doc_orientation_classify=False,
625:                 use_doc_unwarping=False,
626:                 use_textline_orientation=False,
627:             )
628: 
629:         try:
630:             pixmap = page.get_pixmap(dpi=200, alpha=False)
631:             image = self._pixmap_to_numpy(pixmap)
632:             results = self._ocr_engine.predict(image)
633:         except (RuntimeError, ValueError) as e:
634:             raise ValueError(f"OCR 失败: {path} 第 {page_number} 页") from e
635: 
636:         texts: list[str] = []
637:         scores: list[float] = []
638:         for result in results:
639:             payload = dict(result)
640:             # rec_texts 与 rec_scores 是逐行配对的，必须成对过滤空行，
641:             # 否则被丢弃行的分数仍然会进入质量统计。
642:             for raw_text, raw_score in zip(
643:                 payload.get("rec_texts", []), payload.get("rec_scores", [])
644:             ):
645:                 line_text = str(raw_text)
646:                 if not line_text.strip():
647:                     continue
648:                 texts.append(line_text)
649:                 scores.append(float(raw_score))
650: 
651:         text = "\n".join(texts).strip()
652:         return text, summarize_ocr_scores(scores)
653: 
654:     @staticmethod
655:     def _pixmap_to_numpy(pixmap: Any) -> Any:
656:         import numpy as np
657: 
658:         image = np.frombuffer(pixmap.samples, dtype=np.uint8)
659:         if pixmap.n == 4:
660:             image = image.reshape(pixmap.height, pixmap.width, 4)[:, :, :3]
661:         else:
662:             image = image.reshape(pixmap.height, pixmap.width, pixmap.n)
663:         return image
664: 
665:     # ------------------------------------------------------------ 图片 caption
666:     def _build_caption_blocks(
667:         self, document: Any, page: Any, page_number: int, path: Path
668:     ) -> list[ParsedBlock]:
669:         if not self.caption_images:
670:             return []
671: 
672:         blocks: list[ParsedBlock] = []
673:         for image_info in page.get_images(full=True):
674:             xref = image_info[0]
675:             try:
676:                 image = document.extract_image(xref)
677:             except (RuntimeError, ValueError) as e:
678:                 raise ValueError(f"PDF 图片提取失败: {path} 第 {page_number} 页") from e
679: 
680:             image_bytes = image.get("image")
681:             if not image_bytes:
682:                 continue
683:             image_hash = hashlib.md5(image_bytes).hexdigest()
684:             caption = self._get_or_create_caption(image_bytes, image_hash, image.get("ext", "png"))
685:             image_path = (
686:                 self.image_dir
687:                 / f"{path.stem}_p{page_number}_{xref}.{image.get('ext', 'png')}"
688:             )
689:             image_path.parent.mkdir(parents=True, exist_ok=True)
690:             if not image_path.exists():
691:                 image_path.write_bytes(image_bytes)
692:             blocks.append(
693:                 ParsedBlock(
694:                     text=caption,
695:                     page=page_number,
696:                     block_type="image_caption",
697:                     metadata={"image_path": str(image_path), "image_hash": image_hash},
698:                 )
699:             )
700:         return blocks
701: 
702:     def _get_or_create_caption(self, image_bytes: bytes, image_hash: str, extension: str) -> str:
703:         if self._caption_cache is None:
704:             if self.caption_cache_path.exists():
705:                 try:
706:                     cache = json.loads(
707:                         self.caption_cache_path.read_text(encoding="utf-8")
708:                     )
709:                 except json.JSONDecodeError as e:
710:                     raise ValueError(
711:                         f"caption_cache 不是合法 JSON: {self.caption_cache_path}"
712:                     ) from e
713:                 if not isinstance(cache, dict):
714:                     raise ValueError(f"caption_cache 必须是键值结构: {self.caption_cache_path}")
715:                 self._caption_cache = cache
716:             else:
717:                 self._caption_cache = {}
718: 
719:         if image_hash in self._caption_cache:
720:             return self._caption_cache[image_hash]
721: 
722:         if self._vision_client is None:
723:             settings = get_settings()
724:             self._vision_client = OpenAI(
725:                 api_key=settings.LLM_API_KEY,
726:                 base_url=settings.LLM_BASE_URL,
727:                 timeout=settings.LLM_TIME_OUT,
728:             )
729: 
730:         encoded = base64.b64encode(image_bytes).decode("ascii")
731:         mime_type = "image/png" if extension.lower() == "png" else f"image/{extension}"
732:         try:
733:             response = self._vision_client.chat.completions.create(
734:                 model=self.vision_model,
735:                 messages=[
736:                     {
737:                         "role": "user",
738:                         "content": [
739:                             {"type": "text", "text": CAPTION_PROMPT},
740:                             {
741:                                 "type": "image_url",
742:                                 "image_url": {"url": f"data:{mime_type};base64,{encoded}"},
743:                             },
744:                         ],
745:                     }
746:                 ],
747:                 temperature=0.1,
748:             )
749:         except (openai.APIError, ValueError) as e:
750:             raise ValueError("视觉模型生成图片 caption 失败") from e
751: 
752:         if not response.choices:
753:             raise ValueError("视觉模型未返回任何候选结果")
754:         caption = response.choices[0].message.content
755:         if not caption or not caption.strip():
756:             raise ValueError("视觉模型未返回图片 caption")
757: 
758:         self._caption_cache[image_hash] = caption.strip()
759:         self.caption_cache_path.parent.mkdir(parents=True, exist_ok=True)
760:         self.caption_cache_path.write_text(
761:             json.dumps(self._caption_cache, ensure_ascii=False, indent=2),
762:             encoding="utf-8",
763:         )
764:         return caption.strip()

**Tool: read**

**Input:**
```json
{
  "path": "/Users/frank/Documents/customer_service_aiagent/rag/document_processor.py"
}
```

Read file /Users/frank/Documents/customer_service_aiagent/rag/document_processor.py, lines 1-453
1: """文档向量化处理器。
2: 
3: 职责：
4: - 发现 raw_data 下的真实文档；
5: - 调用 DocumentParser 得到结构化块；
6: - 调用 chunk_by_sections 切块，并补齐稳定 ID / 来源元数据；
7: - 通过 VectorStoreManager 的 upsert 接口写入 ChromaDB。
8: 
9: 约定（见 .clinerules）：
10: - 不使用模拟数据兜底：目录为空/格式不支持时明确报错；
11: - 元数据只来自真实文件（YAML front matter / PDF 自带信息）或解析结构；
12: - 异常精确捕获，不用裸 Exception；
13: - 异步方法使用原生异步 embedding，阻塞解析放到线程池。
14: 
15: 运行方式（项目根目录）：
16:     python -m rag.document_processor --reset
17: """
18: 
19: from __future__ import annotations
20: 
21: import argparse
22: import asyncio
23: import sys
24: from pathlib import Path
25: from typing import Any, Iterable, List, Optional
26: 
27: import anyio.to_thread
28: import chromadb
29: import openai
30: from langchain_core.documents import Document
31: 
32: from core.logger import logger
33: from rag.chunker import (
34:     DEFAULT_CHUNK_OVERLAP,
35:     DEFAULT_CHUNK_SIZE,
36:     DEFAULT_MIN_CHARS,
37:     chunk_by_sections,
38: )
39: from rag.document_parser import (
40:     DEFAULT_REPORT_DIR,
41:     MANUAL_FRONT_MATTER_MAPPING,
42:     POLICY_FRONT_MATTER_MAPPING,
43:     SUPPORTED_PDF_SUFFIXES,
44:     SUPPORTED_SUFFIXES,
45:     SUPPORTED_TEXT_SUFFIXES,
46:     DocumentParser,
47:     ParsedDocument,
48:     map_front_matter,
49:     read_markdown,
50:     read_text_file,
51: )
52: from rag.vector_store import get_vector_store_manager
53: 
54: PROJECT_ROOT = Path(__file__).parent.parent
55: DEFAULT_POLICY_DIR = str(PROJECT_ROOT / "raw_data" / "policy_docs")
56: DEFAULT_MANUAL_DIR = str(PROJECT_ROOT / "raw_data" / "manual_docs")
57: 
58: # 兼容旧调用方的常量名
59: CHUNK_SIZE = DEFAULT_CHUNK_SIZE
60: CHUNK_OVERLAP = DEFAULT_CHUNK_OVERLAP
61: 
62: 
63: class DocumentProcessor:
64:     """文档向量化处理器；解析阶段不初始化 ChromaDB / embedding。"""
65: 
66:     def __init__(
67:         self,
68:         *,
69:         ocr_fallback: bool = False,
70:         caption_images: bool = False,
71:         vision_model: str | None = None,
72:         chunk_size: int = CHUNK_SIZE,
73:         overlap: int = CHUNK_OVERLAP,
74:         min_chars: int = DEFAULT_MIN_CHARS,
75:         report_dir: str | Path = DEFAULT_REPORT_DIR,
76:         parser: DocumentParser | None = None,
77:     ) -> None:
78:         self._vector_store: Optional[Any] = None
79:         self.chunk_size = chunk_size
80:         self.overlap = overlap
81:         self.min_chars = min_chars
82:         self.parser = parser or DocumentParser(
83:             ocr_fallback=ocr_fallback,
84:             caption_images=caption_images,
85:             vision_model=vision_model,
86:             report_dir=report_dir,
87:         )
88: 
89:     @property
90:     def vector_store(self) -> Any:
91:         """向量存储管理器（首次写入/检索时才初始化）。"""
92:         if self._vector_store is None:
93:             self._vector_store = get_vector_store_manager()
94:         return self._vector_store
95: 
96:     async def _aget_vector_store(self) -> Any:
97:         """异步路径下把可能阻塞的向量库初始化放到线程池。"""
98:         if self._vector_store is None:
99:             self._vector_store = await anyio.to_thread.run_sync(get_vector_store_manager)
100:         return self._vector_store
101: 
102:     # ------------------------------------------------------------- 文件发现
103:     @staticmethod
104:     def discover_files(directory: str | Path) -> List[str]:
105:         """列出一个目录下支持解析的文档文件。"""
106:         path = Path(directory)
107:         if not path.is_dir():
108:             raise FileNotFoundError(f"文档目录不存在: {directory}")
109: 
110:         files = sorted(
111:             str(item)
112:             for item in path.iterdir()
113:             if item.is_file() and item.suffix.lower() in SUPPORTED_SUFFIXES
114:         )
115:         logger.info("扫描文档目录", directory=str(directory), files=len(files))
116:         return files
117: 
118:     # --------------------------------------------------------- 兼容旧解析接口
119:     @staticmethod
120:     def _read_text_file(file_path: str) -> str:
121:         return read_text_file(file_path)
122: 
123:     @staticmethod
124:     def _read_markdown(file_path: str):
125:         return read_markdown(file_path)
126: 
127:     @staticmethod
128:     def _map_front_matter(front_matter, mapping):
129:         return map_front_matter(front_matter, mapping)
130: 
131:     # --------------------------------------------------------------- 构建文档
132:     def build_policy_documents(
133:         self, file_path: str | Path
134:     ) -> tuple[List[Document], ParsedDocument]:
135:         parsed = self.parser.parse_policy_document(file_path)
136:         return self._to_documents(parsed), parsed
137: 
138:     def build_manual_documents(
139:         self, file_path: str | Path
140:     ) -> tuple[List[Document], ParsedDocument]:
141:         parsed = self.parser.parse_manual_document(file_path)
142:         return self._to_documents(parsed), parsed
143: 
144:     def _build_policy_documents(self, file_path: str | Path) -> List[Document]:
145:         documents, _ = self.build_policy_documents(file_path)
146:         return documents
147: 
148:     def _build_manual_documents(self, file_path: str | Path) -> List[Document]:
149:         documents, _ = self.build_manual_documents(file_path)
150:         return documents
151: 
152: 
153:     # ----------------------------------------------------------- 元数据与切块
154:     def _to_documents(self, parsed: ParsedDocument) -> List[Document]:
155:         base_metadata = self._base_metadata(parsed)
156:         chunks = chunk_by_sections(
157:             parsed.blocks,
158:             max_chars=self.chunk_size,
159:             overlap=self.overlap,
160:             min_chars=self.min_chars,
161:         )
162: 
163:         documents: List[Document] = []
164:         seen_contents: set[str] = set()
165:         for chunk in chunks:
166:             # 同一个 document 内完全相同的块只保留第一次出现，避免表格跨页重复行
167:             # 或重叠切分造成重复向量；chunk_index 在去重后的最终序列上重新编号。
168:             normalized_content = chunk.content.strip()
169:             if normalized_content in seen_contents:
170:                 continue
171:             seen_contents.add(normalized_content)
172: 
173:             output_index = len(documents)
174:             metadata = dict(base_metadata)
175:             metadata.update(chunk.metadata)
176: 
177:             metadata["chunk_index"] = output_index
178:             metadata["block_type"] = chunk.block_type
179:             if chunk.section is not None:
180:                 metadata["section"] = chunk.section
181:             if chunk.page is not None:
182:                 metadata["page"] = chunk.page
183: 
184:             # 稳定 ID：文档 ID + 页码(无页码记 0) + 最终输出块序号。
185:             document_id = str(base_metadata["document_id"])
186:             chunk_id = f"{document_id}::{chunk.page or 0}::{output_index}"
187:             metadata["chunk_id"] = chunk_id
188:             # 旧代码/检索来源信息读取 doc_id，保留为同一个稳定 ID。
189:             metadata["doc_id"] = chunk_id
190: 
191:             self._validate_metadata(metadata, parsed.source_path)
192:             documents.append(Document(page_content=chunk.content, metadata=metadata))
193: 
194:         if not documents:
195:             raise ValueError(f"文档没有可向量化内容: {parsed.source_path}")
196:         return documents
197: 
198:     @staticmethod
199:     def _base_metadata(parsed: ParsedDocument) -> dict[str, Any]:
200:         metadata: dict[str, Any] = dict(parsed.doc_metadata)
201:         metadata.setdefault("document_id", Path(parsed.source_path).stem)
202:         metadata.setdefault("source_type", parsed.source_type)
203:         metadata.setdefault("file_name", parsed.file_name)
204:         metadata.setdefault("source", Path(parsed.source_path).stem)
205:         return metadata
206: 
207:     @staticmethod
208:     def _validate_metadata(metadata: dict[str, Any], source_path: str) -> None:
209:         required_keys = {"document_id", "source_type", "file_name", "chunk_id"}
210:         missing = required_keys - set(metadata)
211:         if missing:
212:             raise ValueError(f"文档块缺少必需元数据 {sorted(missing)}: {source_path}")
213: 
214:         for key, value in metadata.items():
215:             if value is None or value == "":
216:                 raise ValueError(f"文档元数据 {key} 为空: {source_path}")
217:             if isinstance(value, (str, int, float, bool)):
218:                 continue
219:             raise ValueError(
220:                 f"文档元数据 {key} 必须是 str/int/float/bool, 当前为 {type(value).__name__}: "
221:                 f"{source_path}"
222:             )
223: 
224:     @staticmethod
225:     def _document_ids(documents: Iterable[Document]) -> List[str]:
226:         return [str(document.metadata["chunk_id"]) for document in documents]
227: 
228:     # --------------------------------------------------------------- 处理流程
229:     def process_policy_documents(
230:         self,
231:         directory: str = DEFAULT_POLICY_DIR,
232:         reset: bool = False,
233:     ) -> List[str]:
234:         """同步处理政策文档目录并写入向量库。"""
235:         documents, _ = self._parse_directory(directory, source_type="policy")
236:         if reset:
237:             self.vector_store.reset_policy_collection()
238:         ids = self.vector_store.upsert_policy_documents(
239:             documents, self._document_ids(documents)
240:         )
241:         logger.info("政策文档向量化完成", chunks=len(ids))
242:         return ids
243: 
244:     def process_manual_documents(
245:         self,
246:         directory: str = DEFAULT_MANUAL_DIR,
247:         reset: bool = False,
248:     ) -> List[str]:
249:         """同步处理说明书文档目录并写入向量库。"""
250:         documents, _ = self._parse_directory(directory, source_type="manual")
251:         if reset:
252:             self.vector_store.reset_manual_collection()
253:         ids = self.vector_store.upsert_manual_documents(
254:             documents, self._document_ids(documents)
255:         )
256:         logger.info("说明书文档向量化完成", chunks=len(ids))
257:         return ids
258: 
259:     async def aprocess_policy_documents(
260:         self,
261:         directory: str = DEFAULT_POLICY_DIR,
262:         reset: bool = False,
263:     ) -> List[str]:
264:         """异步处理政策文档目录并写入向量库（真异步）。"""
265:         documents, _ = await self._aparse_directory(directory, source_type="policy")
266:         manager = await self._aget_vector_store()
267:         if reset:
268:             await anyio.to_thread.run_sync(manager.reset_policy_collection)
269:         ids = await manager.aupsert_policy_documents(
270:             documents, self._document_ids(documents)
271:         )
272:         logger.info("政策文档向量化完成(异步)", chunks=len(ids))
273:         return ids
274: 
275:     async def aprocess_manual_documents(
276:         self,
277:         directory: str = DEFAULT_MANUAL_DIR,
278:         reset: bool = False,
279:     ) -> List[str]:
280:         """异步处理说明书文档目录并写入向量库（真异步）。"""
281:         documents, _ = await self._aparse_directory(directory, source_type="manual")
282:         manager = await self._aget_vector_store()
283:         if reset:
284:             await anyio.to_thread.run_sync(manager.reset_manual_collection)
285:         ids = await manager.aupsert_manual_documents(
286:             documents, self._document_ids(documents)
287:         )
288:         logger.info("说明书文档向量化完成(异步)", chunks=len(ids))
289:         return ids
290: 
291: 
292:     def _parse_directory(
293:         self,
294:         directory: str,
295:         *,
296:         source_type: str,
297:     ) -> tuple[List[Document], List[ParsedDocument]]:
298:         """同步解析目录；任一文件失败则整体不进入写入阶段。"""
299:         files = self.discover_files(directory)
300:         if not files:
301:             raise FileNotFoundError(f"文档目录中没有可解析的文件: {directory}")
302: 
303:         documents: List[Document] = []
304:         parsed_documents: List[ParsedDocument] = []
305:         failures: List[str] = []
306: 
307:         for file_path in files:
308:             logger.info("解析文档", file=file_path, source_type=source_type)
309:             try:
310:                 if source_type == "policy":
311:                     file_documents, parsed = self.build_policy_documents(file_path)
312:                 else:
313:                     file_documents, parsed = self.build_manual_documents(file_path)
314:                 documents.extend(file_documents)
315:                 parsed_documents.append(parsed)
316:             except (FileNotFoundError, PermissionError, UnicodeDecodeError, ValueError) as e:
317:                 logger.error("解析文档失败", file=file_path, error=str(e))
318:                 failures.append(f"{file_path}: {e}")
319: 
320:         if failures:
321:             raise ValueError(
322:                 f"{len(failures)} 个{source_type}文件解析失败: {'; '.join(failures)}"
323:             )
324:         if not documents:
325:             raise ValueError(f"{source_type}文档没有可向量化的文本内容: {directory}")
326: 
327:         return documents, parsed_documents
328: 
329:     async def _aparse_directory(
330:         self,
331:         directory: str,
332:         *,
333:         source_type: str,
334:     ) -> tuple[List[Document], List[ParsedDocument]]:
335:         """异步解析目录；文件解析在线程池中执行，embedding 写入由调用方 await。"""
336:         files = await anyio.to_thread.run_sync(self.discover_files, directory)
337:         if not files:
338:             raise FileNotFoundError(f"文档目录中没有可解析的文件: {directory}")
339: 
340:         documents: List[Document] = []
341:         parsed_documents: List[ParsedDocument] = []
342:         failures: List[str] = []
343: 
344:         for file_path in files:
345:             logger.info("解析文档(异步)", file=file_path, source_type=source_type)
346:             try:
347:                 if source_type == "policy":
348:                     file_documents, parsed = await anyio.to_thread.run_sync(
349:                         self.build_policy_documents, file_path
350:                     )
351:                 else:
352:                     file_documents, parsed = await anyio.to_thread.run_sync(
353:                         self.build_manual_documents, file_path
354:                     )
355:                 documents.extend(file_documents)
356:                 parsed_documents.append(parsed)
357:             except (FileNotFoundError, PermissionError, UnicodeDecodeError, ValueError) as e:
358:                 logger.error("解析文档失败(异步)", file=file_path, error=str(e))
359:                 failures.append(f"{file_path}: {e}")
360: 
361:         if failures:
362:             raise ValueError(
363:                 f"{len(failures)} 个{source_type}文件解析失败: {'; '.join(failures)}"
364:             )
365:         if not documents:
366:             raise ValueError(f"{source_type}文档没有可向量化的文本内容: {directory}")
367: 
368:         return documents, parsed_documents
369: 
370: 
371: # CLI 统一收敛的异常类型（目录/文件、编码、格式、向量库、embedding 接口）
372: INGEST_ERRORS = (
373:     FileNotFoundError,
374:     PermissionError,
375:     UnicodeDecodeError,
376:     ValueError,
377:     chromadb.errors.ChromaError,
378:     openai.APIError,
379: )
380: 
381: 
382: def _parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
383:     parser = argparse.ArgumentParser(description="把 raw_data 下的政策/说明书文档向量化到 ChromaDB")
384:     parser.add_argument("--policy-dir", default=DEFAULT_POLICY_DIR, help="政策文档目录")
385:     parser.add_argument("--manual-dir", default=DEFAULT_MANUAL_DIR, help="说明书文档目录")
386:     parser.add_argument("--reset", action="store_true", help="先清空已有集合再向量化, 避免重复数据")
387:     parser.add_argument("--chunk-size", type=int, default=CHUNK_SIZE, help="切块最大字符数")
388:     parser.add_argument("--overlap", type=int, default=CHUNK_OVERLAP, help="正文块重叠字符数")
389:     parser.add_argument("--ocr-fallback", action="store_true", help="对低质量 PDF 页面启用 OCR")
390:     parser.add_argument("--caption-images", action="store_true", help="为 PDF 图片生成检索 caption")
391:     parser.add_argument("--vision-model", default=None, help="图片 caption 使用的视觉模型")
392:     return parser.parse_args(argv)
393: 
394: 
395: async def _ingest(args: argparse.Namespace) -> int:
396:     """执行向量化流程，返回进程退出码。"""
397:     processor = DocumentProcessor(
398:         ocr_fallback=args.ocr_fallback,
399:         caption_images=args.caption_images,
400:         vision_model=args.vision_model,
401:         chunk_size=args.chunk_size,
402:         overlap=args.overlap,
403:     )
404:     exit_code = 0
405: 
406:     print("=== 开始文档向量化处理 ===")
407: 
408:     print("1. 处理政策文档 ...")
409:     try:
410:         policy_ids = await processor.aprocess_policy_documents(args.policy_dir, reset=args.reset)
411:         print(f"   政策文档块入库: {len(policy_ids)}")
412:     except INGEST_ERRORS as e:
413:         logger.error("政策文档向量化失败", error=str(e))
414:         print(f"   [失败] 政策文档: {e}")
415:         exit_code = 1
416: 
417:     print("2. 处理说明书文档 ...")
418:     try:
419:         manual_ids = await processor.aprocess_manual_documents(args.manual_dir, reset=args.reset)
420:         print(f"   说明书文档块入库: {len(manual_ids)}")
421:     except INGEST_ERRORS as e:
422:         logger.error("说明书文档向量化失败", error=str(e))
423:         print(f"   [失败] 说明书文档: {e}")
424:         exit_code = 1
425: 
426:     print("3. 当前集合数量")
427:     manager = await processor._aget_vector_store()
428:     for collection_name in ("policy_docs", "manual_docs"):
429:         try:
430:             count = await anyio.to_thread.run_sync(
431:                 manager.get_collection_count, collection_name
432:             )
433:             print(f"   {collection_name}: {count}")
434:         except (chromadb.errors.ChromaError, ValueError) as e:
435:             logger.error("读取集合数量失败", collection=collection_name, error=str(e))
436:             exit_code = 1
437: 
438:     print("=== 处理结束 ===")
439:     return exit_code
440: 
441: 
442: def main() -> None:
443:     args = _parse_args()
444:     try:
445:         exit_code = asyncio.run(_ingest(args))
446:     except KeyboardInterrupt:
447:         print("已中断")
448:         sys.exit(130)
449:     sys.exit(exit_code)
450: 
451: 
452: if __name__ == "__main__":
453:     main()

---

## Assistant

_Thinking:_

Now read document_quality.py, chunker.py, vector_store.py, manual_retriever, build_knowledge_base script, and pdf_quality check. Also settings for VISION/embedding config. Let's read in parallel.

**Tool: read**

**Input:**
```json
{
  "path": "/Users/frank/Documents/customer_service_aiagent/rag/document_quality.py"
}
```

Read file /Users/frank/Documents/customer_service_aiagent/rag/document_quality.py, lines 1-270
1: """PDF 页面质量检测。
2: 
3: 这里只根据页面真实文本、OCR 置信度和页面结构做判断，不猜测或补写业务内容。
4: 判定规则迁移自 raw_data/manual_docs/pdf_quanlity_check.py，并修复了目录页省略号
5: 被当成异常字符、以及“标题 + 页码”残片无法识别的问题。
6: """
7: 
8: from __future__ import annotations
9: 
10: import re
11: from dataclasses import dataclass
12: from typing import Literal, Sequence
13: 
14: QualitySource = Literal["native", "ocr", "image_caption"]
15: 
16: # 页码可能单独占一行，也可能出现在标题后面。统一按“整行”删除，避免把正文数字误删。
17: PAGE_NUMBER_PATTERNS = (
18:     r"-?\s*\d{1,4}\s*-?",
19:     r"第\s*\d+\s*页",
20:     r"\d+\s*/\s*\d+",
21:     r"page\s+\d+",
22: )
23: 
24: # 常见中英文标点与排版符号。省略号、间隔号是目录/版面中真实存在的符号，不应算乱码。
25: ALLOWED_PUNCTUATION = set(
26:     "，。、；：？！“”‘’（）《》〈〉【】「」『』…·—–－-"
27:     ",.;:?!()[]{}<>/\\|_=+*%￥$#@&~`^"
28:     "℃°±×÷≤≥Ω①②③④⑤⑥⑦⑧⑨⑩•▪◆※√→←↑↓"
29: )
30: 
31: 
32: # 单行识别分低于该值，视为这一行不可用
33: LOW_LINE_SCORE = 0.50
34: # p10 低于该值，说明这一页最差的那批行已经不可靠
35: SUSPECT_OCR_P10 = 0.60
36: # 低分行占比达到该比例，说明这一页存在系统性识别问题
37: SUSPECT_LOW_LINE_RATIO = 0.10
38: # 低分行占比达到该比例，说明这一页大部分内容不可用
39: BROKEN_LOW_LINE_RATIO = 0.20
40: 
41: 
42: @dataclass(frozen=True)
43: class OcrStats:
44:     """一页 OCR 逐行识别分数的真实统计结果。
45: 
46:     只用均值是不够的: 一页 50 行里 45 行清晰、5 行乱码时均值仍有 0.92，
47:     脏行照样进索引。因此同时记录最差分位数（p10）和低分行占比，
48:     让判定落在“最差的那部分行”上，而不是被行数稀释的平均水平。
49:     """
50: 
51:     line_count: int
52:     mean: float
53:     p10: float
54:     low_ratio: float
55: 
56:     def as_dict(self) -> dict[str, float | int]:
57:         """写入质量报告时使用的扁平结构。"""
58:         return {
59:             "line_count": self.line_count,
60:             "mean": self.mean,
61:             "p10": self.p10,
62:             "low_ratio": self.low_ratio,
63:         }
64: 
65: 
66: def _percentile(sorted_values: Sequence[float], ratio: float) -> float:
67:     """在已排序序列上做线性插值取分位数。"""
68:     if not sorted_values:
69:         return 0.0
70:     position = ratio * (len(sorted_values) - 1)
71:     lower = int(position)
72:     upper = min(lower + 1, len(sorted_values) - 1)
73:     weight = position - lower
74:     return sorted_values[lower] * (1.0 - weight) + sorted_values[upper] * weight
75: 
76: 
77: def summarize_ocr_scores(scores: Sequence[float]) -> OcrStats | None:
78:     """把逐行识别分汇总成统计量。
79: 
80:     非数值或超出 0-1 范围的分数不参与统计，不做任何填充假设；
81:     一个有效分数都没有时返回 None，表示这一页没有 OCR 结果。
82:     """
83:     valid: list[float] = []
84:     for raw_value in scores:
85:         try:
86:             score = float(raw_value)
87:         except (TypeError, ValueError):
88:             continue
89:         if 0.0 <= score <= 1.0:
90:             valid.append(score)
91: 
92:     if not valid:
93:         return None
94: 
95:     valid.sort()
96:     low_line_count = sum(1 for score in valid if score < LOW_LINE_SCORE)
97:     return OcrStats(
98:         line_count=len(valid),
99:         mean=round(sum(valid) / len(valid), 4),
100:         p10=round(_percentile(valid, 0.10), 4),
101:         low_ratio=round(low_line_count / len(valid), 4),
102:     )
103: 
104: 
105: 
106: @dataclass(frozen=True)
107: class PageQuality:
108:     """单页质量信息。
109: 
110:     source 表示最终采用哪一层文本；indexed 表示最终是否进入索引；
111:     skip_reason 只在 indexed=False 时有值，便于构建报告解释“为什么跳过”。
112:     """
113: 
114:     page: int
115:     text_length: int
116:     source: QualitySource = "native"
117:     ocr_stats: OcrStats | None = None
118:     issues: tuple[str, ...] = ()
119:     indexed: bool = True
120:     skip_reason: str | None = None
121: 
122: 
123: def effective_length(text: str) -> int:
124:     """返回去掉空白后的有效字符数。"""
125:     return len(re.sub(r"\s", "", text or ""))
126: 
127: 
128: def _strip_page_number_lines(text: str) -> str:
129:     """删除所有“纯页码行”，保留正文行。"""
130:     kept_lines: list[str] = []
131:     for line in (text or "").splitlines():
132:         stripped = line.strip()
133:         if stripped and any(
134:             re.fullmatch(pattern, stripped, flags=re.IGNORECASE)
135:             for pattern in PAGE_NUMBER_PATTERNS
136:         ):
137:             continue
138:         kept_lines.append(line)
139:     return "\n".join(kept_lines)
140: 
141: 
142: def is_page_num_only(text: str) -> bool:
143:     """判断页面是否只剩页码，或只剩“标题 + 页码”这类无检索价值的残片。"""
144:     if not (text or "").strip():
145:         return False
146:     return effective_length(_strip_page_number_lines(text)) < 10
147: 
148: 
149: def _is_allowed_char(char: str) -> bool:
150:     if char.isalnum() or char.isspace():
151:         return True
152:     if "\u4e00" <= char <= "\u9fff":
153:         return True
154:     return char in ALLOWED_PUNCTUATION
155: 
156: 
157: def is_garbled(text: str) -> bool:
158:     """判断文本是否乱码。
159: 
160:     替换符/``(cid:N)`` 属于明确的解码失败；其他字符按“异常字符占比”判定。
161:     目录中的 ``……``、间隔号等合法排版符号已列入白名单，不参与异常字符统计。
162:     """
163:     content = text or ""
164:     total = len(content)
165:     if total == 0:
166:         return False
167: 
168:     bad_count = content.count("\ufffd") + len(re.findall(r"\(cid:\d+\)", content))
169:     weird_count = sum(1 for char in content if not _is_allowed_char(char))
170:     return bad_count / total > 0.10 or weird_count / total > 0.30
171: 
172: 
173: def _ocr_quality_issues(stats: OcrStats) -> list[str]:
174:     """按 p10 与低分行占比判定 OCR 质量，不使用会被行数稀释的均值。
175: 
176:     两个指标互补：
177:     - 45 行 0.99 + 5 行 0.30：均值 0.92 看不出问题，low_ratio=10% 能抓到；
178:     - 20 行里 3 行 0.55：没有低于 0.50 的行（low_ratio=0），p10=0.55 能抓到。
179:     """
180:     if stats.p10 < LOW_LINE_SCORE or stats.low_ratio >= BROKEN_LOW_LINE_RATIO:
181:         return ["low_ocr_confidence", "needs_review"]
182:     if stats.p10 < SUSPECT_OCR_P10 or stats.low_ratio >= SUSPECT_LOW_LINE_RATIO:
183:         return ["suspect_ocr", "needs_review"]
184:     return []
185: 
186: 
187: def assess_page_quality(
188:     text: str,
189:     page: int,
190:     *,
191:     source: QualitySource = "native",
192:     ocr_stats: OcrStats | None = None,
193:     has_images: bool = False,
194: ) -> PageQuality:
195:     """根据一层文本生成页面质量信息，不决定是否入库。"""
196:     text = text or ""
197:     length = effective_length(text)
198:     issues: list[str] = []
199: 
200:     # 先识别“标题 + 页码/纯页码”残片：即使有效字符少于 5 个，也应归为
201:     # page_num_only，而不是笼统的 blank，构建报告才能解释具体原因。
202:     if is_page_num_only(text):
203:         issues.append("page_num_only")
204:     elif length < 5:
205:         # 无文本但有图片时标记 image_only，交给 caption 决定是否可索引。
206:         issues.append("image_only" if has_images else "blank")
207:     elif is_garbled(text):
208:         issues.append("garbled")
209:     elif length < 30:
210:         issues.append("too_short")
211: 
212:     if source == "ocr" and ocr_stats is not None:
213:         issues.extend(_ocr_quality_issues(ocr_stats))
214: 
215:     return PageQuality(
216:         page=page,
217:         text_length=length,
218:         source=source,
219:         ocr_stats=ocr_stats,
220:         issues=tuple(issues),
221:     )
222: 
223: 
224: def decide_page_indexing(
225:     quality: PageQuality,
226:     *,
227:     has_table: bool = False,
228:     has_caption: bool = False,
229: ) -> tuple[bool, str | None]:
230:     """决定这一页是否进入索引，并返回可写入报告的跳过原因。"""
231:     issues = set(quality.issues)
232: 
233:     if "blank" in issues:
234:         return False, "空白页，无有效文本"
235:     if "page_num_only" in issues:
236:         return False, "仅页码或标题+页码残片，无有效正文"
237:     if "garbled" in issues:
238:         return False, "文本乱码，未通过质量检测"
239:     if "low_ocr_confidence" in issues:
240:         return False, "OCR 置信度过低，需人工复核"
241:     if "suspect_ocr" in issues:
242:         return False, "OCR 置信度偏低，默认不入库"
243: 
244:     if "too_short" in issues or "image_only" in issues:
245:         if has_table or has_caption:
246:             return True, None
247:         return False, "有效文本过短且没有表格/图片 caption"
248: 
249:     return True, None
250: 
251: 
252: def with_indexing_decision(
253:     quality: PageQuality,
254:     *,
255:     has_table: bool = False,
256:     has_caption: bool = False,
257: ) -> PageQuality:
258:     """返回带有最终入库决策的 PageQuality。"""
259:     indexed, skip_reason = decide_page_indexing(
260:         quality, has_table=has_table, has_caption=has_caption
261:     )
262:     return PageQuality(
263:         page=quality.page,
264:         text_length=quality.text_length,
265:         source=quality.source,
266:         ocr_stats=quality.ocr_stats,
267:         issues=quality.issues,
268:         indexed=indexed,
269:         skip_reason=skip_reason,
270:     )

**Tool: read**

**Input:**
```json
{
  "path": "/Users/frank/Documents/customer_service_aiagent/rag/chunker.py"
}
```

Read file /Users/frank/Documents/customer_service_aiagent/rag/chunker.py, lines 1-384
1: """文档切块。
2: 
3: ``chunk_by_chars`` 保留为通用字符切块工具；知识库构建使用
4: ``chunk_by_sections``，按 (section, page) 分组并保留表格/安全提示块。
5: """
6: 
7: from __future__ import annotations
8: 
9: import re
10: from dataclasses import dataclass, field
11: from typing import Iterable, Mapping
12: 
13: from rag.document_parser import BlockType, ParsedBlock, Scalar
14: 
15: DEFAULT_CHUNK_SIZE = 500
16: DEFAULT_CHUNK_OVERLAP = 50
17: DEFAULT_MIN_CHARS = 120
18: MIN_MEANINGFUL_CHARS = 10
19: 
20: PROTECTED_KEYWORDS = ("警告", "注意", "切勿", "必须", "禁止")
21: 
22: 
23: @dataclass(frozen=True)
24: class Chunk:
25:     """切块结果；chunk_index 由最终输出顺序统一编号。"""
26: 
27:     content: str
28:     section: str | None
29:     page: int | None
30:     block_type: BlockType
31:     chunk_index: int
32:     char_count: int
33:     metadata: Mapping[str, Scalar] = field(default_factory=dict)
34: 
35: 
36: @dataclass(frozen=True)
37: class _ChunkDraft:
38:     content: str
39:     section: str | None
40:     page: int | None
41:     block_type: BlockType
42:     metadata: Mapping[str, Scalar] = field(default_factory=dict)
43: 
44: 
45: 
46: def chunk_by_chars(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
47:     """将文本按字符数分割成块（保留原有通用接口）。"""
48:     if not text:
49:         raise ValueError("输入文本不能为空")
50:     if chunk_size <= 0:
51:         raise ValueError(f"chunk_size 必须为正整数，当前值: {chunk_size}")
52:     if overlap < 0:
53:         raise ValueError(f"overlap 不能为负数，当前值: {overlap}")
54:     if overlap >= chunk_size:
55:         raise ValueError(
56:             f"overlap 必须小于 chunk_size，当前值: overlap={overlap}, chunk_size={chunk_size}"
57:         )
58: 
59:     if len(text) <= chunk_size:
60:         return [text]
61: 
62:     chunks: list[str] = []
63:     start = 0
64:     while start < len(text):
65:         end = min(start + chunk_size, len(text))
66:         chunks.append(text[start:end])
67:         if end == len(text):
68:             break
69:         start = end - overlap
70:     return chunks
71: 
72: 
73: def chunk_by_sections(
74:     blocks: Iterable[ParsedBlock],
75:     max_chars: int = DEFAULT_CHUNK_SIZE,
76:     overlap: int = DEFAULT_CHUNK_OVERLAP,
77:     min_chars: int = DEFAULT_MIN_CHARS,
78:     *,
79:     chunk_size: int | None = None,
80: ) -> list[Chunk]:
81:     """按 (section, page) 分组切块。
82: 
83:     - 正文按中文句末标点切分，并保留 overlap；
84:     - 表格/图片 caption/含安全提示关键词的块整块保留；
85:     - 表格超长时按行拆分，并重复表头；
86:     - 过短正文块优先与同组相邻正文块合并。
87: 
88:     ``chunk_size`` 是旧调用方的别名，内部统一使用 ``max_chars``。
89:     """
90:     if chunk_size is not None:
91:         if max_chars != DEFAULT_CHUNK_SIZE and max_chars != chunk_size:
92:             raise ValueError("max_chars 与 chunk_size 同时提供且值不一致")
93:         max_chars = chunk_size
94: 
95:     _validate_chunk_options(max_chars, overlap, min_chars)
96: 
97:     groups = _group_consecutive_blocks(blocks)
98:     raw_chunks: list[_ChunkDraft] = []
99:     for group in groups:
100:         raw_chunks.extend(
101:             _chunk_group(
102:                 group,
103:                 chunk_size=max_chars,
104:                 overlap=overlap,
105:                 min_chars=min_chars,
106:             )
107:         )
108: 
109:     meaningful_chunks = [
110:         chunk
111:         for chunk in raw_chunks
112:         if _effective_length(chunk.content) >= MIN_MEANINGFUL_CHARS
113:     ]
114:     return [
115:         Chunk(
116:             content=chunk.content,
117:             section=chunk.section,
118:             page=chunk.page,
119:             block_type=chunk.block_type,
120:             chunk_index=index,
121:             char_count=len(chunk.content),
122:             metadata=dict(chunk.metadata),
123:         )
124:         for index, chunk in enumerate(meaningful_chunks)
125:     ]
126: 
127: 
128: def _validate_chunk_options(chunk_size: int, overlap: int, min_chars: int) -> None:
129:     if chunk_size <= 0:
130:         raise ValueError(f"chunk_size 必须为正整数，当前值: {chunk_size}")
131:     if overlap < 0:
132:         raise ValueError(f"overlap 不能为负数，当前值: {overlap}")
133:     if overlap >= chunk_size:
134:         raise ValueError(
135:             f"overlap 必须小于 chunk_size，当前值: overlap={overlap}, chunk_size={chunk_size}"
136:         )
137:     if min_chars < 0:
138:         raise ValueError(f"min_chars 不能为负数，当前值: {min_chars}")
139: 
140: 
141: def _group_consecutive_blocks(blocks: Iterable[ParsedBlock]) -> list[list[ParsedBlock]]:
142:     groups: list[list[ParsedBlock]] = []
143:     current: list[ParsedBlock] = []
144:     current_key: tuple[str | None, int | None] | None = None
145: 
146:     for block in blocks:
147:         if not block.text.strip():
148:             continue
149:         block_key = (block.section, block.page)
150:         if current and block_key != current_key:
151:             groups.append(current)
152:             current = []
153:         current.append(block)
154:         current_key = block_key
155: 
156:     if current:
157:         groups.append(current)
158:     return groups
159: 
160: 
161: def _chunk_group(
162:     group: list[ParsedBlock],
163:     *,
164:     chunk_size: int,
165:     overlap: int,
166:     min_chars: int,
167: ) -> list[_ChunkDraft]:
168:     section = group[0].section
169:     page = group[0].page
170:     chunks: list[_ChunkDraft] = []
171:     text_buffer: list[str] = []
172:     buffer_metadata: dict[str, Scalar] = {}
173: 
174:     def flush_text_buffer() -> None:
175:         nonlocal text_buffer, buffer_metadata
176:         text = "\n".join(text_buffer).strip()
177:         if text:
178:             chunks.extend(
179:                 _ChunkDraft(
180:                     content=piece,
181:                     section=section,
182:                     page=page,
183:                     block_type="text",
184:                     metadata=dict(buffer_metadata),
185:                 )
186:                 for piece in _split_text(text, chunk_size=chunk_size, overlap=overlap)
187:             )
188:         text_buffer = []
189:         buffer_metadata = {}
190: 
191:     for block in group:
192:         text = block.text.strip()
193:         if not text:
194:             continue
195:         if _is_protected_block(block):
196:             flush_text_buffer()
197:             chunks.extend(
198:                 _ChunkDraft(
199:                     content=piece,
200:                     section=section,
201:                     page=page,
202:                     block_type=block.block_type,
203:                     metadata=dict(block.metadata),
204:                 )
205:                 for piece in _split_protected_text(
206:                     text, block_type=block.block_type, chunk_size=chunk_size
207:                 )
208:             )
209:         else:
210:             text_buffer.append(text)
211:             buffer_metadata.update(block.metadata)
212: 
213:     flush_text_buffer()
214:     return _merge_short_chunks(chunks, chunk_size=chunk_size, min_chars=min_chars)
215: 
216: 
217: def _is_protected_block(block: ParsedBlock) -> bool:
218:     if block.block_type in {"table", "image_caption"}:
219:         return True
220:     return any(keyword in block.text for keyword in PROTECTED_KEYWORDS)
221: 
222: 
223: def _merge_short_chunks(
224:     chunks: list[_ChunkDraft],
225:     *,
226:     chunk_size: int,
227:     min_chars: int,
228: ) -> list[_ChunkDraft]:
229:     """把同组相邻的过短正文块并入前一块，不跨表格/安全提示块合并。"""
230:     if not chunks:
231:         return chunks
232: 
233:     merged = [chunks[0]]
234:     for current in chunks[1:]:
235:         previous = merged[-1]
236:         can_merge = (
237:             len(current.content) < min_chars
238:             and current.block_type == "text"
239:             and previous.block_type == "text"
240:             and len(previous.content) + 1 + len(current.content) <= chunk_size
241:         )
242:         if can_merge:
243:             metadata = dict(previous.metadata)
244:             metadata.update(current.metadata)
245:             merged[-1] = _ChunkDraft(
246:                 content=f"{previous.content}\n{current.content}",
247:                 section=current.section,
248:                 page=current.page,
249:                 block_type="text",
250:                 metadata=metadata,
251:             )
252:         else:
253:             merged.append(current)
254:     return merged
255: 
256: 
257: def _split_text(text: str, *, chunk_size: int, overlap: int) -> list[str]:
258:     """按句末标点/换行切分，再按长度打包。"""
259:     segments = [
260:         segment.strip()
261:         for segment in re.split(r"(?<=[。！？；!?])\s*|\n+", text)
262:         if segment.strip()
263:     ]
264:     if not segments:
265:         return []
266: 
267:     chunks: list[str] = []
268:     current = ""
269:     for segment in segments:
270:         if len(segment) > chunk_size:
271:             if current:
272:                 chunks.append(current)
273:                 current = ""
274:             chunks.extend(_hard_split(segment, chunk_size, overlap))
275:             continue
276: 
277:         if not current:
278:             current = segment
279:         elif len(current) + len(segment) <= chunk_size:
280:             current += segment
281:         else:
282:             chunks.append(current)
283:             prefix = current[-overlap:] if overlap else ""
284:             candidate = f"{prefix}{segment}"
285:             current = candidate if len(candidate) <= chunk_size else segment
286: 
287:     if current:
288:         chunks.append(current)
289:     return chunks
290: 
291: 
292: def _hard_split(text: str, chunk_size: int, overlap: int) -> list[str]:
293:     if len(text) <= chunk_size:
294:         return [text]
295: 
296:     pieces: list[str] = []
297:     start = 0
298:     while start < len(text):
299:         end = min(start + chunk_size, len(text))
300:         pieces.append(text[start:end])
301:         if end == len(text):
302:             break
303:         start = end - overlap
304:     return pieces
305: 
306: 
307: 
308: def _split_protected_text(text: str, *, block_type: BlockType, chunk_size: int) -> list[str]:
309:     """保护块超长时按行拆分；表格重复表头。"""
310:     if len(text) <= chunk_size:
311:         return [text]
312: 
313:     if block_type != "table":
314:         return _split_by_lines(text, chunk_size)
315: 
316:     lines = text.splitlines()
317:     if not lines:
318:         return []
319:     header_count = 2 if len(lines) > 1 and _is_markdown_table_separator(lines[1]) else 1
320:     header_lines = lines[:header_count]
321:     body_lines = lines[header_count:]
322:     header_text = "\n".join(header_lines)
323: 
324:     if len(header_text) >= chunk_size:
325:         return _hard_split(text, chunk_size, 0)
326: 
327:     chunks: list[str] = []
328:     current_rows: list[str] = []
329: 
330:     def flush_rows() -> None:
331:         nonlocal current_rows
332:         if current_rows:
333:             chunks.append("\n".join(header_lines + current_rows))
334:         current_rows = []
335: 
336:     for row in body_lines:
337:         candidate = "\n".join(header_lines + current_rows + [row])
338:         if len(candidate) <= chunk_size:
339:             current_rows.append(row)
340:             continue
341: 
342:         flush_rows()
343:         if len(row) + len(header_text) + 1 <= chunk_size:
344:             current_rows = [row]
345:             continue
346: 
347:         # 单行本身超过 chunk_size：保留表头后硬切该行。
348:         available = max(chunk_size - len(header_text) - 1, 1)
349:         for piece in _hard_split(row, available, 0):
350:             chunks.append("\n".join(header_lines + [piece]))
351: 
352:     flush_rows()
353:     return chunks
354: 
355: 
356: def _split_by_lines(text: str, chunk_size: int) -> list[str]:
357:     lines = text.splitlines()
358:     chunks: list[str] = []
359:     current = ""
360:     for line in lines:
361:         if len(line) > chunk_size:
362:             if current:
363:                 chunks.append(current)
364:                 current = ""
365:             chunks.extend(_hard_split(line, chunk_size, 0))
366:             continue
367:         candidate = f"{current}\n{line}" if current else line
368:         if len(candidate) <= chunk_size:
369:             current = candidate
370:         else:
371:             if current:
372:                 chunks.append(current)
373:             current = line
374:     if current:
375:         chunks.append(current)
376:     return chunks
377: 
378: 
379: def _is_markdown_table_separator(line: str) -> bool:
380:     return bool(re.fullmatch(r"\s*\|?[\s:|-]+\|?\s*", line))
381: 
382: 
383: def _effective_length(text: str) -> int:
384:     return len(re.sub(r"\s", "", text))

**Tool: read**

**Input:**
```json
{
  "path": "/Users/frank/Documents/customer_service_aiagent/scripts/build_knowledge_base.py"
}
```

Read file /Users/frank/Documents/customer_service_aiagent/scripts/build_knowledge_base.py, lines 1-453
1: """知识库构建脚本。
2: 
3: 用法（项目根目录）：
4:     python -m scripts.build_knowledge_base --source all
5:     python -m scripts.build_knowledge_base --source policy --dry-run
6:     python -m scripts.build_knowledge_base --reset --source policy
7: 
8: 流程：
9: 1. 解析选中的真实文档；任一文件失败则只生成报告、不写向量库；
10: 2. 生成稳定的 chunk_id（document_id::page::chunk_index）；
11: 3. 先 upsert，再删除该 document_id 的旧块，保证重复构建幂等；
12: 4. 无论成功或失败都写入 reports/knowledge_base/build_report.json 与 quality_report.json。
13: """
14: 
15: from __future__ import annotations
16: 
17: import argparse
18: import asyncio
19: import hashlib
20: import json
21: import sys
22: from datetime import datetime, timezone
23: from pathlib import Path
24: from typing import Any
25: 
26: import anyio.to_thread
27: import chromadb
28: import openai
29: 
30: from core.logger import logger
31: from rag.document_parser import DEFAULT_REPORT_DIR, ParsedDocument
32: from rag.document_processor import (
33:     DEFAULT_MANUAL_DIR,
34:     DEFAULT_POLICY_DIR,
35:     DocumentProcessor,
36: )
37: from rag.vector_store import (
38:     MANUAL_COLLECTION_NAME,
39:     POLICY_COLLECTION_NAME,
40:     VectorStoreManager,
41:     get_vector_store_manager,
42: )
43: 
44: PROJECT_ROOT = Path(__file__).parent.parent
45: 
46: SOURCE_COLLECTIONS = {
47:     "policy": POLICY_COLLECTION_NAME,
48:     "manual": MANUAL_COLLECTION_NAME,
49: }
50: 
51: BUILD_ERRORS = (
52:     FileNotFoundError,
53:     PermissionError,
54:     UnicodeDecodeError,
55:     ValueError,
56:     OSError,
57:     chromadb.errors.ChromaError,
58:     openai.APIError,
59: )
60: 
61: 
62: def _now() -> str:
63:     return datetime.now(timezone.utc).isoformat()
64: 
65: 
66: def _finish_report(report: dict[str, Any]) -> None:
67:     report["finished_at"] = _now()
68:     started_at = datetime.fromisoformat(report["started_at"])
69:     finished_at = datetime.fromisoformat(report["finished_at"])
70:     report["elapsed_seconds"] = round((finished_at - started_at).total_seconds(), 2)
71: 
72: 
73: def _display_path(path: str | Path) -> str:
74:     source = Path(path)
75:     try:
76:         return str(source.resolve().relative_to(PROJECT_ROOT))
77:     except ValueError:
78:         return str(source)
79: 
80: 
81: def _chunk_lengths(documents: list[Any]) -> dict[str, int]:
82:     lengths = [len(document.page_content) for document in documents]
83:     if not lengths:
84:         return {"min": 0, "max": 0, "avg": 0}
85:     return {
86:         "min": min(lengths),
87:         "max": max(lengths),
88:         "avg": round(sum(lengths) / len(lengths), 2),
89:     }
90: 
91: 
92: def _skipped_pages(parsed: ParsedDocument) -> list[dict[str, Any]]:
93:     return [
94:         {
95:             "page": quality.page,
96:             "issues": list(quality.issues),
97:             "reason": quality.skip_reason,
98:             "text_length": quality.text_length,
99:             "source": quality.source,
100:             "ocr_stats": quality.ocr_stats.as_dict() if quality.ocr_stats else None,
101:         }
102:         for quality in parsed.page_qualities
103:         if not quality.indexed
104:     ]
105: 
106: 
107: def _quality_pages(file_path: str, parsed: ParsedDocument) -> dict[str, Any]:
108:     return {
109:         "file_path": _display_path(file_path),
110:         "source_type": parsed.source_type,
111:         "pages": [
112:             {
113:                 "page": quality.page,
114:                 "text_length": quality.text_length,
115:                 "source": quality.source,
116:                 "ocr_stats": quality.ocr_stats.as_dict() if quality.ocr_stats else None,
117:                 "issues": list(quality.issues),
118:                 "indexed": quality.indexed,
119:                 "skip_reason": quality.skip_reason,
120:             }
121:             for quality in parsed.page_qualities
122:         ],
123:     }
124: 
125: 
126: def _write_report(report_dir: str | Path, filename: str, payload: dict[str, Any]) -> Path:
127:     directory = Path(report_dir)
128:     directory.mkdir(parents=True, exist_ok=True)
129:     path = directory / filename
130:     path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
131:     return path
132: 
133: 
134: async def _parse_files(
135:     processor: DocumentProcessor,
136:     selections: list[tuple[str, str]],
137:     report: dict[str, Any],
138:     quality_files: list[dict[str, Any]],
139: ) -> tuple[list[dict[str, Any]], list[tuple[dict[str, Any], ParsedDocument, list[Any]]]]:
140:     """解析所有选中文件；返回报告条目和可写入的成功结果。"""
141:     file_results: list[dict[str, Any]] = []
142:     successful: list[tuple[dict[str, Any], ParsedDocument, list[Any]]] = []
143: 
144:     for source_type, directory in selections:
145:         try:
146:             files = await anyio.to_thread.run_sync(processor.discover_files, directory)
147:         except BUILD_ERRORS as e:
148:             logger.error("扫描目录失败", directory=directory, error=str(e))
149:             report["errors"].append({"file_path": directory, "error": str(e)})
150:             continue
151: 
152:         if not files:
153:             message = f"目录中没有可解析文件: {directory}"
154:             logger.error(message)
155:             report["errors"].append({"file_path": directory, "error": message})
156:             continue
157: 
158:         for file_path in files:
159:             try:
160:                 if source_type == "policy":
161:                     documents, parsed = await anyio.to_thread.run_sync(
162:                         processor.build_policy_documents, file_path
163:                     )
164:                 else:
165:                     documents, parsed = await anyio.to_thread.run_sync(
166:                         processor.build_manual_documents, file_path
167:                     )
168:             except BUILD_ERRORS as e:
169:                 logger.error("构建文件失败", file=file_path, error=str(e))
170:                 result = {
171:                     "file_path": _display_path(file_path),
172:                     "source_type": source_type,
173:                     "collection": SOURCE_COLLECTIONS[source_type],
174:                     "status": "failed",
175:                     "chunks": 0,
176:                     "chunk_lengths": {"min": 0, "max": 0, "avg": 0},
177:                     "pages_total": 0,
178:                     "pages_indexed": 0,
179:                     "pages_skipped": [],
180:                     "error": str(e),
181:                 }
182:                 file_results.append(result)
183:                 report["errors"].append({"file_path": _display_path(file_path), "error": str(e)})
184:                 continue
185: 
186:             result = {
187:                 "file_path": _display_path(file_path),
188:                 "source_type": source_type,
189:                 "collection": SOURCE_COLLECTIONS[source_type],
190:                 "status": "success",
191:                 "document_id": parsed.doc_metadata.get("document_id"),
192:                 "chunks": len(documents),
193:                 "chunk_lengths": _chunk_lengths(documents),
194:                 "pages_total": len(parsed.page_qualities),
195:                 "pages_indexed": sum(1 for quality in parsed.page_qualities if quality.indexed),
196:                 "pages_skipped": _skipped_pages(parsed),
197:                 "error": None,
198:             }
199:             file_results.append(result)
200:             successful.append((result, parsed, documents))
201:             quality_files.append(_quality_pages(file_path, parsed))
202: 
203:     return file_results, successful
204: 
205: 
206: 
207: def _validate_unique_ids(
208:     successful: list[tuple[dict[str, Any], ParsedDocument, list[Any]]],
209:     report: dict[str, Any],
210: ) -> None:
211:     document_keys: set[tuple[str, str]] = set()
212:     chunk_ids: set[tuple[str, str]] = set()
213: 
214:     for result, parsed, documents in successful:
215:         source_type = parsed.source_type
216:         document_id = str(parsed.doc_metadata.get("document_id") or "")
217:         document_key = (source_type, document_id)
218:         if document_key in document_keys:
219:             report["errors"].append(
220:                 {
221:                     "file_path": result["file_path"],
222:                     "error": f"{source_type} 集合内 document_id 重复: {document_id}",
223:                 }
224:             )
225:         document_keys.add(document_key)
226: 
227:         for document in documents:
228:             chunk_key = (source_type, str(document.metadata["chunk_id"]))
229:             if chunk_key in chunk_ids:
230:                 report["errors"].append(
231:                     {
232:                         "file_path": result["file_path"],
233:                         "error": f"{source_type} 集合内 chunk_id 重复: {chunk_key[1]}",
234:                     }
235:                 )
236:             chunk_ids.add(chunk_key)
237: 
238: 
239: def _duplicate_content_count(
240:     successful: list[tuple[dict[str, Any], ParsedDocument, list[Any]]],
241: ) -> int:
242:     seen: dict[str, int] = {}
243:     for _, _, documents in successful:
244:         for document in documents:
245:             digest = hashlib.sha256(document.page_content.encode("utf-8")).hexdigest()
246:             seen[digest] = seen.get(digest, 0) + 1
247:     return sum(count - 1 for count in seen.values() if count > 1)
248: 
249: 
250: def _summary(
251:     file_results: list[dict[str, Any]],
252:     successful: list[tuple[dict[str, Any], ParsedDocument, list[Any]]],
253:     report: dict[str, Any],
254: ) -> dict[str, Any]:
255:     all_documents = [
256:         document
257:         for _, _, documents in successful
258:         for document in documents
259:     ]
260:     return {
261:         "files_total": len(file_results),
262:         "failed_files": sum(1 for result in file_results if result["status"] == "failed"),
263:         "successful_files": sum(1 for result in file_results if result["status"] == "success"),
264:         "chunks_total": sum(result["chunks"] for result in file_results),
265:         "chunk_lengths": _chunk_lengths(all_documents),
266:         "duplicate_content_chunks": _duplicate_content_count(successful),
267:         "errors": len(report["errors"]),
268:     }
269: 
270: 
271: async def _write_to_vector_store(
272:     manager: VectorStoreManager,
273:     successful: list[tuple[dict[str, Any], ParsedDocument, list[Any]]],
274:     *,
275:     reset: bool,
276:     report: dict[str, Any],
277: ) -> None:
278:     """解析全部成功后才进入写入阶段。"""
279:     selected_collections = {
280:         SOURCE_COLLECTIONS[parsed.source_type] for _, parsed, _ in successful
281:     }
282:     if reset:
283:         for collection_name in selected_collections:
284:             if collection_name == POLICY_COLLECTION_NAME:
285:                 await anyio.to_thread.run_sync(manager.reset_policy_collection)
286:             else:
287:                 await anyio.to_thread.run_sync(manager.reset_manual_collection)
288: 
289:     counts_before: dict[str, int] = {}
290:     for collection_name in selected_collections:
291:         counts_before[collection_name] = await anyio.to_thread.run_sync(
292:             manager.get_collection_count, collection_name
293:         )
294: 
295:     for result, parsed, documents in successful:
296:         collection_name = SOURCE_COLLECTIONS[parsed.source_type]
297:         ids = [str(document.metadata["chunk_id"]) for document in documents]
298:         if parsed.source_type == "policy":
299:             await manager.aupsert_policy_documents(documents, ids)
300:         else:
301:             await manager.aupsert_manual_documents(documents, ids)
302: 
303:         document_id = str(parsed.doc_metadata["document_id"])
304:         stale_ids = await anyio.to_thread.run_sync(
305:             manager.delete_stale_ids, collection_name, document_id, ids
306:         )
307:         result["upserted_chunks"] = len(ids)
308:         result["stale_deleted"] = len(stale_ids)
309: 
310:     counts_after: dict[str, int] = {}
311:     for collection_name in selected_collections:
312:         counts_after[collection_name] = await anyio.to_thread.run_sync(
313:             manager.get_collection_count, collection_name
314:         )
315:     report["collection_counts"] = {
316:         collection_name: {
317:             "before": counts_before[collection_name],
318:             "after": counts_after[collection_name],
319:         }
320:         for collection_name in sorted(selected_collections)
321:     }
322: 
323: 
324: 
325: def _build_selections(source: str, policy_dir: str, manual_dir: str) -> list[tuple[str, str]]:
326:     if source == "policy":
327:         return [("policy", policy_dir)]
328:     if source == "manual":
329:         return [("manual", manual_dir)]
330:     return [("policy", policy_dir), ("manual", manual_dir)]
331: 
332: 
333: def _write_reports(
334:     report_dir: str | Path,
335:     report: dict[str, Any],
336:     quality_files: list[dict[str, Any]],
337: ) -> tuple[Path, Path]:
338:     build_path = _write_report(report_dir, "build_report.json", report)
339:     quality_path = _write_report(
340:         report_dir,
341:         "quality_report.json",
342:         {"generated_at": _now(), "files": quality_files},
343:     )
344:     return build_path, quality_path
345: 
346: 
347: async def build_knowledge_base(args: argparse.Namespace) -> int:
348:     report: dict[str, Any] = {
349:         "started_at": _now(),
350:         "finished_at": None,
351:         "status": "running",
352:         "dry_run": args.dry_run,
353:         "source": args.source,
354:         "reset": args.reset,
355:         "report_dir": _display_path(args.report_dir),
356:         "errors": [],
357:         "files": [],
358:         "summary": {},
359:         "collection_counts": {},
360:     }
361:     quality_files: list[dict[str, Any]] = []
362: 
363:     try:
364:         processor = DocumentProcessor(
365:             ocr_fallback=args.ocr_fallback,
366:             caption_images=args.caption_images,
367:             vision_model=args.vision_model,
368:             chunk_size=args.max_chars,
369:             overlap=args.overlap,
370:             report_dir=args.report_dir,
371:         )
372:     except BUILD_ERRORS as e:
373:         logger.error("初始化解析器失败", error=str(e))
374:         report["status"] = "failed"
375:         report["errors"].append({"error": str(e)})
376:         _finish_report(report)
377:         _write_reports(args.report_dir, report, quality_files)
378:         return 1
379: 
380:     selections = _build_selections(args.source, args.policy_dir, args.manual_dir)
381:     file_results, successful = await _parse_files(
382:         processor, selections, report, quality_files
383:     )
384:     report["files"] = file_results
385:     _validate_unique_ids(successful, report)
386:     report["summary"] = _summary(file_results, successful, report)
387: 
388:     if report["errors"]:
389:         report["status"] = "failed"
390:         _finish_report(report)
391:         _write_reports(args.report_dir, report, quality_files)
392:         logger.error("知识库构建失败, 未写入向量库", errors=len(report["errors"]))
393:         return 1
394: 
395:     if args.dry_run:
396:         report["status"] = "dry_run"
397:         _finish_report(report)
398:         _write_reports(args.report_dir, report, quality_files)
399:         print(f"dry-run 完成: {report['summary']['chunks_total']} 个块, 未写入向量库")
400:         return 0
401: 
402:     try:
403:         manager = await anyio.to_thread.run_sync(get_vector_store_manager)
404:         await _write_to_vector_store(manager, successful, reset=args.reset, report=report)
405:     except BUILD_ERRORS as e:
406:         logger.error("写入向量库失败", error=str(e))
407:         report["status"] = "failed"
408:         report["errors"].append({"error": str(e)})
409:         _finish_report(report)
410:         _write_reports(args.report_dir, report, quality_files)
411:         return 1
412: 
413:     report["status"] = "success"
414:     _finish_report(report)
415:     build_path, quality_path = _write_reports(args.report_dir, report, quality_files)
416:     print(
417:         f"构建完成: {report['summary']['chunks_total']} 个块, "
418:         f"报告: {build_path}, {quality_path}"
419:     )
420:     return 0
421: 
422: 
423: 
424: def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
425:     parser = argparse.ArgumentParser(description="构建政策/说明书知识库")
426:     parser.add_argument("--source", choices=["all", "policy", "manual"], default="all")
427:     parser.add_argument("--policy-dir", default=DEFAULT_POLICY_DIR)
428:     parser.add_argument("--manual-dir", default=DEFAULT_MANUAL_DIR)
429:     parser.add_argument("--max-chars", type=int, default=500)
430:     parser.add_argument("--overlap", type=int, default=50)
431:     parser.add_argument("--reset", action="store_true", help="只重置 --source 选中的集合")
432:     parser.add_argument("--dry-run", action="store_true", help="只解析并生成报告, 不写向量库")
433:     parser.add_argument("--ocr-fallback", action="store_true")
434:     parser.add_argument("--caption-images", action="store_true")
435:     parser.add_argument("--vision-model", default=None)
436:     parser.add_argument("--report-dir", default=str(DEFAULT_REPORT_DIR))
437:     return parser.parse_args(argv)
438: 
439: 
440: def main() -> None:
441:     """CLI 入口。"""
442:     args = _parse_args()
443:     try:
444:         exit_code = asyncio.run(build_knowledge_base(args))
445:     except KeyboardInterrupt:
446:         print("已中断")
447:         sys.exit(130)
448:     sys.exit(exit_code)
449: 
450: 
451: if __name__ == "__main__":
452:     main()
453: 

---

## Assistant

_Thinking:_

Now let me look at retriever, vector store, settings, scripts, reports, docs related to PDF. Also fill_source_span etc are evaluation scripts. Let me read manual_retriever, vector_store, settings, pyproject deps section, and reports/quality. Also raw_data/manual_docs/pdf_quanlity_check.py.

**Tool: read**

**Input:**
```json
{
  "path": "/Users/frank/Documents/customer_service_aiagent/agent/tools/manual_retriever.py"
}
```

Read file /Users/frank/Documents/customer_service_aiagent/agent/tools/manual_retriever.py, lines 1-194
1: """
2: 说明书检索工具
3: 从产品说明书知识库中检索相关使用说明文档
4: 
5: 约定（见 .clinerules）:
6: - 不返回任何自造的模拟数据, 检索不到就返回空列表
7: - 异常精确捕获(ValueError / ChromaError / openai.APIError)
8: - 提供真异步实现: _arun 直接 await 向量库的异步检索, 不调用 _run
9: """
10: 
11: from typing import Any, Dict, List, Optional
12: 
13: import chromadb
14: import openai
15: from langchain_core.documents import Document
16: from langchain_core.tools import StructuredTool
17: from pydantic import BaseModel, Field, ValidationError
18: 
19: from core.logger import logger
20: from rag.vector_store import get_vector_store_manager
21: 
22: from ..state import SourceInfo
23: 
24: 
25: class ManualRetrieverToolSchema(BaseModel):
26:     """说明书检索工具参数模式"""
27: 
28:     query: str = Field(description="用户查询的产品使用问题")
29:     product_model: Optional[str] = Field(default=None, description="产品型号过滤")
30:     issue_type: Optional[str] = Field(
31:         default=None, description="问题类型过滤: operation(操作) / maintenance(维护) / troubleshooting(故障排查)"
32:     )
33:     top_k: int = Field(default=5, ge=1, le=20, description="返回文档数量")
34: 
35: 
36: def _build_filter_conditions(
37:     product_model: Optional[str],
38:     issue_type: Optional[str],
39: ) -> Optional[Dict[str, Any]]:
40:     """构建 Chroma 的 where 过滤条件
41: 
42:     只把用户真实提供的维度写进过滤条件, 没有任何过滤维度时返回 None。
43:     注意: 过滤字段必须在文档元数据里真实存在, 否则 Chroma 会返回空结果。
44:     """
45:     conditions: Dict[str, Any] = {}
46: 
47:     if product_model:
48:         conditions["product_model"] = product_model
49:     if issue_type:
50:         conditions["issue_type"] = issue_type
51: 
52:     if not conditions:
53:         return None
54:     if len(conditions) == 1:
55:         return conditions
56:     # Chroma 的多条件必须用 $and 显式组合
57:     return {"$and": [{key: value} for key, value in conditions.items()]}
58: 
59: 
60: def _attach_source_info(documents: List[Document]) -> List[Document]:
61:     """为文档补充来源信息(写回 metadata 的 source_info)"""
62:     for doc in documents:
63:         metadata = doc.metadata
64:         if "source_info" in metadata:
65:             continue
66:         try:
67:             metadata["source_info"] = SourceInfo(
68:                 source_id=metadata.get("source") or metadata.get("doc_id") or "unknown",
69:                 source_type="manual",
70:                 section=metadata.get("section"),
71:                 page=metadata.get("page"),
72:                 url=metadata.get("url") or metadata.get("source_url"),
73:                 relevance_score=float(metadata.get("relevance_score") or 0.0),
74:             )
75:         except (ValidationError, TypeError, ValueError) as e:
76:             # 单个文档的元数据异常不应影响其他检索结果
77:             logger.warning("创建SourceInfo失败", source=str(metadata.get("source")), error=str(e))
78:     return documents
79: 
80: 
81: def create_manual_retriever_tool() -> StructuredTool:
82:     """创建说明书检索工具"""
83: 
84:     def _run(**kwargs) -> List[Document]:
85:         """同步执行说明书检索"""
86:         query = kwargs.get("query", "")
87:         if not query:
88:             raise ValueError("查询文本不能为空")
89: 
90:         top_k = kwargs.get("top_k", 5)
91:         filter_conditions = _build_filter_conditions(
92:             product_model=kwargs.get("product_model"),
93:             issue_type=kwargs.get("issue_type"),
94:         )
95:         logger.info("检索说明书文档", query=query, filter_conditions=filter_conditions, top_k=top_k)
96: 
97:         try:
98:             documents = get_vector_store_manager().search_manual_documents(
99:                 query=query,
100:                 filter_conditions=filter_conditions,
101:                 top_k=top_k,
102:             )
103:             if not documents and kwargs.get("issue_type"):
104:                 # 当前说明书元数据不一定都有 issue_type，过滤为空时回退到
105:                 # 只保留 product_model 的检索，避免把真实可召回文档全部过滤掉。
106:                 fallback_conditions = _build_filter_conditions(
107:                     product_model=kwargs.get("product_model"),
108:                     issue_type=None,
109:                 )
110:                 logger.warning(
111:                     "按issue_type过滤无结果, 回退到不带该条件的检索",
112:                     query=query,
113:                     issue_type=kwargs.get("issue_type"),
114:                 )
115:                 documents = get_vector_store_manager().search_manual_documents(
116:                     query=query,
117:                     filter_conditions=fallback_conditions,
118:                     top_k=top_k,
119:                 )
120:         except chromadb.errors.ChromaError as e:
121:             logger.error("说明书向量库检索失败", query=query, error=str(e))
122:             raise
123:         except openai.APIError as e:
124:             logger.error("硅基流动embedding接口调用失败", query=query, error=str(e))
125:             raise
126: 
127:         if not documents:
128:             logger.warning("未找到相关说明书文档", query=query)
129:             return []
130: 
131:         logger.info("说明书文档检索成功", count=len(documents))
132:         return _attach_source_info(documents)
133: 
134:     async def _arun(**kwargs) -> List[Document]:
135:         """异步执行说明书检索(真异步: await 向量库的异步检索接口)"""
136:         query = kwargs.get("query", "")
137:         if not query:
138:             raise ValueError("查询文本不能为空")
139: 
140:         top_k = kwargs.get("top_k", 5)
141:         filter_conditions = _build_filter_conditions(
142:             product_model=kwargs.get("product_model"),
143:             issue_type=kwargs.get("issue_type"),
144:         )
145:         logger.info("检索说明书文档(异步)", query=query, filter_conditions=filter_conditions, top_k=top_k)
146: 
147:         try:
148:             documents = await get_vector_store_manager().asearch_manual_documents(
149:                 query=query,
150:                 filter_conditions=filter_conditions,
151:                 top_k=top_k,
152:             )
153:             if not documents and kwargs.get("issue_type"):
154:                 # 与同步入口保持一致：元数据缺 issue_type 时不能把结果全部过滤掉。
155:                 fallback_conditions = _build_filter_conditions(
156:                     product_model=kwargs.get("product_model"),
157:                     issue_type=None,
158:                 )
159:                 logger.warning(
160:                     "按issue_type过滤无结果(异步), 回退到不带该条件的检索",
161:                     query=query,
162:                     issue_type=kwargs.get("issue_type"),
163:                 )
164:                 documents = await get_vector_store_manager().asearch_manual_documents(
165:                     query=query,
166:                     filter_conditions=fallback_conditions,
167:                     top_k=top_k,
168:                 )
169:         except chromadb.errors.ChromaError as e:
170:             logger.error("说明书向量库检索失败(异步)", query=query, error=str(e))
171:             raise
172:         except openai.APIError as e:
173:             logger.error("硅基流动embedding接口调用失败(异步)", query=query, error=str(e))
174:             raise
175: 
176:         if not documents:
177:             logger.warning("未找到相关说明书文档(异步)", query=query)
178:             return []
179: 
180:         logger.info("说明书文档检索成功(异步)", count=len(documents))
181:         return _attach_source_info(documents)
182: 
183:     # 多参数工具必须用 StructuredTool, 单参数 Tool 只接受一个入参
184:     return StructuredTool.from_function(
185:         func=_run,
186:         coroutine=_arun,
187:         name="retrieve_manual_documents",
188:         description="从产品说明书知识库中检索相关使用说明文档",
189:         args_schema=ManualRetrieverToolSchema,
190:     )
191: 
192: 
193: # 简化的实例形式用于导入
194: ManualRetrieverTool = create_manual_retriever_tool()

**Tool: read**

**Input:**
```json
{
  "path": "/Users/frank/Documents/customer_service_aiagent/rag/vector_store.py"
}
```

Read file /Users/frank/Documents/customer_service_aiagent/rag/vector_store.py, lines 1-567
1: """
2: 向量数据库配置
3: 配置ChromaDB客户端，创建和管理知识库集合
4: 
5: 约定（见 .clinerules）:
6: - embedding 使用配置文件中的硅基流动 API（EMBEDDING_BASE_URL / EMBEDDING_API_KEY / EMBEDDING_MODEL）
7: - 异常优先精确捕获，不使用裸 Exception
8: - 同时提供同步接口和真异步接口（异步接口直接调用底层异步 API，不在异步方法里套同步方法）
9: """
10: 
11: import os
12: from datetime import date, datetime
13: from pathlib import Path
14: from typing import Any, Dict, List, Optional, Sequence, Tuple
15: 
16: import anyio.to_thread
17: import chromadb
18: import chromadb.errors
19: import openai
20: from chromadb.config import Settings
21: from langchain_community.vectorstores import Chroma
22: from langchain_core.documents import Document
23: from langchain_openai import OpenAIEmbeddings
24: 
25: from core.logger import logger
26: from settings import get_settings
27: 
28: POLICY_COLLECTION_NAME = "policy_docs"
29: MANUAL_COLLECTION_NAME = "manual_docs"
30: 
31: # 单次写入向量库的文档块数量, 避免单次 embedding 请求体过大
32: ADD_BATCH_SIZE = 32
33: 
34: 
35: class SiliconFlowEmbeddings(OpenAIEmbeddings):
36:     """硅基流动的 embedding API 适配器
37: 
38:     硅基流动兼容 OpenAI 协议, 因此复用 OpenAIEmbeddings,
39:     只把 base_url / api_key / model 替换成配置文件中的硅基流动参数。
40:     """
41: 
42:     def __init__(self, **kwargs: Any) -> None:
43:         settings = get_settings()
44:         super().__init__(
45:             openai_api_key=settings.EMBEDDING_API_KEY,
46:             openai_api_base=settings.EMBEDDING_BASE_URL,
47:             model=settings.EMBEDDING_MODEL,
48:             **kwargs,
49:         )
50: 
51: 
52: def _distance_to_relevance(distance: float) -> float:
53:     """把 Chroma 返回的距离转换成 (0, 1] 的相关度
54: 
55:     similarity_search_with_score 返回的是距离(越小越相关), 不能直接用 1 - distance。
56:     这里用 1 / (1 + distance) 做单调归一化: 距离 0 -> 1.0, 距离越大越趋近 0。
57:     """
58:     return round(1.0 / (1.0 + max(distance, 0.0)), 4)
59: 
60: 
61: def _to_documents(results: Sequence[Tuple[Document, float]]) -> List[Document]:
62:     """把 (文档, 距离) 结果转换成带相关度元数据的文档列表"""
63:     documents: List[Document] = []
64:     for doc, distance in results:
65:         metadata = doc.metadata.copy()
66:         metadata["distance"] = float(distance)
67:         metadata["relevance_score"] = _distance_to_relevance(float(distance))
68:         documents.append(Document(page_content=doc.page_content, metadata=metadata))
69:     return documents
70: 
71: 
72: def _chunked(documents: List[Document], batch_size: int = ADD_BATCH_SIZE) -> List[List[Document]]:
73:     """按批切分文档, 供写入向量库时使用"""
74:     return [documents[i:i + batch_size] for i in range(0, len(documents), batch_size)]
75: 
76: 
77: def _date_to_number(value: Any) -> int:
78:     """把 ISO 日期转换成 YYYYMMDD 整数，供 Chroma 的数值区间过滤使用。"""
79:     if isinstance(value, datetime):
80:         return int(value.date().strftime("%Y%m%d"))
81:     if isinstance(value, date):
82:         return int(value.strftime("%Y%m%d"))
83:     if isinstance(value, int):
84:         return value
85:     if isinstance(value, str):
86:         try:
87:             return int(datetime.fromisoformat(value).date().strftime("%Y%m%d"))
88:         except ValueError as e:
89:             raise ValueError(f"effective_date 不是合法 ISO 日期: {value}") from e
90:     raise ValueError(f"effective_date 过滤值类型不支持: {type(value).__name__}")
91: 
92: 
93: def _normalize_filter_conditions(conditions: Dict[str, Any]) -> Dict[str, Any]:
94:     """把 effective_date 字符串区间转换成 Chroma 可执行的数值区间。
95: 
96:     Chroma 1.x 的 ``$gte/$lte`` 只接受 int/float，而 policy_retriever 用
97:     ISO 字符串构造更易读的过滤条件；这里在进入 Chroma 前统一转换，并确保
98:     单个字段的多个操作符用 ``$and`` 拆开。
99:     """
100:     if "$and" in conditions:
101:         normalized: List[Dict[str, Any]] = []
102:         for item in conditions["$and"]:
103:             child = _normalize_filter_conditions(item)
104:             if set(child) == {"$and"}:
105:                 normalized.extend(child["$and"])
106:             else:
107:                 normalized.append(child)
108:         return {"$and": normalized}
109: 
110:     if "$or" in conditions:
111:         return {"$or": [_normalize_filter_conditions(item) for item in conditions["$or"]]}
112: 
113:     if "effective_date" in conditions and isinstance(conditions["effective_date"], dict):
114:         date_conditions: List[Dict[str, Any]] = []
115:         for operator, value in conditions["effective_date"].items():
116:             date_conditions.append(
117:                 {"effective_date_num": {operator: _date_to_number(value)}}
118:             )
119: 
120:         other_conditions = [
121:             {key: value}
122:             for key, value in conditions.items()
123:             if key != "effective_date"
124:         ]
125:         date_conditions = other_conditions + date_conditions
126:         if len(date_conditions) == 1:
127:             return date_conditions[0]
128:         return {"$and": date_conditions}
129: 
130:     return conditions
131: 
132: 
133: class VectorStoreManager:
134:     """向量存储管理器, 支持政策(policy)和说明书(manual)两个集合的读写"""
135: 
136:     def __init__(self) -> None:
137:         self.settings = get_settings()
138:         project_root = Path(__file__).parent.parent
139:         self.persist_directory = str(project_root / ".chroma_db")
140:         os.makedirs(self.persist_directory, exist_ok=True)
141: 
142:         try:
143:             self.client = chromadb.PersistentClient(
144:                 path=self.persist_directory,
145:                 settings=Settings(anonymized_telemetry=False),
146:             )
147:         except chromadb.errors.ChromaError as e:
148:             logger.error("ChromaDB客户端初始化失败", error=str(e))
149:             raise
150: 
151:         try:
152:             self.embeddings = SiliconFlowEmbeddings()
153:         except ValueError as e:
154:             # 配置项缺失或模型名非法
155:             logger.error("Embedding模型初始化失败", error=str(e))
156:             raise
157: 
158:         self.policy_collection = self._build_collection(POLICY_COLLECTION_NAME)
159:         self.manual_collection = self._build_collection(MANUAL_COLLECTION_NAME)
160: 
161:         logger.info("向量存储初始化完成", persist_directory=self.persist_directory)
162: 
163:     def _build_collection(self, collection_name: str) -> Chroma:
164:         """创建(或复用)一个向量集合"""
165:         try:
166:             return Chroma(
167:                 collection_name=collection_name,
168:                 embedding_function=self.embeddings,
169:                 client=self.client,
170:                 persist_directory=self.persist_directory,
171:             )
172:         except chromadb.errors.ChromaError as e:
173:             logger.error("向量集合初始化失败", collection_name=collection_name, error=str(e))
174:             raise
175: 
176:     def _reset_collection(self, collection_name: str) -> Chroma:
177:         """删除并重建集合, 保证重复向量化时不会产生重复数据"""
178:         # 因为Chroma的add_documents是追加式的，不查重
179:         try:
180:             self.client.delete_collection(name=collection_name)
181:             logger.info("已删除向量集合", collection_name=collection_name)
182:         except chromadb.errors.NotFoundError as e:
183:             # 首次运行集合还不存在, 属于正常情况
184:             logger.info("向量集合不存在, 直接创建", collection_name=collection_name, error=str(e))
185:         except chromadb.errors.ChromaError as e:
186:             logger.error("删除向量集合失败", collection_name=collection_name, error=str(e))
187:             raise
188:         return self._build_collection(collection_name)
189: 
190:     def reset_policy_collection(self) -> None:
191:         """清空政策集合, 用于重新向量化"""
192:         self.policy_collection = self._reset_collection(POLICY_COLLECTION_NAME)
193: 
194:     def reset_manual_collection(self) -> None:
195:         """清空说明书集合, 用于重新向量化"""
196:         self.manual_collection = self._reset_collection(MANUAL_COLLECTION_NAME)
197: 
198:     def get_collection_count(self, collection_name: str) -> int:
199:         """获取集合中文档块数量, 用于验证向量化结果"""
200:         try:
201:             return self.client.get_collection(name=collection_name).count()
202:         except chromadb.errors.NotFoundError:
203:             return 0
204:         except chromadb.errors.ChromaError as e:
205:             logger.error("获取集合数量失败", collection_name=collection_name, error=str(e))
206:             raise
207: 
208:     # ------------------------------------------------------------------ 检索
209:     def _search(
210:         self,
211:         collection: Chroma,
212:         collection_name: str,
213:         query: str,
214:         filter_conditions: Optional[Dict[str, Any]],
215:         top_k: int,
216:     ) -> List[Document]:
217:         """同步检索的公共实现"""
218:         # [(document1, score1), (document2, score2)], 分数越低越相似
219:         if filter_conditions:
220:             filter_conditions = _normalize_filter_conditions(filter_conditions)
221:         try:
222:             results = collection.similarity_search_with_score(
223:                 query=query,
224:                 k=top_k,
225:                 filter=filter_conditions,
226:             )
227:         except chromadb.errors.ChromaError as e:
228:             logger.error("向量检索失败", collection=collection_name, error=str(e))
229:             raise
230:         except ValueError as e:
231:             # 过滤条件不合法(例如字段类型不匹配)
232:             logger.error("检索参数无效", collection=collection_name, error=str(e))
233:             raise
234:         except openai.APIError as e:
235:             logger.error("硅基流动embedding接口调用失败", collection=collection_name, error=str(e))
236:             raise
237:         return _to_documents(results)
238: 
239:     async def _asearch(
240:         self,
241:         collection: Chroma,
242:         collection_name: str,
243:         query: str,
244:         filter_conditions: Optional[Dict[str, Any]],
245:         top_k: int,
246:     ) -> List[Document]:
247:         """真异步检索: 直接 await 底层异步检索接口(embedding 走异步 HTTP)"""
248:         if filter_conditions:
249:             filter_conditions = _normalize_filter_conditions(filter_conditions)
250:         try:
251:             results = await collection.asimilarity_search_with_score(
252:                 query=query,
253:                 k=top_k,
254:                 filter=filter_conditions,
255:             )
256:         except chromadb.errors.ChromaError as e:
257:             logger.error("向量检索失败(异步)", collection=collection_name, error=str(e))
258:             raise
259:         except ValueError as e:
260:             logger.error("检索参数无效(异步)", collection=collection_name, error=str(e))
261:             raise
262:         except openai.APIError as e:
263:             logger.error("硅基流动embedding接口调用失败(异步)", collection=collection_name, error=str(e))
264:             raise
265:         return _to_documents(results)
266: 
267:     def search_policy_documents(
268:         self,
269:         query: str,
270:         filter_conditions: Optional[Dict[str, Any]] = None,
271:         top_k: int = 5,
272:     ) -> List[Document]:
273:         """同步搜索政策文档"""
274:         return self._search(self.policy_collection, POLICY_COLLECTION_NAME, query, filter_conditions, top_k)
275: 
276:     async def asearch_policy_documents(
277:         self,
278:         query: str,
279:         filter_conditions: Optional[Dict[str, Any]] = None,
280:         top_k: int = 5,
281:     ) -> List[Document]:
282:         """异步搜索政策文档"""
283:         return await self._asearch(self.policy_collection, POLICY_COLLECTION_NAME, query, filter_conditions, top_k)
284: 
285:     def search_manual_documents(
286:         self,
287:         query: str,
288:         filter_conditions: Optional[Dict[str, Any]] = None,
289:         top_k: int = 5,
290:     ) -> List[Document]:
291:         """同步搜索说明书文档"""
292:         return self._search(self.manual_collection, MANUAL_COLLECTION_NAME, query, filter_conditions, top_k)
293: 
294:     async def asearch_manual_documents(
295:         self,
296:         query: str,
297:         filter_conditions: Optional[Dict[str, Any]] = None,
298:         top_k: int = 5,
299:     ) -> List[Document]:
300:         """异步搜索说明书文档"""
301:         return await self._asearch(self.manual_collection, MANUAL_COLLECTION_NAME, query, filter_conditions, top_k)
302: 
303:     # ------------------------------------------------------------------ 写入
304:     def _add(self, collection: Chroma, collection_name: str, documents: List[Document]) -> List[str]:
305:         """同步写入的公共实现。
306: 
307:         新版文档块自带稳定 chunk_id 时优先走 upsert；旧调用方没有 ID 时仍走
308:         add_documents，保持兼容。
309:         """
310:         stable_ids = [document.metadata.get("chunk_id") for document in documents]
311:         if documents and all(isinstance(chunk_id, str) and chunk_id for chunk_id in stable_ids):
312:             return self._upsert(collection_name, documents, [str(chunk_id) for chunk_id in stable_ids])
313: 
314:         ids: List[str] = []
315:         for batch in _chunked(documents):
316:             try:
317:                 ids.extend(collection.add_documents(batch))
318:             except chromadb.errors.ChromaError as e:
319:                 logger.error("写入向量库失败", collection=collection_name, error=str(e))
320:                 raise
321:             except ValueError as e:
322:                 # 文档元数据不合法(Chroma 只接受基础类型)
323:                 logger.error("文档数据格式错误", collection=collection_name, error=str(e))
324:                 raise
325:             except openai.APIError as e:
326:                 logger.error("硅基流动embedding接口调用失败", collection=collection_name, error=str(e))
327:                 raise
328:         logger.info("文档写入向量库完成", collection=collection_name, chunks=len(ids))
329:         return ids
330: 
331:     async def _aadd(self, collection: Chroma, collection_name: str, documents: List[Document]) -> List[str]:
332:         """真异步写入：有稳定 chunk_id 时走 upsert，旧文档走异步 add。"""
333:         stable_ids = [document.metadata.get("chunk_id") for document in documents]
334:         if documents and all(isinstance(chunk_id, str) and chunk_id for chunk_id in stable_ids):
335:             return await self._aupsert(
336:                 collection_name, documents, [str(chunk_id) for chunk_id in stable_ids]
337:             )
338: 
339:         ids: List[str] = []
340:         for batch in _chunked(documents):
341:             try:
342:                 ids.extend(await collection.aadd_documents(batch))
343:             except chromadb.errors.ChromaError as e:
344:                 logger.error("写入向量库失败(异步)", collection=collection_name, error=str(e))
345:                 raise
346:             except ValueError as e:
347:                 logger.error("文档数据格式错误(异步)", collection=collection_name, error=str(e))
348:                 raise
349:             except openai.APIError as e:
350:                 logger.error("硅基流动embedding接口调用失败(异步)", collection=collection_name, error=str(e))
351:                 raise
352:         logger.info("文档写入向量库完成(异步)", collection=collection_name, chunks=len(ids))
353:         return ids
354: 
355:     def add_policy_documents(self, documents: List[Document]) -> List[str]:
356:         """同步添加政策文档"""
357:         return self._add(self.policy_collection, POLICY_COLLECTION_NAME, documents)
358: 
359:     async def aadd_policy_documents(self, documents: List[Document]) -> List[str]:
360:         """异步添加政策文档"""
361:         return await self._aadd(self.policy_collection, POLICY_COLLECTION_NAME, documents)
362: 
363:     def add_manual_documents(self, documents: List[Document]) -> List[str]:
364:         """同步添加说明书文档"""
365:         return self._add(self.manual_collection, MANUAL_COLLECTION_NAME, documents)
366: 
367:     async def aadd_manual_documents(self, documents: List[Document]) -> List[str]:
368:         """异步添加说明书文档"""
369:         return await self._aadd(self.manual_collection, MANUAL_COLLECTION_NAME, documents)
370: 
371: 
372:     # ------------------------------------------------------- upsert / 增量清理
373:     def _get_native_collection(self, collection_name: str) -> Any:
374:         """获取 Chroma 原生集合，用于按稳定 ID upsert。"""
375:         try:
376:             return self.client.get_or_create_collection(name=collection_name)
377:         except chromadb.errors.ChromaError as e:
378:             logger.error("获取原生向量集合失败", collection=collection_name, error=str(e))
379:             raise
380: 
381:     @staticmethod
382:     def _validate_upsert_input(documents: List[Document], ids: List[str]) -> None:
383:         if len(documents) != len(ids):
384:             raise ValueError(
385:                 f"documents 与 ids 数量不一致: documents={len(documents)}, ids={len(ids)}"
386:             )
387:         if len(ids) != len(set(ids)):
388:             raise ValueError("写入 ID 存在重复，无法保证幂等写入")
389: 
390:         for document in documents:
391:             for key, value in document.metadata.items():
392:                 if value is None or isinstance(value, (list, dict, tuple, set)):
393:                     raise ValueError(
394:                         f"向量元数据 {key} 必须是 str/int/float/bool 标量, "
395:                         f"当前为 {type(value).__name__}"
396:                     )
397: 
398:     def _upsert_sync_batch(
399:         self,
400:         collection_name: str,
401:         ids: List[str],
402:         documents: List[str],
403:         metadatas: List[Dict[str, Any]],
404:         embeddings: List[List[float]],
405:     ) -> None:
406:         """在线程池中执行 Chroma 原生 upsert（阻塞调用）。"""
407:         collection = self._get_native_collection(collection_name)
408:         try:
409:             collection.upsert(
410:                 ids=ids,
411:                 embeddings=embeddings,
412:                 documents=documents,
413:                 metadatas=metadatas,
414:             )
415:         except chromadb.errors.ChromaError as e:
416:             logger.error("向量 upsert 失败", collection=collection_name, error=str(e))
417:             raise
418:         except ValueError as e:
419:             logger.error("向量 upsert 元数据/参数错误", collection=collection_name, error=str(e))
420:             raise
421: 
422:     def _upsert(
423:         self,
424:         collection_name: str,
425:         documents: List[Document],
426:         ids: List[str],
427:     ) -> List[str]:
428:         """同步 upsert：先做 embedding，再按稳定 ID 覆盖写入。"""
429:         self._validate_upsert_input(documents, ids)
430:         if not documents:
431:             return []
432: 
433:         for start in range(0, len(documents), ADD_BATCH_SIZE):
434:             batch_documents = documents[start:start + ADD_BATCH_SIZE]
435:             batch_ids = ids[start:start + ADD_BATCH_SIZE]
436:             texts = [document.page_content for document in batch_documents]
437:             metadatas = [dict(document.metadata) for document in batch_documents]
438:             try:
439:                 embeddings = self.embeddings.embed_documents(texts)
440:                 self._upsert_sync_batch(collection_name, batch_ids, texts, metadatas, embeddings)
441:             except chromadb.errors.ChromaError:
442:                 raise
443:             except ValueError:
444:                 raise
445:             except openai.APIError as e:
446:                 logger.error(
447:                     "硅基流动 embedding 接口调用失败",
448:                     collection=collection_name,
449:                     error=str(e),
450:                 )
451:                 raise
452: 
453:         logger.info("文档 upsert 完成", collection=collection_name, chunks=len(ids))
454:         return ids
455: 
456:     async def _aupsert(
457:         self,
458:         collection_name: str,
459:         documents: List[Document],
460:         ids: List[str],
461:     ) -> List[str]:
462:         """真异步 upsert：await 异步 embedding，Chroma 阻塞调用放线程池。"""
463:         self._validate_upsert_input(documents, ids)
464:         if not documents:
465:             return []
466: 
467:         for start in range(0, len(documents), ADD_BATCH_SIZE):
468:             batch_documents = documents[start:start + ADD_BATCH_SIZE]
469:             batch_ids = ids[start:start + ADD_BATCH_SIZE]
470:             texts = [document.page_content for document in batch_documents]
471:             metadatas = [dict(document.metadata) for document in batch_documents]
472:             try:
473:                 embeddings = await self.embeddings.aembed_documents(texts)
474:                 await anyio.to_thread.run_sync(
475:                     self._upsert_sync_batch,
476:                     collection_name,
477:                     batch_ids,
478:                     texts,
479:                     metadatas,
480:                     embeddings,
481:                 )
482:             except chromadb.errors.ChromaError:
483:                 raise
484:             except ValueError:
485:                 raise
486:             except openai.APIError as e:
487:                 logger.error(
488:                     "硅基流动 embedding 接口调用失败(异步)",
489:                     collection=collection_name,
490:                     error=str(e),
491:                 )
492:                 raise
493: 
494:         logger.info("文档 upsert 完成(异步)", collection=collection_name, chunks=len(ids))
495:         return ids
496: 
497:     def upsert_policy_documents(self, documents: List[Document], ids: List[str]) -> List[str]:
498:         return self._upsert(POLICY_COLLECTION_NAME, documents, ids)
499: 
500:     async def aupsert_policy_documents(
501:         self, documents: List[Document], ids: List[str]
502:     ) -> List[str]:
503:         return await self._aupsert(POLICY_COLLECTION_NAME, documents, ids)
504: 
505:     def upsert_manual_documents(self, documents: List[Document], ids: List[str]) -> List[str]:
506:         return self._upsert(MANUAL_COLLECTION_NAME, documents, ids)
507: 
508:     async def aupsert_manual_documents(
509:         self, documents: List[Document], ids: List[str]
510:     ) -> List[str]:
511:         return await self._aupsert(MANUAL_COLLECTION_NAME, documents, ids)
512: 
513: 
514: 
515:     # --------------------------------------------------------- 增量清理接口
516:     def get_ids_by_document_id(self, collection_name: str, document_id: str) -> set[str]:
517:         """查询某个源文件在集合中的旧块 ID。"""
518:         collection = self._get_native_collection(collection_name)
519:         try:
520:             result = collection.get(where={"document_id": document_id}, include=[])
521:         except chromadb.errors.ChromaError as e:
522:             logger.error(
523:                 "查询文档旧块失败",
524:                 collection=collection_name,
525:                 document_id=document_id,
526:                 error=str(e),
527:             )
528:             raise
529:         return set(result.get("ids") or [])
530: 
531:     def delete_ids(self, collection_name: str, ids: List[str]) -> int:
532:         """删除指定 ID，返回实际请求删除的数量。"""
533:         if not ids:
534:             return 0
535:         collection = self._get_native_collection(collection_name)
536:         try:
537:             collection.delete(ids=ids)
538:         except chromadb.errors.ChromaError as e:
539:             logger.error("删除旧块失败", collection=collection_name, error=str(e))
540:             raise
541:         logger.info("删除旧文档块", collection=collection_name, chunks=len(ids))
542:         return len(ids)
543: 
544:     def delete_stale_ids(
545:         self, collection_name: str, document_id: str, keep_ids: List[str]
546:     ) -> List[str]:
547:         """删除该文档中不属于本次构建的旧 ID（先 upsert、后清理）。"""
548:         existing_ids = self.get_ids_by_document_id(collection_name, document_id)
549:         stale_ids = sorted(existing_ids - set(keep_ids))
550:         if stale_ids:
551:             self.delete_ids(collection_name, stale_ids)
552:         return stale_ids
553: 
554: 
555: 
556: # 全局实例, 懒加载单例, 直接在import时创建会拖慢启动
557: _vector_store_manager: Optional[VectorStoreManager] = None
558: 
559: 
560: def get_vector_store_manager() -> VectorStoreManager:
561:     """获取全局向量存储管理器"""
562:     global _vector_store_manager
563: 
564:     if _vector_store_manager is None:
565:         _vector_store_manager = VectorStoreManager()
566: 
567:     return _vector_store_manager

**Tool: read**

**Input:**
```json
{
  "path": "/Users/frank/Documents/customer_service_aiagent/settings.py"
}
```

Read file /Users/frank/Documents/customer_service_aiagent/settings.py, lines 1-51
1: import os
2: from functools import lru_cache
3: from pydantic_settings import BaseSettings, SettingsConfigDict
4: 
5: class Settings(BaseSettings):
6:     model_config = SettingsConfigDict(
7:         env_file_encoding="utf-8",
8:         extra="ignore",     # Settings中没有定义的配置字段会被忽略
9:     )
10: 
11:     LLM_BASE_URL: str
12:     # 测试契约要求缺省时可回退到默认模型；真实环境仍可由 .env 覆盖
13:     LLM_MODEL: str = "deepseek-ai/DeepSeek-V3.2"
14:     LLM_API_KEY: str
15:     LLM_TIME_OUT: int          # 必填, 在 .env.{APP_ENV} 中提供
16:     MAX_RETRY_TIME: int
17: 
18:     # Embedding模型接入
19:     EMBEDDING_BASE_URL: str
20:     EMBEDDING_API_KEY: str
21:     EMBEDDING_MODEL: str = "BAAI/bge-m3"
22: 
23:     # 图片 caption 可选视觉模型；未配置时 --caption-images 会明确报错
24:     VISION_MODEL: str | None = None
25: 
26:     # 会话持久化：Redis 8+ 或 Redis Stack（checkpoint 依赖 RedisJSON + RediSearch）
27:     REDIS_URL: str = "redis://localhost:6379/0"
28:     REDIS_PASSWORD: str | None = None
29:     SESSION_TTL_SECONDS: int = 86400      # 会话与 checkpoint 的存活时间（秒）
30:     SESSION_MAX_MESSAGES: int = 50        # 单会话保留的流水条数上限（2 条 = 1 轮）
31: 
32:     # 转人工 Webhook（出站）；未配置 URL 时功能禁用
33:     WEBHOOK_ESCALATION_URL: str | None = None
34:     WEBHOOK_SECRET: str | None = None
35:     WEBHOOK_TIMEOUT_SECONDS: int = 5
36: 
37:     # 转人工话术里固定附带的客服热线。
38:     # 真实数据来源：raw_data/policy_docs/售后服务政策.md「全国客户服务热线 400-8866-191」。
39:     # 之所以放进配置而不是靠检索：热线是固定事实，不该因为 top-k 没召回那一小段就丢失联系方式。
40:     SUPPORT_PHONE: str = "400-8866-191"
41: 
42:     # 可观测性：日志级别与形态（console 便于开发，json 便于日志平台采集）
43:     LOG_LEVEL: str = "INFO"
44:     LOG_FORMAT: str = "console"
45:     METRICS_ENABLED: bool = True          # /metrics 指标端点开关
46: 
47: 
48: @lru_cache(maxsize=1)
49: def get_settings() -> Settings:
50:     env = os.getenv("APP_ENV", "dev")
51:     return Settings(_env_file=f".env.{env}")

---

## Assistant

_Thinking:_

Now understand evaluation-related PDF scripts: fill_source_span.py, generate_pdf_golden.py, check_pdf_metadata.py, check_duplicates.py, analyze_golden.py. Also reports and docs. Maybe README/config mentions. Let's check docs for PDF processing docs and the .clinerules. Also raw_data/manual_docs/pdf_quanlity_check.py.

Also check reports/knowledge_base/build_report.json and quality_report, and .chroma_db counts maybe. Let's inspect.

**Tool: shell**

**Input:**
```json
{
  "command": "find docs reports -type f | sort; echo '---'; ls -la reports/knowledge_base 2>/dev/null; echo '---'; ls raw_data/manual_docs"
}
```

docs/.DS_Store
docs/delivery/rag_agent_task1.md
docs/delivery/rag_agent_task2.md
docs/delivery/rag_agent_task3.md
docs/delivery/task1中存在的问题.md
docs/design/agent_arch_design.md
docs/design/agent_state_design.md
docs/design/confidence_rules.md
docs/design/development_plan.md
docs/design/monitoring_and_testing.md
docs/design/rag_source_info.md
docs/design/rag_tech_design.md
docs/design/session_persistence.md
docs/requirements/rag_requirement.md
reports/evaluation/rag_eval_answers_repeated.json
reports/evaluation/rag_eval_answers_repeated.md
reports/evaluation/rag_eval_answers.json
reports/evaluation/rag_eval_answers.md
reports/evaluation/rag_eval_retrieval.json
reports/evaluation/rag_eval_retrieval.md
reports/knowledge_base/build_report.json
reports/knowledge_base/quality_report.json
---
total 40
drwxr-xr-x@ 4 frank  staff    128  4 Dec 10:38 .
drwxr-xr-x@ 4 frank  staff    128 30 Nov 21:10 ..
-rw-r--r--  1 frank  staff   3656  4 Dec 10:38 build_report.json
-rw-r--r--@ 1 frank  staff  16158  4 Dec 10:16 quality_report.json
---
__pycache__
家用冰箱通用说明书_N.30-2-31.pdf
pdf_quanlity_check.py
quality_report.json
read_quality_report.py


**Tool: read**

**Input:**
```json
{
  "path": "/Users/frank/Documents/customer_service_aiagent/raw_data/manual_docs/pdf_quanlity_check.py"
}
```

Read file /Users/frank/Documents/customer_service_aiagent/raw_data/manual_docs/pdf_quanlity_check.py, lines 1-120
1: import re, json
2: import pdfplumber
3: import numpy as np
4: from paddleocr import PaddleOCR
5: from tqdm import tqdm
6: 
7: # ocr = PaddleOCR(use_textline_orientation=True, lang='ch')  # 家电说明书多为中文
8: ocr = PaddleOCR(
9:     # 上mobile模型, 适用于印刷规整的
10:     text_detection_model_name='PP-OCRv5_mobile_det',
11:     text_recognition_model_name='PP-OCRv5_mobile_rec',
12:     use_doc_orientation_classify=False,   # 说明书扫描件方向正常，可关
13:     use_doc_unwarping=False,              # 页面平整，可关
14:     use_textline_orientation=False,       # 印刷体正放，可关
15:     lang='ch',
16: )
17: 
18: PDF_FILE = "家用冰箱通用说明书_N.30-2-31.pdf"
19: 
20: PAGE_NUM_PATTERNS = [r'^\s*-?\s*\d{1,4}\s*-?\s*$', r'^\s*第\s*\d+\s*页\s*$',
21:                      r'^\s*\d+\s*/\s*\d+\s*$', r'^\s*page\s+\d+.*$']
22: 
23: def is_garbled_native(text):
24:     """
25:         text:每一页文档
26:         判断内容是否原生乱码
27:     """
28:     if not text: return False
29:     n = len(text)
30:     bad = text.count('\ufffd') + len(re.findall(r'\(cid:\d+\)', text))
31:     weird = len(re.findall(r'[^\u4e00-\u9fff\u3000-\u303fa-zA-Z0-9\s，。：；、！？（）《》""'']', text))
32:     return bad / n > 0.10 or weird / n > 0.30
33: 
34: def is_page_num_only(text):
35:     t = text.strip()
36:     if not t: return False
37:     residue = t
38:     # 内容匹配页码正则
39:     for p in PAGE_NUM_PATTERNS:
40:         residue = re.sub(p, '', residue, flags=re.IGNORECASE)
41:     return len(residue.strip()) < 10
42: 
43: def ocr_page(page_img):
44:     """返回整页文本与逐行识别分(只统计有文本的行)。"""
45:     if hasattr(page_img, 'convert'):
46:         page_img = np.array(page_img.convert('RGB'))
47:     results = list(ocr.predict(page_img))
48:     if not results:
49:         return '', []
50:     res = results[0]
51:     # rec_texts 与 rec_scores 是逐行配对的，必须成对过滤空行，
52:     # 否则被丢弃行的分数仍然会进入统计。
53:     pairs = [(str(t), float(s))
54:              for t, s in zip(res.get('rec_texts', []) or [], res.get('rec_scores', []) or [])
55:              if str(t).strip()]
56:     return ''.join(t for t, _ in pairs), [s for _, s in pairs]
57: 
58: 
59: def summarize(scores):
60:     """均值会被行数稀释，额外给出 p10 与低分行占比。
61: 
62:     例: 45 行 0.99 + 5 行 0.30, 均值 0.92 看不出问题, 但 low_ratio=10% 能抓到。
63:     """
64:     if not scores:
65:         return None, None, None
66:     values = sorted(scores)
67:     mean = sum(values) / len(values)
68:     position = 0.1 * (len(values) - 1)
69:     lower = int(position)
70:     upper = min(lower + 1, len(values) - 1)
71:     weight = position - lower
72:     p10 = values[lower] * (1 - weight) + values[upper] * weight
73:     low_ratio = sum(1 for v in values if v < 0.50) / len(values)
74:     return mean, p10, low_ratio
75: 
76: 
77: def inspect_page(page):
78:     issues = []
79:     native = page.extract_text() or ''
80:     mean = p10 = low_ratio = None
81: 
82:     if len(native) >= 30 and not is_garbled_native(native):
83:         text, source = native, 'native'      # 原生页没有 OCR 结果, 不伪造置信度
84:     else:
85:         page_img = page.to_image(resolution=200).original  # 200dpi 扫描, 效果与300相当，但是耗时短
86:         text, scores = ocr_page(page_img)
87:         source = 'ocr'
88:         mean, p10, low_ratio = summarize(scores)
89:         if p10 is not None:
90:             if p10 < 0.50 or low_ratio >= 0.20: issues.append('low_ocr_confidence')
91:             elif p10 < 0.60 or low_ratio >= 0.10: issues.append('suspect_ocr')
92: 
93:     # 对文本层有较多内容的处理
94:     eff_len = len(re.sub(r'\s', '', text))
95:     if eff_len < 5:                          issues.append('blank')
96:     elif is_page_num_only(text):             issues.append('page_num_only')
97:     elif source == 'native' and is_garbled_native(text): issues.append('garbled')
98:     elif eff_len < 30:                       issues.append('too_short')
99: 
100:     if not issues and source == 'ocr' and eff_len < 30:
101:         issues.append('image_only')          # 图示页，转 VLM 生成 caption
102:     return {'text': text, 'source': source,
103:             'ocr_conf': None if mean is None else round(mean, 3),
104:             'ocr_p10': None if p10 is None else round(p10, 3),
105:             'ocr_low_ratio': None if low_ratio is None else round(low_ratio, 3),
106:             'eff_len': eff_len, 'issues': issues}
107: 
108: report = []
109: with pdfplumber.open(PDF_FILE) as pdf:
110:     # for i, page in enumerate(pdf.pages, 1):
111:     pages = list(pdf.pages)
112:     for i, page in enumerate(tqdm(pages, desc="质检进度", unit='页'), 1):
113:         r = inspect_page(page); r['page'] = i
114:         r['page'] = i
115:         report.append(r)
116:         print(f"第 {i} 页: source={r['source']}, conf={r.get('ocr_conf')}, issues={r['issues']}")
117: 
118: 
119: with open('quality_report.json', 'w', encoding='utf-8') as f:
120:     json.dump(report, f, ensure_ascii=False, indent=2)

**Tool: read**

**Input:**
```json
{
  "path": "/Users/frank/Documents/customer_service_aiagent/.clinerules"
}
```

Read file /Users/frank/Documents/customer_service_aiagent/.clinerules, lines 1-25
1: 不允许用自己定义的假数据，如果需要数据，在对话的时候告诉我
2: 异常的捕获采用精确捕获且不得缺少兜底异常捕获
3: embedding模型使用项目配置文件中的硅基流动的embedding api来实现
4: 异步方法的实现采用真的异步, 禁止在异步方法内调用同步方法来实现异步
5: 涉及到真实数据的文件，创建空文件夹，让用户放入文件，禁止直接添加文件
6: 功能代码实现的可读性必须强, 不允许出现功能实现，但是可读性非常差的代码
7: 一些实现方案的关键决策必须要用户决定，给出方案，方案的优缺点，并让用户选择后执行，严禁自己决策
8: shcema的设计严格遵循“如无必要，勿增实体”的原则
9: 主图和子图的数据交换必须用数据契约来实现
10: 
11: ## 代码复用与拆分原则
12: - 实现功能前，先搜索项目中已有的工具函数、组件和相似实现。
13: - 功能和语义一致时，优先复用已有实现，不要重复造轮子。
14: - 只有出现明确的复用需求，或现有代码难以理解、测试和维护时，才提取公共模块。
15: - 不要为了减少单个函数的行数，随意拆分只调用一次、逻辑简单的函数。
16: - 不要为单一场景提前引入接口、工厂、策略模式或多层封装。
17: - 保持高内聚：紧密相关的逻辑优先放在一起；拆分后的命名应能清楚表达职责。
18: - 复用时不要生硬合并语义不同的代码，也不要为了复用引入复杂参数或条件分支。
19: - 修改前检查调用方，避免新增与现有功能重叠的函数、组件或配置。
20: - 新增公共抽象时，简要说明其复用场景和必要性。
21: - DRY vs KISS 平衡：不要为了"不要重复自己"而牺牲"保持简单"
22: - 语义优先：函数应该表达清晰的业务意图，不只是避免重复
23: - 三处准则：逻辑被调用3次以上才考虑封装
24: - 可读性至上：内联简单逻辑通常比跳转到另一个函数更易读
25: - 注释替代：对于简单但需要说明的逻辑，优先使用注释而不是函数

---

## Assistant

_Thinking:_

Let me look at build_report and quality_report summaries to know actual processing results; docs rag_tech_design for PDF part; also scripts/evaluate_rag and rag/eval to see how PDF golden is used. Also check if main.py uses PDF handling. Let's inspect key parts.

**Tool: read**

**Input:**
```json
{
  "path": "/Users/frank/Documents/customer_service_aiagent/reports/knowledge_base/build_report.json"
}
```

Read file /Users/frank/Documents/customer_service_aiagent/reports/knowledge_base/build_report.json, lines 1-115
1: {
2:     "started_at": "2026-12-04T01:58:26.717163+00:00",
3:     "finished_at": "2026-12-04T02:16:17.850506+00:00",
4:     "status": "success",
5:     "dry_run": false,
6:     "source": "manual",
7:     "reset": true,
8:     "report_dir": "reports/knowledge_base",
9:     "errors": [],
10:     "files": [
11:         {
12:             "file_path": "raw_data/manual_docs/家用冰箱通用说明书_N.30-2-31.pdf",
13:             "source_type": "manual",
14:             "collection": "manual_docs",
15:             "status": "success",
16:             "document_id": "家用冰箱通用说明书_N.30-2-31",
17:             "chunks": 625,
18:             "chunk_lengths": {
19:                 "min": 10,
20:                 "max": 500,
21:                 "avg": 426.02
22:             },
23:             "pages_total": 65,
24:             "pages_indexed": 61,
25:             "pages_skipped": [
26:                 {
27:                     "page": 1,
28:                     "issues": [
29:                         "too_short"
30:                     ],
31:                     "reason": "有效文本过短且没有表格/图片 caption",
32:                     "text_length": 24,
33:                     "source": "ocr",
34:                     "ocr_stats": {
35:                         "line_count": 4,
36:                         "mean": 0.9917,
37:                         "p10": 0.9812,
38:                         "low_ratio": 0.0
39:                     }
40:                 },
41:                 {
42:                     "page": 11,
43:                     "issues": [
44:                         "suspect_ocr",
45:                         "needs_review"
46:                     ],
47:                     "reason": "OCR 置信度偏低，默认不入库",
48:                     "text_length": 265,
49:                     "source": "ocr",
50:                     "ocr_stats": {
51:                         "line_count": 25,
52:                         "mean": 0.8829,
53:                         "p10": 0.5146,
54:                         "low_ratio": 0.12
55:                     }
56:                 },
57:                 {
58:                     "page": 12,
59:                     "issues": [
60:                         "suspect_ocr",
61:                         "needs_review"
62:                     ],
63:                     "reason": "OCR 置信度偏低，默认不入库",
64:                     "text_length": 284,
65:                     "source": "ocr",
66:                     "ocr_stats": {
67:                         "line_count": 27,
68:                         "mean": 0.9255,
69:                         "p10": 0.7809,
70:                         "low_ratio": 0.1111
71:                     }
72:                 },
73:                 {
74:                     "page": 17,
75:                     "issues": [
76:                         "suspect_ocr",
77:                         "needs_review"
78:                     ],
79:                     "reason": "OCR 置信度偏低，默认不入库",
80:                     "text_length": 499,
81:                     "source": "ocr",
82:                     "ocr_stats": {
83:                         "line_count": 39,
84:                         "mean": 0.9116,
85:                         "p10": 0.8455,
86:                         "low_ratio": 0.1026
87:                     }
88:                 }
89:             ],
90:             "error": null,
91:             "upserted_chunks": 625,
92:             "stale_deleted": 0
93:         }
94:     ],
95:     "summary": {
96:         "files_total": 1,
97:         "failed_files": 0,
98:         "successful_files": 1,
99:         "chunks_total": 625,
100:         "chunk_lengths": {
101:             "min": 10,
102:             "max": 500,
103:             "avg": 426.02
104:         },
105:         "duplicate_content_chunks": 0,
106:         "errors": 0
107:     },
108:     "collection_counts": {
109:         "manual_docs": {
110:             "before": 0,
111:             "after": 625
112:         }
113:     },
114:     "elapsed_seconds": 1071.13
115: }needs_review

**Tool: shell**

**Input:**
```json
{
  "command": "python - <<'PY'\nimport json\np='reports/knowledge_base/quality_report.json'\nd=json.load(open(p))\nprint(d.keys())\nprint('files', len(d['files']))\nfor f in d['files']:\n    pages=f['pages']\n    print(f['file_path'], 'pages', len(pages), 'indexed', sum(1 for x in pages if x['indexed']), 'skipped', sum(1 for x in pages if not x['indexed']))\n    for x in pages:\n        if not x['indexed']:\n            print('  skip', x['page'], x['issues'], x['skip_reason'])\nPY"
}
```

dict_keys(['generated_at', 'files'])
files 1
raw_data/manual_docs/家用冰箱通用说明书_N.30-2-31.pdf pages 65 indexed 61 skipped 4
  skip 1 ['too_short'] 有效文本过短且没有表格/图片 caption
  skip 11 ['suspect_ocr', 'needs_review'] OCR 置信度偏低，默认不入库
  skip 12 ['suspect_ocr', 'needs_review'] OCR 置信度偏低，默认不入库
  skip 17 ['suspect_ocr', 'needs_review'] OCR 置信度偏低，默认不入库


**Tool: grep**

**Input:**
```json
{
  "pattern": "PDF|pdf|页码|OCR|caption|表格",
  "path": "/Users/frank/Documents/customer_service_aiagent/docs/design/rag_tech_design.md",
  "limit": 80
}
```

Found 2 matches
/Users/frank/Documents/customer_service_aiagent/docs/design/rag_tech_design.md:
  Line 129: - **输出**: 相关说明书片段列表，带页码/章节信息

  Line 243: 8. **输出**: 分步骤指导+页码引用+安全提醒


---

## Assistant

_Thinking:_

Let's look at rag_tech_design around document parsing section to explain design, and rag requirement. Also see how page/source info used in agent prompt. Maybe enough. Let me grep docs for 解析/质量.

**Tool: grep**

**Input:**
```json
{
  "pattern": "解析|切块|质量|页面|说明书",
  "path": "/Users/frank/Documents/customer_service_aiagent/docs/design/rag_tech_design.md",
  "limit": 100
}
```

Found 20 matches
/Users/frank/Documents/customer_service_aiagent/docs/design/rag_tech_design.md:
  Line 15:         Router -->|使用说明| ManualAgent[说明书问答子图]

  Line 21:         ManualAgent --> ManualRetriever[说明书检索工具]

  Line 25:             ManualDB[产品说明书向量库]

  Line 34:         ManualRetriever --> ManualSource[说明书文档源]

  Line 75: ### 说明书问答子图 (ManualAgent)

  Line 76: - **职责**: 处理产品使用、操作、保养、故障排查等说明书类查询

  Line 77: - **节点**: 说明书查询预处理、RAG检索、技术解读、结果生成

  Line 90:   - 使用分类模型判断query类型（政策/说明书/通用）

  Line 113: #### 2. 政策解析器 (PolicyAnalyzer)

  Line 117:   - 解析政策条款条件（时间、产品、地区限制）

  Line 121: ### 说明书问答子图节点:

  Line 123: #### 1. 说明书检索器 (ManualRetriever)

  Line 129: - **输出**: 相关说明书片段列表，带页码/章节信息

  Line 137: - 说明书子图：`ManualAgentState`，输入 `{user_query, context_query}`；

  Line 231: 6. **政策解析**: 分析保修期限、屏幕损坏政策

  Line 235: ### 流程B: 说明书查询完整流程

  Line 237: 2. **路由判断**: 识别为说明书查询（故障排查）

  Line 240: 5. **说明书检索**: 检索WX-1000的故障排除章节

  Line 367:     """测试政策解析节点"""

  Line 548:    - 待确认: 政策文档和说明书是否已向量化并入库


**Tool: grep**

**Input:**
```json
{
  "pattern": "pdf|PDF|说明书|page",
  "path": "/Users/frank/Documents/customer_service_aiagent/agent",
  "limit": 80
}
```

Found 74 matches
/Users/frank/Documents/customer_service_aiagent/agent/state.py:
  Line 27:     page: Optional[int] = None

  Line 37:             parts.append(f"说明书: {self.source_id}")

  Line 40:             if self.page is not None:

  Line 41:                 parts.append(f"页码: {self.page}")

  Line 95:     """说明书子图状态：输入契约 + 子图内部字段 + 输出契约。"""

  Line 103:         default_factory=list, description="真实检索到的说明书文档片段"

  Line 107:     ] = Field(default=None, description="从用户问题中确定的说明书问题类型")

  Line 108:     steps: List[str] = Field(default_factory=list, description="说明书操作/排查步骤")

  Line 110:         default_factory=list, description="从说明书原文抽取的安全提示"

  Line 118:     final_answer: str = Field(default="", description="说明书子图生成的回答")


/Users/frank/Documents/customer_service_aiagent/agent/routing_rules.py:
  Line 45: # 说明书/产品使用类强关键词

  Line 47:     "说明书",

  Line 133:             reason=f"命中说明书关键词: {', '.join(manual_hits)}",


/Users/frank/Documents/customer_service_aiagent/agent/subgraphs/manual_agent.py:
  Line 1: """说明书问答子图。

  Line 3: 流程：检索真实说明书 -> 结构化生成步骤 -> 从原文抽取安全提示。

  Line 33:     "抱歉，当前说明书知识库没有检索到足够依据，暂时无法确认具体操作步骤。"

  Line 41:     """说明书问答模型的结构化输出。"""

  Line 87:     """从真实说明书知识库检索，并把 issue_type 作为元数据过滤条件。"""

  Line 100:         logger.error("说明书检索失败", query=query, error=str(e))

  Line 103:                 "抱歉，说明书检索服务暂时不可用，请稍后重试或联系人工客服。"

  Line 139:     """只保留说明书原文中明确出现的工具。"""

  Line 141:     document_text = "\n".join(document.page_content for document in documents)

  Line 179:     """依据真实说明书原文生成步骤，并从原文抽取安全提示。"""

  Line 194:             raise ValueError("说明书分析模型返回内容不是文本")

  Line 197:         logger.error("说明书结构化回答失败", query=state.user_query, error=str(e))

  Line 200:                 "已检索到说明书原文，但回答生成失败。请稍后重试，或联系人工客服核实。"

  Line 227:             "当前说明书原文不足以形成明确步骤，请补充产品型号、故障现象或页码，"

  Line 251:         "说明书问答完成",

  Line 273:     """编译说明书问答子图。"""


/Users/frank/Documents/customer_service_aiagent/agent/tools/manual_retriever.py:
  Line 2: 说明书检索工具

  Line 3: 从产品说明书知识库中检索相关使用说明文档

  Line 26:     """说明书检索工具参数模式"""

  Line 71:                 page=metadata.get("page"),

  Line 82:     """创建说明书检索工具"""

  Line 85:         """同步执行说明书检索"""

  Line 95:         logger.info("检索说明书文档", query=query, filter_conditions=filter_conditions, top_k=top_k)

  Line 104:                 # 当前说明书元数据不一定都有 issue_type，过滤为空时回退到

  Line 121:             logger.error("说明书向量库检索失败", query=query, error=str(e))

  Line 128:             logger.warning("未找到相关说明书文档", query=query)

  Line 131:         logger.info("说明书文档检索成功", count=len(documents))

  Line 135:         """异步执行说明书检索(真异步: await 向量库的异步检索接口)"""

  Line 145:         logger.info("检索说明书文档(异步)", query=query, filter_conditions=filter_conditions, top_k=top_k)

  Line 170:             logger.error("说明书向量库检索失败(异步)", query=query, error=str(e))

  Line 177:             logger.warning("未找到相关说明书文档(异步)", query=query)

  Line 180:         logger.info("说明书文档检索成功(异步)", count=len(documents))

  Line 188:         description="从产品说明书知识库中检索相关使用说明文档",


/Users/frank/Documents/customer_service_aiagent/agent/prompts/general_prompt.py:
  Line 7: 2. 不要编造售后政策、保修期限、收费标准、说明书步骤、故障原因或产品参数。

  Line 8: 3. 如果用户实际在问退换货、保修、收费或说明书操作，但当前没有检索资料，请说明需要进一步确认，并建议用户补充问题或联系人工客服。


/Users/frank/Documents/customer_service_aiagent/agent/prompts/router_prompt.py:
  Line 18: - manual：产品说明书、使用操作、功能设置、清洁保养、故障码、异常现象、故障排查。

  Line 23: 2. 用户明确问说明书/操作/设置/故障现象/故障码，归为 manual。

  Line 30: - 0.9~1.0：问题里有明确的政策或说明书关键词，几乎没有第二种解释。


/Users/frank/Documents/customer_service_aiagent/agent/prompts/manual_prompt.py:
  Line 1: """说明书问答提示词。"""

  Line 3: MANUAL_PROMPT_TEMPLATE = """你是韩电产品说明书问答助手。只能依据下面给出的说明书原文回答，不能使用原文之外的知识。

  Line 5: 说明书原文（每段前的 S1、S2 是来源编号）：


/Users/frank/Documents/customer_service_aiagent/agent/nodes/finalize_node.py:
  Line 22:             citation.source.page,


/Users/frank/Documents/customer_service_aiagent/agent/subgraphs/__init__.py:
  Line 1: """政策和说明书子图。"""


/Users/frank/Documents/customer_service_aiagent/agent/tools/policy_retriever.py:
  Line 90:                 page=metadata.get("page"),

  Line 198:             page=metadata.get("page"),


/Users/frank/Documents/customer_service_aiagent/agent/nodes/general_node.py:
  Line 14:     """处理与售后政策、说明书都无关的普通问题。"""


/Users/frank/Documents/customer_service_aiagent/agent/utils/response_text.py:
  Line 3: 两个规则都在政策 / 说明书两个子图里各用一次，放在这里保证口径一致：


/Users/frank/Documents/customer_service_aiagent/agent/nodes/subgraph_wrappers.py:
  Line 130:     """创建说明书子图 wrapper 节点。"""


/Users/frank/Documents/customer_service_aiagent/agent/utils/documents.py:
  Line 60:             or document.page_content[:80]

  Line 66:             Document(page_content=document.page_content, metadata=metadata)

  Line 73: def _coerce_page(value: Any) -> Optional[int]:

  Line 122:             page=_coerce_page(metadata.get("page")),

  Line 177:         dedupe_key = (source.source_id, source.section, source.page)

  Line 181:         text = document.page_content.strip()

  Line 212:         if metadata.get("page") is not None:

  Line 213:             lines.append(f"页码: {metadata['page']}")

  Line 214:         content = document.page_content.strip()


/Users/frank/Documents/customer_service_aiagent/agent/utils/safety.py:
  Line 1: """从真实说明书原文中抽取安全提示。

  Line 58:         # PDF 自动换行常见于“以免”“以及”“、”“：”结尾的行

  Line 69:     """从检索到的真实说明书片段抽取安全提示。"""

  Line 75:         for line in _logical_lines(document.page_content):


---

## Assistant

_Thinking:_

I have a good picture. Perhaps inspect quality_report details, e.g., how many pages use OCR vs native, because that's interesting. Analyze counts by source, indexed. Also inspect golden generation scripts briefly to mention evaluation. Let me compute stats.

**Tool: shell**

**Input:**
```json
{
  "command": "python - <<'PY'\nimport json,collections\nd=json.load(open('reports/knowledge_base/quality_report.json'))\npages=d['files'][0]['pages']\nprint('total',len(pages))\nprint(collections.Counter(p['source'] for p in pages))\nprint(collections.Counter(tuple(p['issues']) for p in pages))\nprint('avg eff len', sum(p['text_length'] for p in pages)/len(pages))\nprint('ocr pages', [(p['page'],p['text_length'],p['ocr_stats']) for p in pages if p['source']=='ocr'][:10])\nPY"
}
```

total 65
Counter({'native': 51, 'ocr': 14})
Counter({(): 61, ('suspect_ocr', 'needs_review'): 3, ('too_short',): 1})
avg eff len 855.1846153846154
ocr pages [(1, 24, {'line_count': 4, 'mean': 0.9917, 'p10': 0.9812, 'low_ratio': 0.0}), (8, 464, {'line_count': 28, 'mean': 0.9728, 'p10': 0.9886, 'low_ratio': 0.0357}), (9, 378, {'line_count': 30, 'mean': 0.9895, 'p10': 0.9752, 'low_ratio': 0.0}), (10, 198, {'line_count': 18, 'mean': 0.957, 'p10': 0.9631, 'low_ratio': 0.0556}), (11, 265, {'line_count': 25, 'mean': 0.8829, 'p10': 0.5146, 'low_ratio': 0.12}), (12, 284, {'line_count': 27, 'mean': 0.9255, 'p10': 0.7809, 'low_ratio': 0.1111}), (13, 252, {'line_count': 23, 'mean': 0.9896, 'p10': 0.9665, 'low_ratio': 0.0}), (14, 372, {'line_count': 34, 'mean': 0.9099, 'p10': 0.6979, 'low_ratio': 0.0588}), (15, 506, {'line_count': 25, 'mean': 0.9962, 'p10': 0.9906, 'low_ratio': 0.0}), (16, 393, {'line_count': 29, 'mean': 0.9193, 'p10': 0.7343, 'low_ratio': 0.069})]


**Tool: read**

**Input:**
```json
{
  "path": "/Users/frank/Documents/customer_service_aiagent/fill_source_span.py"
}
```

Read file /Users/frank/Documents/customer_service_aiagent/fill_source_span.py, lines 1-58
1: import json
2: import pdfplumber
3: 
4: def main():
5:     pdf_path = 'raw_data/manual_docs/家用冰箱通用说明书_N.30-2-31.pdf'
6:     golden_path = 'rag/eval/golden_set.jsonl'
7:     
8:     # Load cases
9:     with open(golden_path, 'r', encoding='utf-8') as f:
10:         cases = [json.loads(line) for line in f]
11:     
12:     # Open PDF once
13:     pdf = pdfplumber.open(pdf_path)
14:     pages_cache = {}
15:     
16:     updated = 0
17:     for case in cases:
18:         if not case['id'].startswith('pdf-'):
19:             continue
20:         # Extract page number from source_section
21:         section = case.get('source_section', '')
22:         page_num = None
23:         if section.startswith('第') and '页' in section:
24:             try:
25:                 page_num = int(section[1:section.index('页')])
26:             except:
27:                 pass
28:         if not page_num:
29:             # fallback to page field if present
30:             page_num = case.get('page')
31:         if not page_num:
32:             continue
33:         
34:         # Get page text
35:         if page_num not in pages_cache:
36:             try:
37:                 text = pdf.pages[page_num - 1].extract_text()
38:                 pages_cache[page_num] = text
39:             except:
40:                 pages_cache[page_num] = ''
41:         
42:         text = pages_cache[page_num]
43:         # Truncate to first 1000 chars
44:         if text:
45:             case['source_span'] = text[:1000] + ('...' if len(text) > 1000 else '')
46:             updated += 1
47:     
48:     pdf.close()
49:     
50:     # Write back
51:     with open(golden_path, 'w', encoding='utf-8') as f:
52:         for case in cases:
53:             f.write(json.dumps(case, ensure_ascii=False) + '\n')
54:     
55:     print(f'Updated source_span for {updated} PDF cases.')
56: 
57: if __name__ == '__main__':
58:     main()

**Tool: read**

**Input:**
```json
{
  "path": "/Users/frank/Documents/customer_service_aiagent/check_pdf_metadata.py"
}
```

Read file /Users/frank/Documents/customer_service_aiagent/check_pdf_metadata.py, lines 1-90
1: #!/usr/bin/env python3
2: """
3: 查看PDF文件的元数据信息
4: """
5: 
6: from pypdf import PdfReader
7: import sys
8: from pathlib import Path
9: 
10: def show_pdf_metadata(pdf_path: str):
11:     """显示PDF文件的元数据信息"""
12:     try:
13:         reader = PdfReader(pdf_path)
14:     except Exception as e:
15:         print(f"错误: 无法读取PDF文件 '{pdf_path}': {e}")
16:         return
17:     
18:     pdf_file = Path(pdf_path)
19:     print(f"=== PDF文件: {pdf_file.name} ===")
20:     print(f"文件大小: {pdf_file.stat().st_size:,} 字节")
21:     print(f"页数: {len(reader.pages)}")
22:     print(f"是否加密: {reader.is_encrypted}")
23:     
24:     print("\n--- PDF元数据 ---")
25:     if reader.metadata:
26:         for key, value in reader.metadata.items():
27:             # 移除前导斜杠
28:             key_name = key.lstrip('/')
29:             print(f"  {key_name}: {value}")
30:         
31:         # 解析常见字段
32:         print("\n--- 元数据解析 ---")
33:         metadata = reader.metadata
34:         
35:         # 标题
36:         title = metadata.get('/Title')
37:         if title:
38:             print(f"○ 标题: {title}")
39:         
40:         # 作者
41:         author = metadata.get('/Author')
42:         if author:
43:             print(f"○ 作者: {author}")
44:         
45:         # 创建者
46:         creator = metadata.get('/Creator')
47:         if creator:
48:             print(f"○ 创建者: {creator}")
49:         
50:         # 生成者
51:         producer = metadata.get('/Producer')
52:         if producer:
53:             print(f"○ 生成软件: {producer}")
54:         
55:         # 创建日期和修改日期
56:         for date_key, label in [('/CreationDate', '创建日期'), ('/ModDate', '修改日期')]:
57:             date_value = metadata.get(date_key)
58:             if date_value:
59:                 print(f"○ {label}: {date_value}")
60:                 
61:     else:
62:         print("  无元数据")
63:     
64:     print("\n--- 文档处理器如何读取 ---")
65:     print("在 document_processor.py 中, 代码读取PDF元数据的方式:")
66:     print("""
67:     def _read_pdf(file_path: str) -> Tuple[Dict[str, Any], List[Tuple[int, str]]]:
68:         reader = PdfReader(file_path)
69:         title = (reader.metadata or {}).get("/Title")
70:         info: Dict[str, Any] = {"pdf_title": str(title)} if title else {}
71:         # ... 其余代码
72:     """)
73:     
74:     if reader.metadata and reader.metadata.get('/Title'):
75:         print(f"\n当前项目提取的元数据: {{'pdf_title': '{reader.metadata.get('/Title')}'}}")
76:     else:
77:         print("\n当前项目提取的元数据: {} (空字典, 因为没有标题)")
78: 
79: if __name__ == "__main__":
80:     if len(sys.argv) > 1:
81:         pdf_path = sys.argv[1]
82:     else:
83:         # 使用项目中的示例PDF
84:         pdf_path = "./raw_data/manual_docs/家用冰箱通用说明书_N.30-2-31.pdf"
85:     
86:     if not Path(pdf_path).exists():
87:         print(f"错误: 文件 '{pdf_path}' 不存在")
88:         sys.exit(1)
89:     
90:     show_pdf_metadata(pdf_path)

---

## Assistant

_Thinking:_

We should also check whether PDF is in golden eval and how eval works, but user asks "analyze how the project handles PDF". Focus on processing pipeline. Maybe mention toolchain redundancy: pdfplumber used in eval scripts, pypdf in metadata check, pymupdf main parser. Also note PDF parsing details and quality gating, tables, OCR, caption, chunking, vector storage, retrieval, page/section source info.

Let's inspect actual PDF structure maybe first page text to confirm pages are scanned? quality shows 51 native 14 OCR. Let me quickly confirm which pages OCR; perhaps page 8-17 etc. Not necessary.

Let's also check pyproject for optional deps groups: paddlepaddle maybe in main dependencies? Read relevant lines.

**Tool: read**

**Input:**
```json
{
  "path": "/Users/frank/Documents/customer_service_aiagent/pyproject.toml",
  "offset": 70,
  "limit": 60
}
```

Read file /Users/frank/Documents/customer_service_aiagent/pyproject.toml, lines 70-129
70:     "langgraph-sdk==0.4.2",
71:     "langsmith==0.10.9",
72:     "loguru==0.7.3",
73:     "markdown-it-py==4.2.0",
74:     "markupsafe==3.0.3",
75:     "mdurl==0.1.2",
76:     "mmh3==5.2.1",
77:     "mpmath==1.3.0",
78:     "multidict==6.7.1",
79:     "numpy==2.4.6",
80:     "oauthlib==3.3.1",
81:     "onnxruntime==1.23.2",
82:     "openai==2.45.0",
83:     "opentelemetry-api==1.44.0",
84:     "opentelemetry-exporter-otlp-proto-common==1.44.0",
85:     "opentelemetry-exporter-otlp-proto-grpc==1.44.0",
86:     "opentelemetry-proto==1.44.0",
87:     "opentelemetry-sdk==1.44.0",
88:     "opentelemetry-semantic-conventions==0.65b0",
89:     "orjson==3.11.9",
90:     "ormsgpack==1.12.2",
91:     "overrides==7.7.0",
92:     "packaging==26.0",
93:     "paddlepaddle>=3.0; sys_platform != 'darwin' or platform_machine == 'arm64'",
94:     "paddlepaddle>=3.3.1; sys_platform != 'darwin' or platform_machine == 'arm64'",
95:     "pdfplumber>=0.11.10",
96:     "propcache==0.5.2",
97:     "protobuf==7.35.1",
98:     "pybase64==1.4.3",
99:     "pydantic==2.13.4",
100:     "pydantic-core==2.46.4",
101:     "pydantic-extra-types==2.11.1",
102:     "pydantic-settings==2.14.2",
103:     "pygments==2.20.0",
104:     # Apple Silicon / Linux / Windows 用新版
105:     "pymupdf>=2.1; sys_platform != 'darwin' or platform_machine == 'arm64'",
106:     # Intel Mac 用最后一个有 x86_64 wheel 的 1.x 版本
107:     "pymupdf>=1.28.2,<2; sys_platform == 'darwin' and platform_machine == 'x86_64'",
108:     "pypdf==6.14.2",
109:     "pypika==0.51.1",
110:     "pyproject-hooks==1.2.0",
111:     "pytest>=9.1.1",
112:     "python-dateutil==2.9.0.post0",
113:     "python-dotenv==1.2.2",
114:     "python-multipart==0.0.32",
115:     "python-pptx>=1.0.2",
116:     "referencing==0.37.0",
117:     "regex==2026.7.19",
118:     "requests==2.34.2",
119:     "requests-oauthlib==2.0.0",
120:     "requests-toolbelt==1.0.0",
121:     "rich==15.0.0",
122:     "rich-toolkit==0.20.3",
123:     "rignore==0.7.6",
124:     "rpds-py==2026.6.3",
125:     "sentry-sdk==2.65.0",
126:     "shellingham==1.5.4",
127:     "six==1.17.0",
128:     "sniffio==1.3.1",
129:     "sqlalchemy==2.0.51",
[Output truncated. Continue reading with offset: 130]

**Tool: shell**

**Input:**
```json
{
  "command": "grep -rn \"build_knowledge_base\\|ocr-fallback\\|caption-images\" README-CONFIGURATION.md docs scripts main.py | head -50; echo '---'; ls rag/eval; echo '---'; grep -rn \"pdf\" rag/eval/*.py | head -40"
}
```

docs/design/development_plan.md:16:   - 阶段2的知识库链路不完整：`rag/document_parser.py` 是空文件、`rag/chunker.py` 只有未被引用的 `chunk_by_chars`、无 `scripts/build_knowledge_base.py`
docs/design/development_plan.md:60:| 构建脚本 | 无 `scripts/` 目录、无 `build_knowledge_base.py`；`raw_data/manual_docs/` 下两个原型脚本存在硬编码路径、裸 `except`、直接写库 | ❌ 需收敛为正式脚本，原型逻辑迁出 `raw_data` |
docs/design/development_plan.md:77:  - 说明书：`.pdf` 优先按页解析（保留 `page`、表格、图片块），简单文本 PDF 可回退 pypdf；图片页在 `--caption-images` 开启时产出 `image_caption` 块（见任务2.3）
docs/design/development_plan.md:123:- **已知缺口（2026-12-04 已由 OCR 补齐）**：默认不开启 OCR 时，说明书第 8-17 页安全正文、第 31-33 页零部件/清洁/停用正文不入库；改用 `--ocr-fallback` 重建后索引由 51 页增至 61 页，上述内容已入库，其中第 11/12/17 页因 OCR 逐行质量不达标被拦截（实测数据见 `docs/design/confidence_rules.md` §2.2）。caption 仍未启用，任何缺失内容都不能用 LLM 补写
docs/design/development_plan.md:124:- **`--ocr-fallback`（显式开启）**：200dpi 渲染 + PaddleOCR（依赖已在 `pyproject.toml`），按页记录 `ocr_stats`（`line_count` / `mean` / `p10` / `low_ratio`）；命中上述 `suspect_ocr` / `low_ocr_confidence` 的页面标记 `needs_review`，默认不入库；绝不写空串或猜测内容
docs/design/development_plan.md:125:- **`--caption-images`（显式开启，可选）**：按页提取图片，按 MD5 复用 `reports/knowledge_base/caption_cache.json`；缓存缺失才调用视觉模型，调用失败显式报错（不写空 caption）；caption 作为 `image_caption` 块保留 `page` / `image_path`。当前 `settings` 没有视觉模型字段，阶段2默认关闭；启用前需确认 `LLM_MODEL` 支持图像或由数据方提供 `VISION_MODEL`，否则直接报错，不静默跳过
docs/design/development_plan.md:136:  - `scripts/build_knowledge_base.py`（新增）
docs/design/development_plan.md:141:  python -m scripts.build_knowledge_base \
docs/design/development_plan.md:145:  参数：`--source {all,policy,manual}`、`--policy-dir`、`--manual-dir`、`--reset`、`--dry-run`、`--max-chars`、`--overlap`、`--ocr-fallback`、`--caption-images`
docs/design/confidence_rules.md:87:开启 `--ocr-fallback` 后 14 页走 OCR，其中 3 页被新规则拦下，且**两页正是"均值骗人"的典型**：
docs/design/confidence_rules.md:313:| `scripts/build_knowledge_base.py` | 质量报告字段 `ocr_confidence` → `ocr_stats`（`line_count`/`mean`/`p10`/`low_ratio`） |
docs/design/confidence_rules.md:364:4. **OCR 新阈值要生效必须重建知识库**：`--ocr-fallback` 未开启时 `ocr_stats` 全为 `None`，
docs/delivery/rag_agent_task2.md:15:  - 支持可选 `--ocr-fallback`（PaddleOCR）和 `--caption-images`（视觉模型 caption，默认关闭）。
docs/delivery/rag_agent_task2.md:47:- **构建脚本 `scripts/build_knowledge_base.py`**
docs/delivery/rag_agent_task2.md:55:    - `--ocr-fallback`
docs/delivery/rag_agent_task2.md:56:    - `--caption-images`
docs/delivery/rag_agent_task2.md:102:- `scripts/build_knowledge_base.py`
docs/delivery/rag_agent_task2.md:106:- `tests/unit/test_build_knowledge_base.py`
docs/delivery/rag_agent_task2.md:125:python -m scripts.build_knowledge_base --source all --dry-run
docs/delivery/rag_agent_task2.md:128:python -m scripts.build_knowledge_base --source all --reset
docs/delivery/rag_agent_task2.md:131:python -m scripts.build_knowledge_base --source all
scripts/build_knowledge_base.py:4:    python -m scripts.build_knowledge_base --source all
scripts/build_knowledge_base.py:5:    python -m scripts.build_knowledge_base --source policy --dry-run
scripts/build_knowledge_base.py:6:    python -m scripts.build_knowledge_base --reset --source policy
scripts/build_knowledge_base.py:347:async def build_knowledge_base(args: argparse.Namespace) -> int:
scripts/build_knowledge_base.py:433:    parser.add_argument("--ocr-fallback", action="store_true")
scripts/build_knowledge_base.py:434:    parser.add_argument("--caption-images", action="store_true")
scripts/build_knowledge_base.py:444:        exit_code = asyncio.run(build_knowledge_base(args))
Binary file scripts/__pycache__/build_knowledge_base.cpython-311.pyc matches
---
__pycache__
golden_set_v1.0.jsonl
rag_retrieve_perf.py
recall_evaluation_fixed.py
recall_evaluation_fixed2.py
recall_evaluation.py
---
rag/eval/recall_evaluation_fixed.py:92:        elif '冰箱通用说明书' in source_doc_lower or source_doc_lower.endswith('.pdf'):
rag/eval/recall_evaluation_fixed2.py:104:        elif '冰箱通用说明书' in source_doc_lower or source_doc_lower.endswith('.pdf'):
rag/eval/recall_evaluation.py:46:        elif '冰箱通用说明书' in source_doc or source_doc.endswith('.pdf'):


---

## Assistant

_Thinking:_

Interesting: development_plan says parse PDF via pymupdf (current implementation). Some old docs mention pypdf. Need mention actual code.

Let me read docs/design/development_plan.md lines 50-150 to enrich analysis; also confidence_rules maybe. But not necessary. However, to be accurate about table extraction and page block handling, I have code. Let's check tests for PDF parser to identify expected behavior/tests.

**Tool: shell**

**Input:**
```json
{
  "command": "find tests -type f -name '*.py' | sort; echo '---'; grep -rn \"pdf\\|PDF\\|ocr\\|caption\" tests | head -80"
}
```

tests/e2e/conftest.py
tests/e2e/test_api_contract_e2e.py
tests/e2e/test_rag_accuracy.py
tests/e2e/test_real_stack_conversation.py
tests/integration/test_agent_graph.py
tests/integration/test_knowledge_base.py
tests/integration/test_redis_persistence.py
tests/unit/test_agent_nodes.py
tests/unit/test_build_knowledge_base.py
tests/unit/test_cache.py
tests/unit/test_chunker.py
tests/unit/test_context_and_wrappers.py
tests/unit/test_customer_service_api.py
tests/unit/test_document_parser.py
tests/unit/test_document_processor.py
tests/unit/test_document_quality.py
tests/unit/test_document_utils.py
tests/unit/test_evaluate_rag.py
tests/unit/test_json_contracts.py
tests/unit/test_logger.py
tests/unit/test_main_graph.py
tests/unit/test_monitoring.py
tests/unit/test_orchestrator_state.py
tests/unit/test_response_text.py
tests/unit/test_router_rules.py
tests/unit/test_safety_warning_extractor.py
tests/unit/test_session_manager.py
tests/unit/test_session_store.py
tests/unit/test_settings.py
tests/unit/test_tools_logic.py
---
tests/unit/test_chunker.py:13:MANUAL_FILE = PROJECT_ROOT / "raw_data" / "manual_docs" / "家用冰箱通用说明书_N.30-2-31.pdf"
tests/unit/test_document_quality.py:1:"""页面质量规则单元测试（使用真实 PDF 页面文本）。"""
tests/unit/test_document_quality.py:5:import pymupdf
tests/unit/test_document_quality.py:13:    summarize_ocr_scores,
tests/unit/test_document_quality.py:17:MANUAL_FILE = PROJECT_ROOT / "raw_data" / "manual_docs" / "家用冰箱通用说明书_N.30-2-31.pdf"
tests/unit/test_document_quality.py:24:    document = pymupdf.open(str(MANUAL_FILE))
tests/unit/test_document_quality.py:51:def test_too_short_page_needs_table_or_caption_to_be_indexed():
tests/unit/test_document_quality.py:70:def test_ocr_p10_catches_minority_bad_lines_below_ratio_threshold():
tests/unit/test_document_quality.py:72:    stats = summarize_ocr_scores([0.99] * 17 + [0.55] * 3)
tests/unit/test_document_quality.py:77:        "可识别的正文内容足够长一些", page=8, source="ocr", ocr_stats=stats
tests/unit/test_document_quality.py:80:    assert "suspect_ocr" in quality.issues
tests/unit/test_document_quality.py:85:def test_ocr_low_ratio_catches_dirty_lines_hidden_by_mean():
tests/unit/test_document_quality.py:87:    stats = summarize_ocr_scores([0.99] * 45 + [0.30] * 5)
tests/unit/test_document_quality.py:91:        "可识别的正文内容足够长一些", page=12, source="ocr", ocr_stats=stats
tests/unit/test_document_quality.py:94:    assert "suspect_ocr" in quality.issues
tests/unit/test_document_quality.py:98:def test_ocr_broken_page_is_marked_low_confidence():
tests/unit/test_document_quality.py:100:    stats = summarize_ocr_scores([0.95] * 15 + [0.20] * 5)
tests/unit/test_document_quality.py:104:        "可识别的正文内容足够长一些", page=9, source="ocr", ocr_stats=stats
tests/unit/test_document_quality.py:107:    assert "low_ocr_confidence" in quality.issues
tests/unit/test_document_quality.py:112:def test_ocr_stats_ignores_invalid_scores_and_returns_none_when_empty():
tests/unit/test_document_quality.py:113:    assert summarize_ocr_scores([]) is None
tests/unit/test_document_quality.py:114:    assert summarize_ocr_scores([1.5, -0.1, "非法"]) is None
tests/unit/test_document_quality.py:116:    stats = summarize_ocr_scores([0.9, "非法", 2.0, 0.7])
tests/unit/test_document_quality.py:121:def test_native_page_does_not_use_ocr_stats():
tests/unit/test_document_quality.py:123:    stats = summarize_ocr_scores([0.20] * 10)
tests/unit/test_document_quality.py:124:    quality = assess_page_quality("原生文本足够长的一段正文内容", page=1, ocr_stats=stats)
tests/unit/test_document_quality.py:126:    assert "low_ocr_confidence" not in quality.issues
tests/unit/test_document_quality.py:127:    assert "suspect_ocr" not in quality.issues
tests/unit/test_agent_nodes.py:44:            "file_name": "家用冰箱通用说明书_N.30-2-31.pdf",
tests/unit/test_document_parser.py:9:from pypdf import PdfWriter
tests/unit/test_document_parser.py:17:MANUAL_FILE = MANUAL_DIR / "家用冰箱通用说明书_N.30-2-31.pdf"
tests/unit/test_document_parser.py:49:def test_manual_pdf_records_all_pages_and_page_quality():
tests/unit/test_document_parser.py:82:def test_empty_pdf_raises_value_error(tmp_path):
tests/unit/test_document_parser.py:83:    path = tmp_path / "empty.pdf"
tests/unit/test_document_parser.py:86:    with pytest.raises(ValueError, match="PDF 解析失败"):
tests/unit/test_document_parser.py:90:def test_encrypted_pdf_raises_value_error(tmp_path):
tests/unit/test_document_parser.py:91:    path = tmp_path / "encrypted.pdf"
tests/unit/test_document_parser.py:98:    with pytest.raises(ValueError, match="PDF 已加密"):
Binary file tests/unit/__pycache__/test_document_quality.cpython-311.pyc matches
Binary file tests/unit/__pycache__/test_chunker.cpython-311.pyc matches
Binary file tests/unit/__pycache__/test_document_processor.cpython-311.pyc matches
Binary file tests/unit/__pycache__/test_document_parser.cpython-311-pytest-9.1.1.pyc matches
Binary file tests/unit/__pycache__/test_document_quality.cpython-311-pytest-9.1.1.pyc matches
Binary file tests/unit/__pycache__/test_agent_nodes.cpython-311-pytest-9.1.1.pyc matches
Binary file tests/unit/__pycache__/test_document_processor.cpython-311-pytest-9.1.1.pyc matches
Binary file tests/unit/__pycache__/test_document_parser.cpython-311.pyc matches
Binary file tests/unit/__pycache__/test_agent_nodes.cpython-311.pyc matches
Binary file tests/unit/__pycache__/test_main_graph.cpython-311.pyc matches
Binary file tests/unit/__pycache__/test_main_graph.cpython-311-pytest-9.1.1.pyc matches
Binary file tests/unit/__pycache__/test_chunker.cpython-311-pytest-9.1.1.pyc matches
tests/unit/test_document_processor.py:25:# 允许出现在向量元数据里的字段: 来自文件本身(front matter/PDF信息)或解析过程的结构字段
tests/unit/test_document_processor.py:39:        "pdf_title",
tests/unit/test_document_processor.py:115:def test_manual_pdf_documents_keep_page_metadata(processor):
tests/unit/test_document_processor.py:123:    assert pages and None not in pages, "PDF 解析结果缺少页码"
tests/unit/test_main_graph.py:148:                    "file_name": "家用冰箱通用说明书_N.30-2-31.pdf",
tests/unit/test_evaluate_rag.py:57:        "source_doc": "家用冰箱通用说明书.pdf",
tests/unit/test_evaluate_rag.py:130:            # v1.0 中部分 PDF 样本确实存在这个错误路由值。
tests/unit/test_evaluate_rag.py:132:            "source_doc": "manual.pdf",


**Tool: read**

**Input:**
```json
{
  "path": "/Users/frank/Documents/customer_service_aiagent/docs/design/development_plan.md",
  "offset": 50,
  "limit": 100
}
```

Read file /Users/frank/Documents/customer_service_aiagent/docs/design/development_plan.md, lines 50-149
50: 
51: ### 现状基线（2026-11-11 按真实代码与数据核对）
52: 
53: | 能力 | 当前实现 | 结论 |
54: | --- | --- | --- |
55: | 向量库 | `rag/vector_store.py`：Chroma 双集合 `policy_docs` / `manual_docs`、同步+真异步检索/写入、`where` 元数据过滤、距离→相关度归一化 | ✅ 阶段1已完成，阶段2直接复用 |
56: | 文档入库 | `rag/document_processor.py`：支持 `.md/.txt/.pdf`、YAML front matter、PDF 页码、500/50 字符切块、`python -m rag.document_processor --reset` | ⚠️ 能用，但解析/切块/幂等/质量处理不完整 |
57: | 政策文档 | `raw_data/policy_docs/售后服务政策.md`（858 字符，5 个标题） | ⚠️ front matter 含 `status: "active"  // ...`，不是合法 YAML，当前解析直接抛 `ValueError`；按 500/50 硬切约 2 块，条款边界丢失 |
58: | 说明书 | `raw_data/manual_docs/家用冰箱通用说明书_N.30-2-31.pdf`（65 页） | ⚠️ 当前 pypdf 解析出 176 块，有文本的块 100% 带 `page`；但最短块仅 5 字符，共 14 页有效文本 < 30 字符（第 1、8-17、31-33 页），安全注意事项等正文在图片里；`section` 元数据 0 条 |
59: | 解析器/切块器 | `rag/document_parser.py` 为空文件；`rag/chunker.py` 只有 `chunk_by_chars`，未被任何流程引用 | ❌ 阶段2需落地并被 `document_processor` 复用 |
60: | 构建脚本 | 无 `scripts/` 目录、无 `build_knowledge_base.py`；`raw_data/manual_docs/` 下两个原型脚本存在硬编码路径、裸 `except`、直接写库 | ❌ 需收敛为正式脚本，原型逻辑迁出 `raw_data` |
61: | 入库幂等 | `vector_store._add/_aadd` 调用 `add_documents` 时未传稳定 `ids` | ❌ 不加 `--reset` 重复执行会追加重复块，阶段2必须修复 |
62: | 评测集 | `rag/eval/golden_set.jsonl` 共 26 条（19 条可回答、7 条应澄清/拒答；23 条指向政策文档，3 条要求说明书且均不可回答） | ✅ 可做政策召回冒烟；但 `source_doc=after_sale.md` 与实际文件名不一致，需按 `source_section/retrieval_keywords` 匹配或确认别名 |
63: | 单测基线 | `python -m pytest tests/unit -q` → **27 passed / 5 failed** | ⚠️ 1 条为政策 front matter YAML 失败（任务2.1修复）；4 条为 `tests/unit/test_settings.py` 期望 `LLM_MODEL` 有默认值，但 `settings.py` 当前声明为必填（阶段2前置修复，不属知识库逻辑） |
64: 
65: ### 任务2.1: 落地文档解析器（预计：1天）
66: 
67: - **文件**：
68:   - `rag/document_parser.py`（新增，替换空壳）
69:   - `rag/document_processor.py`（改造为“发现文件 + 编排入库”，解析逻辑下沉）
70: - **数据模型**（`dataclass(frozen=True)`，不直接依赖 LangChain）：
71:   - `ParsedBlock`: `text`、`page: int | None`、`section: str | None`、`block_type: Literal["text", "table", "image_caption"]`、`metadata: dict[str, str | int | float | bool]`
72:   - `PageQuality`: `page`、`text_length`、`source: Literal["native", "ocr", "image_caption"]`、`ocr_confidence: float | None`、`issues: tuple[str, ...]`
73:   - `ParsedDocument`: `source_path`、`file_name`、`source_type: Literal["policy", "manual"]`、`blocks`、`page_qualities`、`doc_metadata`
74: - **解析策略**：
75:   - 统一入口：`parse_document(path, source_type)`；分别实现 `parse_policy_document()` / `parse_manual_document()`
76:   - 政策：`.md/.txt/.pdf`；Markdown 按 `#` 标题产出 `section` 路径（如 `服务政策/如何退、换货？/退换货规定`）；front matter 只映射真实字段
77:   - 说明书：`.pdf` 优先按页解析（保留 `page`、表格、图片块），简单文本 PDF 可回退 pypdf；图片页在 `--caption-images` 开启时产出 `image_caption` 块（见任务2.3）
78:   - front matter 容错：只剥离“前面是空白、不在引号内且不属于 `://`”的行尾 `//` 注释并 `logger.warning`（源文件是真实数据，不在 `raw_data` 里改数据）；`https://` 等 URL 值不受影响，YAML 结构本身损坏仍抛 `ValueError`
79:   - 映射修复：现有映射把 `doc_type` 映射成 `policy_type`，会覆盖真实的 `policy_type: refund`；改为 `doc_type -> doc_type`；同时补上遗漏的 `status`、`expiration_date`。当前政策文件只有 `doc_id/doc_type/policy_type/effective_date/expiration_date/status`，`region/product_line/source_url` 不存在，对应过滤命中为空属预期，需数据方补齐后再启用。`effective_date` 保留 ISO 字符串用于展示，另从真实值派生 `effective_date_num`（YYYYMMDD 整数），因为 Chroma 1.x 的 `$gte/$lte` 只接受数值
80:   - 元数据必填：所有块都写入 `document_id`（front matter `doc_id` 或文件 stem）、`source_type`、`file_name`；`None`/空串不写入，不补 `region/product_line/effective_date/product_model/issue_type` 等业务默认值
81:   - 元数据白名单：仅允许 Chroma 支持的标量类型（str/int/float/bool）；出现 list/dict 直接报错，不静默转换（`None`/空串按上一条跳过）
82:   - 格式范围：本阶段只做 `.md/.txt/.pdf`；Word 解析需要新增 `python-docx` 依赖且当前无真实样本，暂不实现
83: - **验收**：
84:   - 原 CLI 保持可用，现有 `tests/unit/test_document_processor.py` 全绿
85:   - 政策 md 能解析出 5 个章节；说明书 65 页都进入解析/质量记录，有文本或 caption 的块 100% 带 `page`，图片页不产生“安全注意事项 - 6 -”式垃圾块
86:   - 空文件、加密 PDF、未知后缀、损坏 front matter 都有明确异常与文件路径
87: 
88: ### 任务2.2: 章节感知 Chunker（预计：1天）
89: 
90: - **文件**：`rag/chunker.py`
91: - **保留兼容**：`chunk_by_chars` 原样保留（已有测试/旧调用不受影响），但新链路统一走章节感知接口
92: - **新增接口**：
93:   - `Chunk` 数据模型：`content`、`section`、`page`、`block_type`、`chunk_index`、`char_count`
94:   - `chunk_by_sections(blocks, max_chars=500, overlap=50, min_chars=120) -> list[Chunk]`
95: - **切块规则**：
96:   1. 按 `(section, page)` 分组，标题跟随正文，不把标题单独成块
97:   2. 不跨页合并（保证 PDF 页码引用准确），不跨 `section` 合并
98:   3. 表格与安全警告块整块保留（Markdown 表格行或含“警告/注意/切勿/必须/禁止”的块）；超长时按行切并重复表头，不按句子切
99:   4. 超长 `section` 先按中文句子边界 `。！？；` 切分；单句仍超长才硬切
100:   5. 过短 `section`（< `min_chars`）与同页、同 `section` 的相邻块合并；合并后超长则回退拆分
101:   6. 稳定 `chunk_id`：`{document_id}::{page or 0}::{chunk_index}`；`document_id` 优先取 front matter `doc_id`，缺失时用文件名 stem（不用绝对路径，保证跨机器可重建）
102:   7. `chunk_index` 在过滤/合并后的最终输出序列上按文档全局递增（不按 section 重置），避免政策文档 `page=0` 时不同 section 产生相同 ID
103:   8. `overlap` 只用于同页同章节的正文块；表格/安全警告块不重叠，避免重复表头或安全提示
104: - **参数决策**：默认保持 500 字符 / 50 overlap（与 `docs/solutions/rag-pipeline/rag_keypoint.md` 的 512 tokens / 50 tokens 结论对齐），CLI 暴露参数；阶段2验收时用 golden set 对比 500/768 的 Recall@4，结论回写 `rag_keypoint.md`
105: - **验收**：
106:   - 所有文本块 `<= max_chars`（单行或单个不可拆分表格行本身超长时除外，但必须在构建报告中标注），不出现无意义的 < 10 字符块（短标题/短 caption 与正文合并，合并后仍无正文则丢弃）
107:   - 说明书有文本/图片 caption 的块 100% 带 `page`；当前政策 md 100% 块带 `section`（政策 PDF 若无标题结构，`section` 允许为空但必须保留 `page` 并在报告中记录）
108:   - 同一输入重复执行，`chunk_id` 与块内容完全一致
109: 
110: ### 任务2.3: 文档质量检测与图文混排处理（预计：0.5-1天）
111: 
112: - **文件**：
113:   - `rag/document_quality.py`（新增，迁移 `raw_data/manual_docs/pdf_quanlity_check.py` 的判定规则）
114:   - `rag/document_parser.py`（调用质量判定，产出 page 级质量信息）
115: - **质量规则**（基于真实页面文本与 OCR 置信度，不猜测内容）：
116:   - `blank`：去空白后有效字符 < 5
117:   - `page_num_only`：去掉页码/“第 N 页”/“N / M”后剩余有效字符 < 10（覆盖“标题 + 页码”残片）
118:   - `garbled`：`\ufffd`/`(cid:N)` 占比 > 10%，或异常字符占比 > 30%（异常字符统计排除中英文标点及 `…`/`·`/`—` 等排版符号，避免目录页被误判）
119:   - `too_short`：有效字符 < 30
120:   - `low_ocr_confidence` / `suspect_ocr`：OCR 逐行识别分按两个指标判定（均值会被行数稀释，不参与判定）——`p10 < 0.50` 或 `低分行占比 ≥ 20%` 判 `low_ocr_confidence`；`p10 < 0.60` 或 `低分行占比 ≥ 10%` 判 `suspect_ocr`（低分行指单行识别分 < 0.50）
121:   - `image_only`：无有效文本但页面存在图片
122: - **默认策略（不启用 OCR）**：保留原生文本；判定 `blank` / `page_num_only` / `garbled` 的页面，以及 `too_short` / `image_only` 且没有表格/图片 caption 的页面，不进入索引，但必须在质量报告中记录并计数，不能静默丢弃
123: - **已知缺口（2026-12-04 已由 OCR 补齐）**：默认不开启 OCR 时，说明书第 8-17 页安全正文、第 31-33 页零部件/清洁/停用正文不入库；改用 `--ocr-fallback` 重建后索引由 51 页增至 61 页，上述内容已入库，其中第 11/12/17 页因 OCR 逐行质量不达标被拦截（实测数据见 `docs/design/confidence_rules.md` §2.2）。caption 仍未启用，任何缺失内容都不能用 LLM 补写
124: - **`--ocr-fallback`（显式开启）**：200dpi 渲染 + PaddleOCR（依赖已在 `pyproject.toml`），按页记录 `ocr_stats`（`line_count` / `mean` / `p10` / `low_ratio`）；命中上述 `suspect_ocr` / `low_ocr_confidence` 的页面标记 `needs_review`，默认不入库；绝不写空串或猜测内容
125: - **`--caption-images`（显式开启，可选）**：按页提取图片，按 MD5 复用 `reports/knowledge_base/caption_cache.json`；缓存缺失才调用视觉模型，调用失败显式报错（不写空 caption）；caption 作为 `image_caption` 块保留 `page` / `image_path`。当前 `settings` 没有视觉模型字段，阶段2默认关闭；启用前需确认 `LLM_MODEL` 支持图像或由数据方提供 `VISION_MODEL`，否则直接报错，不静默跳过
126: - **质量报告**：`reports/knowledge_base/quality_report.json`（运行时生成，不提交版本库），字段 `page/source/text_length/ocr_stats/issues`
127: - **验收**：
128:   - 关闭 OCR 时：65 页 PDF 的质量报告页数 = 65，第 1 页标注 `too_short`，第 8-17、31-33 页标注 `page_num_only`（第 8-17 页 pypdf 仅剩“安全注意事项/页码”或纯页码残片）
129:   - 开启 OCR 时：第 8-17 页恢复正文并记录 `ocr_confidence`，第 1、31-33 页按实际识别结果标注，不强行判为合格
130:   - 关闭 OCR / caption 时不产生任何模型调用；开启后失败会中断并打印具体页码与原因
131: 
132: ### 任务2.4: 知识库构建脚本与幂等入库（预计：1天）
133: 
134: - **文件**：
135:   - `scripts/__init__.py`
136:   - `scripts/build_knowledge_base.py`（新增）
137:   - `rag/vector_store.py`（小改：写入接口支持传入稳定 `ids`，优先走 Chroma `upsert`）
138:   - `.gitignore`（忽略运行时生成的 `reports/` 和遗留 `caption_cache.json`）
139: - **CLI（argparse，与现有 `document_processor` 风格一致）**：
140:   ```bash
141:   python -m scripts.build_knowledge_base \
142:     --source all --reset \
143:     --report-dir reports/knowledge_base
144:   ```
145:   参数：`--source {all,policy,manual}`、`--policy-dir`、`--manual-dir`、`--reset`、`--dry-run`、`--max-chars`、`--overlap`、`--ocr-fallback`、`--caption-images`
146: - **流程**：`discover → parse → quality filter → chunk →（dry-run 仅统计）/ 计算 embedding + upsert → 生成报告`
147: - **幂等**：解析阶段产出稳定 `chunk_id`；每个文件先完成 embedding 并 upsert（同 id 覆盖而不是追加），成功后再查询该 `document_id` 的旧 ID，删除不在新 ID 集合中的残留块；embedding/upsert 失败时不删除旧数据。`--reset` 只重置本次 `--source` 选中的集合，用于全量重建
148: - **写入实现**：使用 `chromadb` 原生 `client.get_or_create_collection(...).upsert(...)`；检索继续复用现有 LangChain `Chroma` 包装，两者指向同一持久化集合，避免依赖 LangChain 未暴露的 upsert 私有接口
149: - **异步约束**：不得在事件循环里直接调用同步写库/重置/计数；异步路径用 `await embeddings.aembed_documents()` 计算向量，再把 Chroma 同步 `upsert`、`get`、`delete`、`reset_*`、`get_collection_count` 通过 `anyio.to_thread.run_sync` 卸载到线程池（与现有 `document_processor` 的文件读取方式一致）
[Output truncated. Continue reading with offset: 150]

---

## Assistant

_Thinking:_

I now have comprehensive info. Need answer in Chinese, analysis of PDF handling, not implementation. Plan mode, we're just explaining, not modifying. Should mention flow, files, key functions, actual behavior. Possibly include a diagram? User just asks analysis, so structured explanation.

Let's also quickly check test_document_parser to see exact assertions maybe not needed. And maybe check whether main app use manual PDF at runtime? It's ingested into chroma. Fine.

Let's detail pipeline:

1. Entry points:
   - `python -m scripts.build_knowledge_base --source manual --ocr-fallback --reset` official path
   - `python -m rag.document_processor` legacy
2. File discovery: raw_data/manual_docs *.pdf (also md/txt supported in same parser; policy docs md)
3. Parsing (`DocumentParser._parse_pdf`):
   - PyMuPDF open, check encrypted/page_count==0
   - metadata title -> pdf_title; document_id = stem
   - per page iterate:
     - `page.get_text("text")` native text
     - `page.find_tables()` tables
     - `page.get_images(full=True)` images
     - quality assessment with `assess_page_quality`
     - optional OCR fallback when quality issues in blank/page_num_only/garbled/too_short/image_only: render 200 DPI, PaddleOCR (mobile det/rec), aggregate rec_scores into OcrStats line_count/mean/p10/low_ratio
     - optional caption with vision model for images, MD5 cache, extracted image saved reports/knowledge_base/images
     - final indexing decision with has_table/has_caption (`with_indexing_decision`)
     - skip low quality pages, log and record in page_qualities
     - `_extract_page_blocks`: tables → markdown, text blocks exclude regions overlapping table bbox, sort by y/x to preserve order; fallback whole page text
   - Returns ParsedDocument blocks + page_qualities + doc_metadata.
4. Quality rules (document_quality):
   - blank, page_num_only, garbled, too_short, image_only, low_ocr_confidence/suspect_ocr using p10 & low_ratio
   - indexed rules.
5. Chunking (`chunk_by_sections`):
   - group by (section,page); PDF sections absent since parser doesn't infer section from headings (note: PDF blocks section=None, unlike MD). So groups by page effectively.
   - split text at Chinese sentence boundaries with overlap 50, tables/captions/protected safety blocks preserved; long tables split by rows repeating header; short blocks merged; drop <10 effective chars.
   - dedupe identical chunks in `_to_documents`; stable chunk_id doc::page::index; metadata page, block_type, table_index/image_path.
6. Ingestion:
   - vector store manual_docs collection; embedding BAAI/bge-m3 via SiliconFlow OpenAI-compatible API; batches 32; upsert stable IDs; delete stale IDs; reset optional; reports build_report/quality_report; 625 chunks for 65-page PDF, 61 pages indexed, 4 skipped (1 too_short, 3 suspect OCR).
7. Retrieval/use:
   - manual retriever searches manual_docs with optional product_model/issue_type filters; fallback; returns documents with page/section metadata; agent subgraph prompt uses S1... sources with page citations. But note PDF metadata has no product_model/issue_type, so filters likely absent/not used. The parser only gets generic metadata + pdf_title. Manual PDF has no front matter, so no product_model/issue_type, thus issue_type filtering returns nothing and fallback fires.
8. Auxiliary/eval scripts:
   - raw_data/manual_docs/pdf_quanlity_check.py prototype
   - fill_source_span.py/generate_pdf_golden.py etc using pdfplumber for golden set, not production pipeline
   - check_pdf_metadata uses pypdf only diagnostic.
9. Observations/issues:
   - Three PDF libs: pymupdf main, pdfplumber for eval QC prototype, pypdf metadata diagnostic/tests. Potential maintenance confusion; unify.
   - PDF section metadata is always None; page-level only. Could infer headings from font size but not implemented.
   - Table detection via find_tables can misdetect/no detect; code handles overlap and fallback but not a guarantee.
   - OCR fallback only when explicitly enabled; page 1, 11, 12, 17 excluded, safety content page 8-17 now indexed? Report says 65 pages, 61 indexed. Page 1 skipped too_short, 11,12,17 suspect_ocr.
   - Images/captions default off; images not indexed unless caption; caption cache path reports/... maybe caption_cache.json at repo root old file.
   - No cross-page merge (by design for page accuracy); 10-char min chunk can be too short? default min 120 merge but <10 dropped. build report min 10.
   - `document_id` uses filename stem so Chinese stable; if filename changes chunk IDs change; no file hash/version.
   - Parsing is sequential page-by-page, 65 pages took 1071s with OCR. Could parallelize but PaddleOCR model not thread-safe maybe.
   - Scanned PDF pages rely on OCR; the native path quality gate may skip pages that are only images unless caption or OCR enabled.
   - Page level skip strategy means missing safety pages when OCR disabled—documented known gap, mitigated by flag but not default. Default build script without --ocr-fallback loses scanned content (important).
   - The `quality_report.json` in reports is runtime generated; root `caption_cache.json` exists maybe stale (pyproject mentions ignore). Not central.
   - Retrieval metadata issue: parser gives no product_model/issue_type; retriever filters on these, fallback only for issue_type; product_model filter if supplied would return empty. Could be a bug/potential improvement. Let's verify manual PDF doc metadata from quality? Build report document_id only; metadata no product_model. If user/product model passed by agent, results empty and no fallback for product_model. Maybe worth flagging.
   - no page-level dedupe issue across pages; duplicates inside doc only.
   - `with_indexing_decision`: `too_short` + has_table keeps page. Fine.
   - `_extract_page_blocks` drops text blocks overlapping tables entirely, possibly loses captions around table; acceptable.
   - OCR error types: catches RuntimeError/ValueError but PaddleOCR may raise other exceptions; not central.

Need answer in Chinese, concise but thorough. User asked "分析一下项目PDF是怎么处理的" so provide an "分析" not "plan". We can include flow diagram in text/mermaid maybe. Keep likely 600-1000 Chinese chars? Desired oververbosity 5, so moderate detail. Since this is a codebase analysis, give file references and findings.

Let's ensure no need to read tests further. Maybe retrieve golden eval details? Not necessary but mention eval scripts use pdfplumber.

Potential nuance: Does parser support PDF policy docs too? `_parse_document` routes any .pdf to `_parse_pdf`, regardless of source_type. So yes.

Also note `pdf_title` uses doc.metadata "title" but actual PDF may not have; then absent.

Let's structure:

- 总览: PDF → PyMuPDF per-page → quality gate → optional OCR/caption → structured blocks → chunking → Chroma → retrieval.
- 逐环节
- 实际数据结果
- 关键设计点/优点
- 风险与可改进点
- 辅助脚本

Use table for quality rules. Mention line ranges maybe file:line.

Let's ensure accuracy on `source` counting 51 native 14 ocr. 61 indexed? 65 total, 4 skipped. With OCR enabled. 625 chunks, avg 426, max 500, min 10. 1071 sec. Good.

Could mention `raw_data/manual_docs/quality_report.json` is old prototype output maybe. Reports runtime.

Mention chunk groups by `(section,page)`; for PDF `section` is None, so page grouping. That's a notable insight.

Also retrieval uses `manual_docs` with `page` metadata and source_info page, citation in finalize. Good.

Let's write answer in Chinese, with file paths. Since in plan mode no file changes. It's okay to answer directly.

## 总体链路

这个项目对 PDF 的处理采用 **“PyMuPDF 逐页解析，再做页面质量检查、可选 OCR 和图片 caption，然后切块、写入向量库”** 的离线入库流程；PDF 不提供在线下载或预览能力。

```
raw_data/manual_docs/*.pdf
        ↓
DocumentParser._parse_pdf          rag/document_parser.py
        ↓ 逐页
原生文本 / 表格 / 图片 + 页面质量判断
        ↓ 可选
PaddleOCR（--ocr-fallback）/ 视觉模型 caption（--caption-images）
        ↓
ParsedBlock（text / table / image_caption，带 page）
        ↓
chunk_by_sections                  rag/chunker.py
        ↓
DocumentProcessor._to_documents    rag/document_processor.py
        ↓
ChromaDB manual_docs 集合           rag/vector_store.py
        ↓
ManualRetriever 检索                agent/tools/manual_retriever.py
        ↓
说明书子图生成回答并引用页码         agent/subgraphs/manual_agent.py
```

正式入口是：

```bash
python -m scripts.build_knowledge_base --source manual --reset --ocr-fallback
```

`rag/document_processor.py` 也保留了旧的 CLI 入口，但新的构建流程集中在 `scripts/build_knowledge_base.py`。

---

## 1. PDF 解析：`rag/document_parser.py`

核心方法是 `DocumentParser._parse_pdf()`：

1. 用 **PyMuPDF** 打开 PDF：
   - 加密 PDF 直接报错；
   - 没有页面的 PDF 直接报错；
   - 读取 PDF 自带 `title`，写入 `pdf_title` 元数据；
   - `document_id` 默认取文件名 stem。

2. 逐页处理：
   - `page.get_text("text")` 提取原生文本；
   - `page.find_tables()` 检测表格；
   - `page.get_images(full=True)` 判断是否有图片；
   - 对每页调用 `assess_page_quality()` 生成质量信息。

3. 表格处理：
   - 表格转成 Markdown 表格；
   - 正文块如果和表格 bbox 重叠，会被排除，避免同一内容重复入库；
   - 文本块和表格按页面坐标 `(y, x)` 排序，尽量保持阅读顺序；
   - 如果表格检测异常导致没有块，回退为整页文本。

4. 返回值是 `ParsedDocument`，包含：
   - `blocks`：文本/表格/图片 caption 块；
   - `page_qualities`：每页质量和是否入库；
   - `doc_metadata`：文件名、document_id、pdf_title 等。

> 注意：PDF 解析目前 **不生成 section 元数据**。只有 Markdown 会按标题生成 `section`，PDF 的块基本是 `section=None`，主要靠 `page` 定位。

---

## 2. 页面质量过滤：`rag/document_quality.py`

规则如下：

| 问题 | 判定 |
|---|---|
| `blank` | 去空白后有效字符 < 5 |
| `page_num_only` | 去掉页码/“第 N 页”/“N / M”后剩余 < 10 |
| `garbled` | `\ufffd`、`(cid:N)` 占比 > 10%，或异常字符占比 > 30% |
| `too_short` | 有效字符 < 30 |
| `image_only` | 无有效文本但有图片 |
| `suspect_ocr` | OCR 的 `p10 < 0.60` 或低分行占比 ≥ 10% |
| `low_ocr_confidence` | OCR 的 `p10 < 0.50` 或低分行占比 ≥ 20% |

最终入库决策：

- `blank`、`page_num_only`、`garbled`、OCR 低置信度页 **默认不入库**；
- `too_short` / `image_only` 页面只有存在表格或图片 caption 时才允许入库；
- 被跳过的页面会写入质量报告，不会静默丢弃。

这里没有使用 OCR 平均分作为唯一标准，而是同时看 `p10` 和低分行占比，避免“45 行清晰 + 5 行乱码”被平均分掩盖。

---

## 3. OCR 与图片 caption

### OCR：默认关闭，显式开启

开启 `--ocr-fallback` 后，仅对质量有问题的页面执行：

1. `page.get_pixmap(dpi=200)` 渲染成图片；
2. 使用 **PaddleOCR** 识别；
3. 汇总逐行识别分：
   - `line_count`
   - `mean`
   - `p10`
   - `low_ratio`
4. 重新做质量判定，低质量页仍然不入库。

### 图片 caption：默认关闭

开启 `--caption-images` 后：

- 提取 PDF 内图片；
- 用图片 MD5 做缓存，缓存文件是 `reports/knowledge_base/caption_cache.json`；
- 缓存未命中才调用视觉模型；
- caption 作为 `image_caption` 块入库，附带 `page`、`image_path`、`image_hash`；
- 必须配置 `VISION_MODEL`，否则直接报错，不会静默跳过。

---

## 4. 切块：`rag/chunker.py`

`chunk_by_sections()` 的规则：

- 按 `(section, page)` 分组；
- 由于 PDF 的 `section=None`，PDF 实际上是 **按页分组**；
- 正文按中文句末标点 `。！？；` 切分，默认：
  - `chunk_size=500`
  - `overlap=50`
  - `min_chars=120`
- 表格、图片 caption、包含“警告/注意/切勿/必须/禁止”的块整块保留；
- 表格超长时按行拆分，并重复表头；
- 过短正文块会与同组相邻正文块合并；
- 最终丢弃有效字符 < 10 的块。

入库时还会：

- 同一个文档内完全相同的 chunk 去重；
- 生成稳定 `chunk_id`：`{document_id}::{page or 0}::{chunk_index}`；
- 写入 `page`、`block_type`、`section` 等元数据。

---

## 5. 入库与检索

- 向量库使用 **ChromaDB**，PDF 说明书进入 `manual_docs` 集合；
- embedding 使用硅基流动 `BAAI/bge-m3`；
- 每批 32 条调用 embedding，然后通过原生 `upsert` 按稳定 ID 覆盖写入；
- 写入成功后会删除同一 `document_id` 的旧残留块，保证重复构建幂等；
- `--reset` 会重建本次选中的集合。

检索侧：

- `agent/tools/manual_retriever.py` 调用 `search_manual_documents()`；
- 支持 `product_model`、`issue_type` 过滤；
- 返回的文档会补充 `source_info`，包含 `page`、`section` 等信息；
- 说明书子图和最终回答可以引用页码。

---

## 6. 实际处理结果

当前 `reports/knowledge_base/` 中的真实构建结果：

| 指标 | 数值 |
|---|---|
| PDF 页数 | 65 |
| 入库页数 | 61 |
| 跳过页数 | 4 |
| 生成 chunk 数 | 625 |
| chunk 平均长度 | 426 字符 |
| 最大长度 | 500 |
| 最小长度 | 10 |
| 原生文本页 | 51 |
| OCR 页 | 14 |
| 构建耗时 | 约 1071 秒 |

跳过的 4 页：

- 第 1 页：`too_short`
- 第 11、12、17 页：`suspect_ocr`，OCR 置信度偏低，默认不入库

---

## 7. 辅助脚本说明

项目根目录还有几组和 PDF 相关的脚本，但它们 **不属于生产入库链路**：

| 文件 | 用途 |
|---|---|
| `raw_data/manual_docs/pdf_quanlity_check.py` | 早期 PDF 质检原型，使用 pdfplumber + PaddleOCR |
| `generate_pdf_golden.py` / `gen_pdf_golden.py` | 基于 PDF 页码生成评测题 |
| `fill_source_span.py` | 用 pdfplumber 从 PDF 抽取评测题原文 |
| `check_pdf_metadata.py` | 用 pypdf 查看 PDF 元数据，属于诊断脚本 |
| `rag/eval/*.py` | RAG 召回评测，会识别 PDF 来源 |

所以项目里同时出现了 **PyMuPDF、pdfplumber、pypdf** 三个 PDF 库：

- `pymupdf`：生产解析主链路；
- `pdfplumber`：评测/原型质检；
- `pypdf`：元数据诊断和部分测试。

---

## 8. 主要设计优点

1. **按页保留页码**：切块不跨页，检索结果能准确引用 PDF 页码。
2. **质量门控明确**：低质量页不会把乱码或页码残片写进向量库。
3. **表格结构化保留**：表格转 Markdown，超长时重复表头。
4. **OCR 是显式开关**：默认不开，避免无意改变索引内容；开启后仍有置信度过滤。
5. **幂等入库**：稳定 `chunk_id` + upsert + 清理旧块，重复构建不会产生重复数据。
6. **有质量报告**：`quality_report.json` 能看到每页为什么被跳过。

---

## 9. 潜在问题与改进点

1. **PDF 没有 `section` 元数据**
   - 目前只能按页引用，无法按“安全注意事项 / 故障排查”等章节过滤或展示。
   - 可考虑用字体大小/加粗层级推断标题，或人工维护章节映射。

2. **默认构建不会 OCR**
   - 如果用户直接执行 `python -m scripts.build_knowledge_base --source manual`，扫描页/图片页内容不会入库。
   - 文档里已记录这个缺口，但默认行为仍有风险。

3. **检索过滤字段不完整**
   - PDF 元数据没有 `product_model`、`issue_type`；
   - `ManualRetriever` 如果传入 `product_model` 过滤，当前 PDF 数据会直接返回空，而且没有针对 `product_model` 的回退逻辑。
   - `issue_type` 有回退，但本质也是因为元数据缺失。

4. **三个 PDF 库并存**
   - 生产代码用 PyMuPDF，评测脚本用 pdfplumber，诊断脚本用 pypdf；
   - 长期维护上建议明确边界，避免新代码继续混用。

5. **解析是串行逐页处理**
   - 65 页带 OCR 构建耗时约 18 分钟；
   - 如果 PDF 数量增加，需要考虑并行页处理或缓存 OCR 结果。

6. **表格检测依赖 PyMuPDF `find_tables()`**
   - 对无边框表格、复杂合并单元格可能漏检或误检；
   - 当前有 bbox 去重和整页回退，但不能保证所有表格都结构化正确。

---

## 结论

这个项目的 PDF 处理是一个比较完整的 **离线 RAG 入库流水线**：

**PyMuPDF 逐页解析 → 页面质量门控 → 可选 OCR/caption → 按页切块 → 稳定 ID 入 Chroma → 检索时带页码引用。**

核心代码集中在：

- `rag/document_parser.py`
- `rag/document_quality.py`
- `rag/chunker.py`
- `rag/document_processor.py`
- `rag/vector_store.py`

当前最值得关注的两点是：**PDF 缺少章节元数据**，以及 **默认不开启 OCR 时扫描页内容会缺失**。
