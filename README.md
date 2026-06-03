# 软件实训智能评价系统

> B1 赛题：基于大模型技术的软件实训教学结果检查评价与报表系统

## 功能特性

- **作业管理**：教师发布实训作业，设定要求和评分标准
- **代码提交**：学生在线编写或上传代码文件
- **智能评价**：静态分析 + 大模型四维评分（正确性/可读性/架构/规范）
- **评价报告**：自动生成优点、不足、改进建议
- **统计报表**：班级成绩分布、优秀排行、薄弱知识点分析
- **学生报告**：个人能力雷达图、成绩趋势、个性化建议

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python 3.10+ / FastAPI / SQLAlchemy / SQLite |
| 前端 | Vue 3 / Vite / Element Plus / ECharts |
| AI | DeepSeek / OpenAI 兼容 API |

## 快速启动

### 1. 后端

```bash
cd backend
pip install -r requirements.txt
copy .env.example .env    # 编辑 .env 填入 LLM_API_KEY（可选）
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. 前端

```bash
cd frontend
npm install
npm run dev
```

访问 http://localhost:5173

## 演示账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 教师 | teacher | 123456 |
| 学生 | student1 ~ student5 | 123456 |

## 大模型评价（必配）

本系统**完全基于大模型**进行代码评价，采用两阶段判别：

1. **要求符合度判别**：大模型逐项对照作业要求，判断代码是否真正实现
2. **综合评分**：大模型根据符合度分析，给出四维评分与文字反馈

在 `backend/.env` 中配置：

```
LLM_API_KEY=your-api-key
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
```

支持 OpenAI 兼容 API（DeepSeek、通义千问、OpenAI 等）。

未配置 API Key 时，系统将拒绝提交评价。

## 项目结构

```
├── backend/
│   ├── app/
│   │   ├── main.py              # 应用入口
│   │   ├── models/              # 数据模型
│   │   ├── routers/             # API 路由
│   │   ├── services/            # 业务逻辑
│   │   │   ├── code_analyzer.py # 静态代码分析
│   │   │   ├── llm_evaluator.py # LLM 智能评价
│   │   │   └── report_service.py# 报表统计
│   │   └── utils/               # 工具函数
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── views/               # 页面组件
│       ├── layouts/             # 布局
│       └── stores/              # 状态管理
└── README.md
```

## API 文档

启动后端后访问 http://localhost:8000/docs 查看 Swagger 文档。
