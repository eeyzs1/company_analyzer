# PRD: Company Analyzer — 求职者公司深度分析平台

## 1. Introduction/Overview

求职者在求职过程中，往往只能获取公司名称和招聘网站上的岗位信息，难以全面了解一家公司的真实状况。Company Analyzer 是一个 Web 应用，用户只需输入公司名称，系统即可自动从公开数据源爬取信息，结合 AI 分析，从公司业务、发展前景、管理层能力、组织架构、薪酬体系、人才培养、公司文化、负面舆情、员工态度等多个维度进行深度剖析，生成客观中立的分析报告，帮助求职者和职业规划师做出明智的职业决策。

**核心价值：** 将分散在互联网各处的公司信息聚合、结构化，通过 AI 生成中立客观的公司评估报告，让求职者不再"盲选"公司。

**技术理念：** 纯 Python 技术栈，零外部服务依赖。只需 `pip install -r requirements.txt` 即可运行，无需安装 Docker、Redis、PostgreSQL、Node.js 等任何额外软件。

## 2. Goals

- 用户仅需输入公司名称，系统自动采集并分析公司全维度信息
- 支持快速扫描（5 分钟内）和深度分析（15-30 分钟）两种模式
- 生成包含综合评分、各维度评分、风险预警和入职推荐的分析报告
- 报告客观中立，同时呈现公司优缺点，不偏袒任何一方
- 支持求职者和职业规划师两类用户角色
- 分析报告可导出为 PDF 供离线查看和分享
- **纯 Python 运行，零外部服务依赖**

## 3. User Stories

### US-001: 项目初始化与目录结构搭建
**Description:** As a developer, I need to initialize the project with a pure Python stack so that all subsequent features can be built without installing anything beyond pip.

**Acceptance Criteria:**
- [ ] Create project structure: app/ (main package), app/templates/ (Jinja2), app/static/ (CSS/JS), app/api/, app/models/, app/services/, app/crawlers/, migrations/
- [ ] Create requirements.txt with: fastapi, uvicorn[standard], sqlalchemy, aiosqlite, jinja2, python-multipart, httpx, beautifulsoup4, python-jose[cryptography], passlib[bcrypt], pydantic, pydantic-settings, weasyprint, alembic
- [ ] Create app/main.py with FastAPI app, Jinja2 template mounting, and static files serving
- [ ] Create app/config.py with Pydantic Settings for all configuration (DB path, LLM API keys, etc.)
- [ ] uvicorn app.main:app --reload starts without errors
- [ ] Visiting http://localhost:8000 shows a placeholder page

### US-002: 数据库设计与建模 (SQLite + SQLAlchemy)
**Description:** As a developer, I need a well-designed SQLite database schema so that all data is properly stored without needing PostgreSQL.

**Acceptance Criteria:**
- [ ] Create SQLAlchemy models: companies, crawl_tasks, crawl_results, analyses, analysis_dimensions, users, user_analyses
- [ ] Configure SQLAlchemy with aiosqlite for async SQLite access
- [ ] Create Alembic migration setup and initial migration script
- [ ] Create seed script to populate initial data source registry
- [ ] Run alembic upgrade head successfully, verify tables created in company_analyzer.db

### US-003: 数据爬取引擎 — 工商信息与公司概况
**Description:** As a developer, I need a crawling module for business registration info so that the system has foundational company data.

**Acceptance Criteria:**
- [ ] Create BaseCrawler: async httpx client, rate limiting (asyncio.Semaphore), retry logic, User-Agent rotation
- [ ] Create business_crawler inheriting BaseCrawler for business info sources
- [ ] Extract: company name, legal representative, registered capital, founding date, business scope, operating status
- [ ] Store raw crawl results in crawl_results table with timestamp
- [ ] Unit tests for data extraction logic pass (pytest)

### US-004: 数据爬取引擎 — 新闻与舆情
**Description:** As a developer, I need a module that crawls news and public sentiment data so that the system can identify negative publicity and reputation issues.

**Acceptance Criteria:**
- [ ] Create news_crawler inheriting BaseCrawler for news sources
- [ ] Crawl recent news articles mentioning the company name with pagination support
- [ ] Extract: article title, source, date, content snippet, URL
- [ ] Implement sentiment pre-classification using keyword matching (positive/neutral/negative)
- [ ] Store articles with metadata and sentiment label in database
- [ ] Unit tests for news extraction and sentiment classification pass (pytest)

### US-005: 数据爬取引擎 — 招聘与薪酬信息
**Description:** As a developer, I need a module that crawls job posting and salary data so that the system can analyze compensation structure and hiring trends.

**Acceptance Criteria:**
- [ ] Create job_crawler inheriting BaseCrawler for job site sources
- [ ] Crawl active job postings for the target company
- [ ] Extract: job title, salary range, location, requirements, department
- [ ] Crawl salary benchmark data for the industry and region
- [ ] Store job data with metadata in database
- [ ] Unit tests for job data extraction pass (pytest)

### US-006: 数据爬取引擎 — 员工评价与公司文化
**Description:** As a developer, I need a module that crawls employee reviews so that the system can assess company culture and employee satisfaction.

**Acceptance Criteria:**
- [ ] Create review_crawler inheriting BaseCrawler for review sources
- [ ] Crawl employee reviews and ratings for the target company
- [ ] Extract: rating score, review content, job title, date, pros/cons
- [ ] Normalize different rating scales to 1-5 range across platforms
- [ ] Store review data with metadata in database
- [ ] Unit tests for review extraction and normalization pass (pytest)

### US-007: 异步任务调度 (asyncio BackgroundTasks)
**Description:** As a developer, I need async task scheduling using pure Python so that crawling and analysis run in the background without blocking the API.

**Acceptance Criteria:**
- [ ] Create task_manager.py using asyncio: manages crawl and analysis tasks as background coroutines
- [ ] Task status tracking: pending → running → completed/failed
- [ ] crawl_orchestrator: runs all 4 crawlers concurrently via asyncio.gather
- [ ] analysis_orchestrator: runs after crawl completes, processes data through AI service
- [ ] GET /api/tasks/{id}/status endpoint returns progress percentage and current phase
- [ ] Integration test: submit search, verify background task completes and stores results

### US-008: AI 分析引擎 — 核心分析服务
**Description:** As a developer, I need an AI analysis service that processes collected data and generates structured analysis for each dimension.

**Acceptance Criteria:**
- [ ] Create analysis_service.py with LLM integration via httpx (support OpenAI and Claude API)
- [ ] Implement 9 dimension prompt templates: business overview, development prospects, management capability, org structure, compensation system, talent development, company culture, negative sentiment, employee treatment
- [ ] Each dimension output: summary, key findings, evidence citations, risk level
- [ ] Implement quick scan mode: analyze 5 core dimensions with summarized data
- [ ] Implement deep analysis mode: analyze all 9 dimensions with full data cross-validation
- [ ] Store analysis results in database with version tracking
- [ ] Unit tests for analysis pipeline pass (pytest)

### US-009: AI 分析引擎 — 评分与推荐系统
**Description:** As a job seeker, I want to see comprehensive scores and a recommendation so that I can quickly judge whether the company is worth joining.

**Acceptance Criteria:**
- [ ] Implement dimension scoring algorithm: 1-100 scale per dimension
- [ ] Implement weighted overall score: business 15%, prospects 15%, management 12%, org 8%, compensation 15%, talent 10%, culture 10%, sentiment 8%, employee 7%
- [ ] Generate risk indicators: red/yellow/green light per dimension
- [ ] Generate employment recommendation: 强烈推荐/推荐/谨慎考虑/不推荐
- [ ] Recommendation includes reasoning summary
- [ ] Score weights stored in config and transparent to users
- [ ] Unit tests for scoring and recommendation logic pass (pytest)

### US-010: 后端 API — 认证与公司搜索
**Description:** As a developer, I need auth and company search API endpoints so that users can register, login, and search for companies.

**Acceptance Criteria:**
- [ ] POST /api/auth/register, POST /api/auth/login, GET /api/users/profile
- [ ] POST /api/companies/search, GET /api/companies/{id}
- [ ] JWT auth middleware using python-jose
- [ ] Pydantic schemas for request/response validation
- [ ] Integration tests for all endpoints pass (pytest)

### US-011: 后端 API — 分析结果与对比
**Description:** As a developer, I need analysis and comparison API endpoints so that users can retrieve reports and compare companies.

**Acceptance Criteria:**
- [ ] GET /api/analyses/{id}, GET /api/analyses, DELETE /api/analyses/{id}, GET /api/analyses/{id}/status
- [ ] POST /api/compare, POST /api/analyses/{id}/upgrade
- [ ] Integration tests for all endpoints pass (pytest)

### US-012: 前端 — 基础布局与首页搜索 (Jinja2 + HTMX)
**Description:** As a job seeker, I want a clean homepage with a search bar and mode selection so that I can start analyzing a company quickly.

**Acceptance Criteria:**
- [ ] base.html: HTML skeleton with Tailwind CDN, HTMX CDN, common nav/header/footer
- [ ] index.html: centered search bar, mode toggle (快速扫描/深度分析)
- [ ] HTMX: search form posts and redirects to progress page
- [ ] Loading spinner and error handling via HTMX
- [ ] Responsive layout
- [ ] Visiting http://localhost:8000 shows the homepage correctly

### US-013: 前端 — 分析进度页面
**Description:** As a job seeker, I want to see the analysis progress so that I know when my report will be ready.

**Acceptance Criteria:**
- [ ] progress.html: company name, mode, circular progress indicator, status text
- [ ] HTMX polling every 3s for progress updates
- [ ] Auto-redirect to report page on completion
- [ ] Show estimated time

### US-014: 前端 — 分析报告页面
**Description:** As a job seeker, I want to view a well-structured analysis report so that I can understand all aspects of the company.

**Acceptance Criteria:**
- [ ] report.html: overall score gauge, recommendation badge, 9 dimension cards
- [ ] Expandable dimension details via HTMX
- [ ] Pros/cons sections, risk warnings panel
- [ ] 加入对比 and 导出 PDF buttons
- [ ] Responsive grid layout

### US-015: 前端 — 用户认证页面
**Description:** As a user, I want to register and login so that I can save my analysis history and access role-specific features.

**Acceptance Criteria:**
- [ ] register.html and login.html with form validation
- [ ] JWT cookie (httponly) on success, redirect to homepage
- [ ] Inline error messages via HTMX

### US-016: 前端 — 分析历史与 PDF 导出
**Description:** As a job seeker, I want to view my past analyses and export reports so that I can review and compare companies over time.

**Acceptance Criteria:**
- [ ] history.html: analysis table with actions
- [ ] PDF generation via WeasyPrint
- [ ] HTMX delete with confirmation

### US-017: 前端 — 公司对比页面
**Description:** As a job seeker, I want to compare companies side by side so that I can make informed choices between offers.

**Acceptance Criteria:**
- [ ] compare.html: radar chart (Chart.js CDN), side-by-side table
- [ ] Highlight best scores, pros/cons comparison
- [ ] Add/remove companies via HTMX search

### US-018: 前端 — 职业规划师功能
**Description:** As a career planner, I want to manage multiple analysis projects and share reports with clients so that I can provide professional career advice.

**Acceptance Criteria:**
- [ ] planner_dashboard.html: client projects list
- [ ] Create new project form
- [ ] Share report via unique UUID link (no login required)
- [ ] Read-only share_report.html

## 4. Functional Requirements

- FR-1: 用户输入公司名称后，系统自动触发多数据源并行爬取
- FR-2: 爬取引擎支持工商信息、新闻舆情、招聘薪酬、员工评价四大类数据源
- FR-3: 爬取引擎具备反爬策略应对能力（限速、User-Agent 轮换、重试）
- FR-4: AI 分析引擎基于 LLM 对 9 个维度生成结构化分析
- FR-5: 每个维度分析包含：摘要、关键发现、证据引用、风险等级
- FR-6: 评分系统为每个维度生成 1-100 分，并计算加权综合分
- FR-7: 风险预警系统为每个维度标注红/黄/绿灯
- FR-8: 入职推荐分为四档：强烈推荐/推荐/谨慎考虑/不推荐
- FR-9: 支持快速扫描（5 分钟，核心维度）和深度分析（15-30 分钟，全维度交叉验证）
- FR-10: 用户可从快速扫描升级到深度分析
- FR-11: 支持求职者和职业规划师两种用户角色
- FR-12: 职业规划师可管理多个分析项目并分享报告
- FR-13: 报告支持 PDF 导出（WeasyPrint）
- FR-14: 支持公司对比（2-4 家）
- FR-15: 分析结果客观中立，同时呈现优缺点
- FR-16: 纯 Python 运行，无需 Docker/Redis/PostgreSQL/Node.js

## 5. Non-Goals (Out of Scope)

- 不提供内部举报或匿名爆料功能
- 不提供实时监控公司变化的功能（当前为按需分析）
- 不提供社交功能（评论、讨论区）
- 不提供薪资谈判辅助
- 不提供法律纠纷查询
- 不做移动端原生 App（仅响应式 Web）
- 不对接企业内部数据（仅使用公开信息）
- 不使用 Docker/Redis/Celery/PostgreSQL/Node.js

## 6. Design Considerations

- 首页简洁：搜索框居中，模式选择清晰
- 报告页面采用仪表盘风格，综合评分突出显示
- 维度分析使用卡片式布局，可展开/折叠
- 风险预警使用红/黄/绿三色直观标识
- 对比页面使用雷达图直观展示差异
- 整体色调专业稳重，避免花哨
- 响应式设计，支持桌面和平板
- Jinja2 服务端渲染 + HTMX 交互，无需前端构建工具

## 7. Technical Considerations

- **后端：** Python FastAPI + SQLAlchemy + aiosqlite (SQLite 异步) + asyncio
- **数据库：** SQLite（Python 内置，零安装）
- **异步任务：** asyncio + FastAPI BackgroundTasks（无 Redis/Celery）
- **缓存：** Python functools.lru_cache + SQLite（无 Redis）
- **前端：** Jinja2 模板 + HTMX（交互）+ Tailwind CSS CDN（样式）
- **图表：** Chart.js CDN（雷达图）
- **AI：** LLM API（OpenAI GPT-4 / Claude）via httpx
- **爬取：** httpx + BeautifulSoup4，支持异步并发
- **PDF：** WeasyPrint（纯 Python PDF 生成）
- **认证：** python-jose (JWT) + passlib[bcrypt]
- **配置：** pydantic-settings（环境变量 / .env 文件）
- **安全：** JWT HTTP-only Cookie 认证、API 限流、输入验证、SQL 注入防护
- **唯一外部依赖：** Python 3.11+ 和 pip

## 8. Success Metrics

- 搜索公司后，快速扫描模式 5 分钟内返回结果
- 深度分析模式 30 分钟内返回完整报告
- 分析报告覆盖 9 个维度，每个维度至少引用 3 条证据
- 用户对报告有用性评分 ≥ 4.0/5.0
- 项目仅需 `pip install -r requirements.txt` 即可运行

## 9. Open Questions

- 各数据源的反爬策略更新频率如何？是否需要定期维护爬虫？
- LLM 分析的 token 成本如何控制？是否需要缓存分析结果？
- 评分权重如何确定？是否需要 A/B 测试优化？
- 是否需要支持非中国大陆公司的分析？
- 职业规划师的付费模式如何设计？
- WeasyPrint 在 Windows 上的字体渲染是否需要额外配置？
