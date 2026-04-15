# CompanyAnalyzer - 求职者公司深度分析平台

自动爬取公开信息，AI 多维度分析公司，生成客观中立评估报告。

## 功能概览

| 功能 | 说明 |
|------|------|
| 🔍 公司搜索 | 输入公司名称，一键启动分析 |
| ⚡ 快速/深度模式 | 快速扫描（5维度，~2分钟）/ 深度分析（9维度，~5分钟） |
| 🤖 AI 多维度评估 | 工商概况、发展前景、薪酬体系、负面舆情等 |
| 📊 评分报告 | 综合评分 + 风险指示灯 + 就业推荐 |
| ⚖️ 公司对比 | 最多4家公司雷达图对比 |
| 🔗 分享链接 | 生成可分享的分析报告链接 |
| 📄 PDF 导出 | 一键导出分析报告 |
| 👤 用户系统 | 注册/登录，分析历史记录 |

## 技术栈

- **后端**: Python 3.12+ / FastAPI / SQLAlchemy (async) / SQLite
- **爬虫**: Playwright (无头浏览器) + BeautifulSoup4
- **AI**: OpenAI 兼容 API（支持豆包/DeepSeek/Ollama/OpenAI）
- **前端**: Jinja2 + HTMX + Tailwind CSS（服务端渲染，无需 Node.js）

## 快速开始（5分钟上手）

### 1. 环境准备

确保已安装：
- **Python 3.12+**（[下载](https://www.python.org/downloads/)）
- **Git**（可选，用于克隆项目）

### 2. 安装依赖

```bash
cd backend
pip install -r requirements.txt
playwright install chromium
```

> ⚠️ `playwright install chromium` 会下载约 150MB 的浏览器引擎，首次安装需要等待

### 3. 配置 LLM API（3种方式任选其一）

#### 方式 A：一键配置脚本（推荐）

```bash
python setup_llm.py
```

按提示选择 LLM 提供商，输入 API Key，自动写入 `.env` 文件。

#### 方式 B：手动创建 .env 文件

```bash
cp .env.example .env
```

然后编辑 `.env`，填入你的 API Key。推荐配置：

| 提供商 | 价格 | OPENAI_API_BASE | OPENAI_MODEL |
|--------|------|-----------------|--------------|
| 火山引擎 豆包 | **免费** | `https://ark.cn-beijing.volces.com/api/v3` | `doubao-1-5-pro-32k-250115` |
| DeepSeek | 极低价 | `https://api.deepseek.com/v1` | `deepseek-chat` |
| Ollama（本地） | **免费** | `http://localhost:11434/v1` | `qwen2.5:7b` |
| OpenAI | 按量付费 | `https://api.openai.com/v1` | `gpt-4o` |

`.env` 最小配置示例（以豆包为例）：

```env
OPENAI_API_KEY=你的API密钥
OPENAI_API_BASE=https://ark.cn-beijing.volces.com/api/v3
OPENAI_MODEL=doubao-1-5-pro-32k-250115
```

#### 方式 C：使用 Ollama（完全免费，无需联网）

```bash
# 1. 安装 Ollama: https://ollama.com/download
# 2. 拉取模型
ollama pull qwen2.5:7b
# 3. 创建 .env
echo "OPENAI_API_KEY=ollama" > .env
echo "OPENAI_API_BASE=http://localhost:11434/v1" >> .env
echo "OPENAI_MODEL=qwen2.5:7b" >> .env
```

### 4. 配置公共数据平台（可选，推荐）

系统默认通过网页爬虫获取工商信息，但部分网站有会员墙限制。你可以免费接入各地**公共数据开放平台**获取更权威、更完整的企业工商数据。

👉 **[公共数据平台接入指南](public_data_platform_guide.md)**

按照指南注册对应平台、申请接口、将凭证填入 `.env` 即可。系统会根据公司所在省市自动选择对应平台获取数据。

### 5. 启动服务

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

打开浏览器访问 **http://localhost:8000** 即可使用。

### 6. 开始分析

1. 在首页输入公司名称（如"阿里巴巴"）
2. 选择"快速扫描"或"深度分析"
3. 点击"开始分析"
4. 等待进度条完成（快速约2分钟，深度约5分钟）
5. 查看分析报告

## 项目结构

```
backend/
├── app/
│   ├── api/                  # API 路由
│   │   ├── analyses.py       # 分析相关 API
│   │   ├── auth.py           # 认证 API
│   │   ├── companies.py      # 公司搜索 API
│   │   └── tasks.py          # 任务 API
│   ├── crawlers/             # 爬虫模块
│   │   ├── base.py           # Playwright 爬虫基类
│   │   ├── business_crawler.py  # 工商信息（公共数据平台 + 爱企查/天眼查/企查查）
│   │   ├── location_resolver.py  # 公司省市定位（名称解析）
│   │   ├── search_location_resolver.py  # 搜索引擎定位 + 爬虫回溯定位
│   │   ├── public_data_registry.py  # 省市公共数据平台注册表
│   │   ├── public_data_client.py  # 公共数据平台API客户端
│   │   ├── news_crawler.py   # 新闻舆情（百度/搜狗/今日头条）
│   │   ├── job_crawler.py    # 招聘信息（Boss直聘/拉勾/猎聘）
│   │   └── review_crawler.py # 员工评价（看准网/脉脉/知乎）
│   ├── services/             # 业务逻辑
│   │   ├── analysis_service.py  # AI 分析服务
│   │   ├── llm_client.py     # LLM 客户端（OpenAI 兼容）
│   │   ├── scoring_service.py   # 评分引擎
│   │   ├── task_manager.py   # 异步任务管理
│   │   ├── auth.py           # 认证服务
│   │   └── prompts/
│   │       └── dimensions.py # 9维度分析提示词
│   ├── models/models.py      # 数据库模型
│   ├── templates/            # Jinja2 HTML 模板
│   ├── config.py             # 配置管理
│   ├── database.py           # 数据库连接
│   └── main.py               # FastAPI 应用入口
├── tests/                    # 测试套件（63个测试）
├── setup_llm.py              # LLM 一键配置脚本
├── .env.example              # 环境变量模板
└── requirements.txt          # Python 依赖
```

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 首页 |
| GET | `/health` | 健康检查 |
| POST | `/api/auth/register` | 用户注册 |
| POST | `/api/auth/login` | 用户登录 |
| POST | `/api/companies/search` | 搜索公司并启动分析 |
| GET | `/api/analyses/{id}/status` | 获取分析进度 |
| GET | `/api/analyses/{id}` | 获取分析报告 |
| GET | `/api/analyses/` | 分析历史列表 |
| POST | `/api/analyses/compare` | 公司对比 |
| POST | `/api/analyses/{id}/share` | 生成分享链接 |
| GET | `/api/share/{uuid}` | 查看分享报告 |
| DELETE | `/api/analyses/{id}` | 删除分析 |
| GET | `/analyses/{id}/report` | 报告页面 |
| GET | `/analyses/{id}/progress` | 进度页面 |

## 配置项说明

所有配置通过 `.env` 文件或环境变量设置：

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `LLM_PROVIDER` | `openai` | LLM 提供商（openai/claude） |
| `OPENAI_API_KEY` | - | **必填** API 密钥 |
| `OPENAI_API_BASE` | `https://api.openai.com/v1` | API 基础 URL |
| `OPENAI_MODEL` | `gpt-4o` | 模型名称 |
| `CRAWL_USE_PLAYWRIGHT` | `true` | 使用 Playwright 爬虫（推荐） |
| `CRAWL_HEADLESS` | `true` | 无头模式（false 可看到浏览器操作） |
| `CRAWL_PAGE_TIMEOUT` | `30000` | 页面加载超时（毫秒） |
| `USE_PUBLIC_DATA_FIRST` | `true` | 优先使用公共数据平台获取工商信息 |
| `PUBLIC_DATA_CREDENTIALS` | `{}` | 公共数据平台凭证（JSON格式，详见接入指南） |
| `JWT_SECRET_KEY` | `change-me-in-production` | JWT 密钥（生产环境务必修改） |

## 运行测试

```bash
cd backend
python -m pytest tests/ -v
```

## 常见问题

### Q: 爬虫获取不到数据？

部分网站（天眼查、企查查等）有较强的反爬机制，可能无法获取完整数据。系统会自动降级，使用已获取的部分数据进行分析。可以尝试：

- 设置 `CRAWL_HEADLESS=false` 观察浏览器行为
- 增大 `CRAWL_PAGE_TIMEOUT` 和 `CRAWL_NAVIGATION_TIMEOUT`
- 如果某个网站持续失败，系统仍会从其他数据源获取数据

### Q: LLM API 报错 401？

检查 `.env` 中的 `OPENAI_API_KEY` 是否正确。不同提供商的 Key 格式不同：

- 豆包：以 `eyJ` 开头的 JWT 或 API Key
- DeepSeek：以 `sk-` 开头
- Ollama：填 `ollama` 即可

### Q: 如何调试爬虫？

```bash
# 设置为非无头模式，可以看到浏览器操作
echo "CRAWL_HEADLESS=false" >> .env
```

### Q: 分析很慢？

- 快速扫描模式只需分析 5 个维度，速度更快
- 深度分析有 9 个维度，每个维度需要调用 LLM，耗时取决于 API 响应速度
- 使用国内 API（豆包/DeepSeek）比 OpenAI 更快

## LLM 提供商注册指南

### 火山引擎 豆包（推荐，免费）

1. 访问 https://console.volcengine.com/ark
2. 注册/登录火山引擎账号
3. 左侧菜单「API 密钥管理」→「新建 API Key」→ 复制 Key
4. 左侧菜单「推理」→「创建推理接入点」→ 选择模型 `doubao-1-5-pro-32k` → 创建
5. 复制接入点 ID（形如 `ep-xxxxxxxx`）作为 `OPENAI_MODEL`

### DeepSeek（极低价）

1. 访问 https://platform.deepseek.com/
2. 注册/登录 → 充值 10 元（约 5000+ 次分析）
3. 「API Keys」→「创建 API Key」→ 复制

### Ollama（完全免费，本地运行）

1. 安装 Ollama：https://ollama.com/download
2. 终端运行：`ollama pull qwen2.5:7b`
3. 等待模型下载完成（约 4GB）
4. API Key 填 `ollama`，API Base 填 `http://localhost:11434/v1`
