# OneKey 电商素材+运营自动化平台

AI 驱动的电商营销素材自动生成与多平台发布系统。输入一张产品图 + 卖点文案，自动产出全套营销素材并一键发布到各平台。

## ✨ 功能

### 素材生成（Batch 1 ✅）
- 🎬 **产品视频** — AI 生成短视频（9:16/16:9）
- 🖼️ **白底主图** — 800×800 纯白底商品主图
- 📄 **详情页** — 750px 宽详情页分段长图
- 📕 **小红书图文** — 3:4 竖版种草图文（3-6 张）
- 📱 **朋友圈海报** — 9:16 营销海报

### 平台发布（Batch 2 ✅）
- ✅ **抖音** — 视频 + 图文（RPA）
- ✅ **小红书** — 图文笔记 + 视频（RPA）
- ✅ **微信视频号** — 视频（RPA）
- ✅ **淘宝** — 内容中心视频（RPA）

### 技术栈
- **后端**：FastAPI + SQLAlchemy + SQLite
- **AI 模型**：火山引擎 Ark（Doubao LLM + Seedream 文生图 + Seedance 文生视频）
- **前端**：React 18 + TypeScript + Tailwind CSS + Vite
- **RPA**：Playwright / patchright（基于 [social-auto-upload](https://github.com/dreammis/social-auto-upload)）
- **CLI**：Typer + Rich

## 🚀 快速开始

```bash
# 1. 克隆项目
git clone https://github.com/xiaochuan886/ai-onekey-dianshang.git
cd ai-onekey-dianshang

# 2. 创建虚拟环境并安装依赖
python -m venv .venv
source .venv/bin/activate
pip install fastapi uvicorn sqlalchemy pydantic pydantic-settings openai httpx pillow python-dotenv playwright patchright loguru attrs segno opencv-python-headless qrcode
playwright install chromium
patchright install chromium

# 3. 配置环境变量
cp backend/.env.example backend/.env
# 编辑 .env 填入火山引擎 ARK_API_KEY

# 4. 初始化数据库
cd backend && python -c "from app.db import init_db; init_db()" && cd ..

# 5. 启动全部服务
./dev.sh
```

访问 http://localhost:3000 开始使用。

## 📁 项目结构

```
├── backend/              # FastAPI 后端
│   ├── app/
│   │   ├── api/          # API 路由（campaigns/tasks/files/accounts）
│   │   ├── pipeline/     # 素材生成 pipeline（注册表驱动）
│   │   ├── services/     # AI 服务（LLM/文生图/文生视频/发布）
│   │   ├── models.py     # 数据模型（Campaign/Task/Asset/PublishRecord）
│   │   └── worker/       # 后台 Worker
│   └── .env.example      # 环境变量模板
├── frontend/             # React 前端
│   └── src/
│       ├── App.tsx       # 主界面（Campaign/Task 两层 UI）
│       └── api.ts        # API 客户端
├── uploader/             # 平台发布
│   ├── taobao.py         # 淘宝内容中心发布
│   └── social-auto-upload/  # 多平台 RPA（vendor 自 social-auto-upload）
├── cli/                  # 命令行工具
├── dev.sh                # 开发启动脚本
└── run.sh                # 生产启动脚本
```

## 📝 License

MIT
