# 个性化音乐推荐系统

> 个人项目 · Python 后端方向

基于协同过滤的个性化音乐推荐系统。后端负责曲库管理、用户行为采集与推荐计算，前端提供推荐结果展示与数据看板。

![功能结构图](docs/architecture.png)

## 功能模块

| 层次 | 模块 | 说明 |
| --- | --- | --- |
| 数据基础层 | 音乐曲库 | 歌曲、歌手、专辑、标签管理 |
| 数据基础层 | 行为采集 | 播放、收藏、跳过、播放时长 |
| 智能推荐层 | 协同过滤 | 基于用户与物品相似度生成推荐 |
| 智能推荐层 | 歌单生成 | 按场景、心情、主题生成歌单 |
| 智能推荐层 | 冷启动引导 | 通过兴趣标签完成新用户初始化 |
| 智能推荐层 | 反馈迭代 | 行为反馈数据回流，持续优化推荐效果 |
| 应用与管理层 | 统计分析 | 点击率、覆盖率等指标展示 |
| 应用与管理层 | 系统管理 | 权限、参数配置、数据备份 |

## 技术栈

- 后端：FastAPI、SQLAlchemy 2.0、Alembic、Pydantic Settings
- 数据：PostgreSQL、Redis（缓存）
- 算法：pandas、NumPy、scikit-learn、jieba
- 采集：Scrapy、Requests、BeautifulSoup
- 前端：Vue 3、Vite、Element Plus、Pinia、Vue Router、ECharts、Axios

## 目录结构

```
.
├── backend/
│   ├── app/
│   │   ├── api/         # 接口路由（/api/v1）
│   │   ├── core/        # 配置、安全、缓存
│   │   ├── db/          # 数据库会话与初始化
│   │   ├── models/      # 数据模型
│   │   ├── services/    # 推荐算法与业务逻辑
│   │   └── scripts/     # 数据采集、导入、推荐效果评估
│   └── requirements.txt
└── frontend/
    ├── src/
    └── package.json
```

## 快速开始

### 1. 启动后端

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt

copy .env.example .env          # 按实际环境填写数据库与 Redis 连接
uvicorn app.main:app --reload
```

- 接口地址：http://localhost:8000
- 接口文档：http://localhost:8000/docs

### 2. 启动前端

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

- 访问地址：http://localhost:5173

## 说明

- 数据采集、曲库导入、行为数据模拟与推荐效果评估脚本位于 `backend/app/scripts/`。
- 运行前需先准备 PostgreSQL 数据库与 Redis 服务，并在 `backend/.env` 中配置连接信息。
