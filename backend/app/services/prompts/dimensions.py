DIMENSION_PROMPTS = {
    "business_overview": {
        "name": "工商与经营概况",
        "quick": """请基于以下公司数据，分析该公司的工商与经营概况。
要求：
1. 总结（2-3句话）
2. 关键发现（3-5个要点）
3. 风险等级（high/medium/low）

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字",
    "key_findings": ["发现1", "发现2", "发现3"],
    "evidence": ["来源URL1", "来源URL2"],
    "risk_level": "high/medium/low"
}}""",
        "deep": """请基于以下公司数据，深度分析该公司的工商与经营概况。
要求全面评估以下方面：
- 注册资本与实缴情况
- 经营状态与存续年限
- 业务范围与主营业务
- 股东结构与关联企业
- 行政许可与资质

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字（2-3句话）",
    "key_findings": ["发现1", "发现2", "发现3", "发现4", "发现5"],
    "evidence": ["来源URL1", "来源URL2"],
    "risk_level": "high/medium/low",
    "detailed_analysis": "详细分析文字"
}}""",
    },
    "development_prospects": {
        "name": "发展前景",
        "quick": """请基于以下公司数据，分析该公司的发展前景。
要求：
1. 总结（2-3句话）
2. 关键发现（3-5个要点）
3. 风险等级（high/medium/low）

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字",
    "key_findings": ["发现1", "发现2", "发现3"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low"
}}""",
        "deep": """请基于以下公司数据，深度分析该公司的发展前景。
要求全面评估：
- 行业趋势与市场空间
- 公司增长轨迹
- 融资历程与资本实力
- 竞争格局与市场地位
- 技术创新能力

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字（2-3句话）",
    "key_findings": ["发现1", "发现2", "发现3", "发现4", "发现5"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low",
    "detailed_analysis": "详细分析文字"
}}""",
    },
    "management_capability": {
        "name": "管理层能力",
        "quick": """请基于以下公司数据，分析该公司的管理层能力。
要求：
1. 总结（2-3句话）
2. 关键发现（3-5个要点）
3. 风险等级（high/medium/low）

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字",
    "key_findings": ["发现1", "发现2", "发现3"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low"
}}""",
        "deep": """请基于以下公司数据，深度分析该公司的管理层能力。
要求全面评估：
- 核心管理团队背景
- 管理层稳定性
- 战略决策能力
- 公司治理结构
- 高管变动情况

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字（2-3句话）",
    "key_findings": ["发现1", "发现2", "发现3", "发现4", "发现5"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low",
    "detailed_analysis": "详细分析文字"
}}""",
    },
    "org_structure": {
        "name": "组织架构",
        "quick": """请基于以下公司数据，分析该公司的组织架构。
要求：
1. 总结（2-3句话）
2. 关键发现（3-5个要点）
3. 风险等级（high/medium/low）

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字",
    "key_findings": ["发现1", "发现2", "发现3"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low"
}}""",
        "deep": """请基于以下公司数据，深度分析该公司的组织架构。
要求全面评估：
- 部门设置与职能划分
- 层级结构与管理幅度
- 招聘规模与人员流动
- 团队规模变化趋势
- 组织效率评估

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字（2-3句话）",
    "key_findings": ["发现1", "发现2", "发现3", "发现4", "发现5"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low",
    "detailed_analysis": "详细分析文字"
}}""",
    },
    "compensation_system": {
        "name": "薪酬体系",
        "quick": """请基于以下公司数据，分析该公司的薪酬体系。
要求：
1. 总结（2-3句话）
2. 关键发现（3-5个要点）
3. 风险等级（high/medium/low）

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字",
    "key_findings": ["发现1", "发现2", "发现3"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low"
}}""",
        "deep": """请基于以下公司数据，深度分析该公司的薪酬体系。
要求全面评估：
- 薪资水平与行业对比
- 薪酬结构（基本+绩效+期权）
- 加班与工作强度
- 福利待遇
- 薪酬公平性

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字（2-3句话）",
    "key_findings": ["发现1", "发现2", "发现3", "发现4", "发现5"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low",
    "detailed_analysis": "详细分析文字"
}}""",
    },
    "talent_development": {
        "name": "人才培养",
        "quick": """请基于以下公司数据，分析该公司的人才培养机制。
要求：
1. 总结（2-3句话）
2. 关键发现（3-5个要点）
3. 风险等级（high/medium/low）

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字",
    "key_findings": ["发现1", "发现2", "发现3"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low"
}}""",
        "deep": """请基于以下公司数据，深度分析该公司的人才培养机制。
要求全面评估：
- 培训体系与资源投入
- 晋升通道与职业发展
- 人才流失率
- 内部转岗机会
- 学习成长氛围

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字（2-3句话）",
    "key_findings": ["发现1", "发现2", "发现3", "发现4", "发现5"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low",
    "detailed_analysis": "详细分析文字"
}}""",
    },
    "company_culture": {
        "name": "企业文化",
        "quick": """请基于以下公司数据，分析该公司的企业文化。
要求：
1. 总结（2-3句话）
2. 关键发现（3-5个要点）
3. 风险等级（high/medium/low）

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字",
    "key_findings": ["发现1", "发现2", "发现3"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low"
}}""",
        "deep": """请基于以下公司数据，深度分析该公司的企业文化。
要求全面评估：
- 价值观与使命
- 工作氛围与团队关系
- 领导风格
- 多元化与包容性
- 员工认同感

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字（2-3句话）",
    "key_findings": ["发现1", "发现2", "发现3", "发现4", "发现5"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low",
    "detailed_analysis": "详细分析文字"
}}""",
    },
    "negative_sentiment": {
        "name": "负面舆情",
        "quick": """请基于以下公司数据，分析该公司的负面舆情风险。
要求：
1. 总结（2-3句话）
2. 关键发现（3-5个要点）
3. 风险等级（high/medium/low）

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字",
    "key_findings": ["发现1", "发现2", "发现3"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low"
}}""",
        "deep": """请基于以下公司数据，深度分析该公司的负面舆情风险。
要求全面评估：
- 重大负面事件
- 法律诉讼与仲裁
- 监管处罚记录
- 劳动纠纷
- 媒体报道倾向

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字（2-3句话）",
    "key_findings": ["发现1", "发现2", "发现3", "发现4", "发现5"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low",
    "detailed_analysis": "详细分析文字"
}}""",
    },
    "employee_treatment": {
        "name": "员工待遇",
        "quick": """请基于以下公司数据，分析该公司的员工待遇。
要求：
1. 总结（2-3句话）
2. 关键发现（3-5个要点）
3. 风险等级（high/medium/low）

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字",
    "key_findings": ["发现1", "发现2", "发现3"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low"
}}""",
        "deep": """请基于以下公司数据，深度分析该公司的员工待遇。
要求全面评估：
- 工作生活平衡
- 社保公积金缴纳
- 休假制度
- 员工关怀措施
- 工作环境与安全

公司数据：
{data}

请以JSON格式返回：
{{
    "summary": "总结文字（2-3句话）",
    "key_findings": ["发现1", "发现2", "发现3", "发现4", "发现5"],
    "evidence": ["来源URL1"],
    "risk_level": "high/medium/low",
    "detailed_analysis": "详细分析文字"
}}""",
    },
}

QUICK_DIMENSIONS = [
    "business_overview",
    "development_prospects",
    "compensation_system",
    "negative_sentiment",
    "employee_treatment",
]

DEEP_DIMENSIONS = list(DIMENSION_PROMPTS.keys())
