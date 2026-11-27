# 铎间钟乐·排练前钟琴音高预报

将逐钟音高记录转换为未来三次测量的漂移预测和排练前复调单。

## 业务背景

铎间钟乐室，6 人，包括维护员、排练员和调音负责人。

排练日用同一频率计每 30 分钟测一轮。维护员抄录频率和标准音高，人工挑选下次需复调的钟。

- 不同音名的 Hz 偏移无法直接比较。
- 只凭最后一次读数容易漏掉仍在持续漂移的钟。
- 手工回看不同提前量时易把未来数据混入校准。

- 上游输入为频率计每次测得的基频、标称频率、钟号及本地测试时刻。
- 下游交付为调音负责人按可疑钟最早预计越线时刻安排复测和复调，排练员确认音准后排练。

## 算法与数据口径

**阻尼 Holt 趋势预测与多步滚动回测**

将实测与标称基频转换成有符号音分 1200·log2(实测÷标称)。每钟独立初始化并更新水平与趋势，预测水平加上阻尼趋势累加。每 30 分钟一个时隙，未来三步预测分别使用 Φ、Φ+Φ²、Φ+Φ²+Φ³。仅前段滚动选择参数，末段逐时滚动回测并与末值持平比较。运行参数为绝对音分警戒线，预计越线时先安排复测。每钟至少 28 条连续记录且标称频率固定。

种子文件名为 `铎间_11月25日排练钟琴测音.csv`。CSV 按下表顺序提供字段，最多 5,000 行。样本编号在同一数据版本内唯一。服务用规范化行内容的 SHA-256 对导入去重并保留实际计算所用的输入版本。

| 列 | 用途 | 类型 | 范围或选项 |
|---|---|---|---|
| `sample_id` | 采样编号 | text | 见业务口径 |
| `bell` | 钟号 | text | 见业务口径 |
| `measured_at` | 本地校音时刻（YYYY-MM-DDTHH:MM） | text | 见业务口径 |
| `reference_hz` | 标称基频（Hz） | number | 25 至 3000 |
| `observed_hz` | 实际基频（Hz） | number | 20 至 3500 |

计算参数为 **越线阈值（音分）**，取值 4 至 20，默认 10。在 `POST /api/runs` 的 JSON 中使用 `parameter` 字段传入。

## 一次当班交接

1. 11:31 导入铎间_11月25日排练钟琴测音.csv，共 3 组各 32 条频率测量。
2. 11:35 核对 DJ-C4 的标称 261.626 Hz，以及当天 11:30 最后一次采样。
3. 11:37 创建绝对偏差阈值 10 音分的预报。
4. 11:40 比较各钟的留出多步 MAE 与末值基准。
5. 11:42 DJ-C4 在 12:30 预计越线，DJ-G4 保持常规巡查。
6. 11:45 交接端下载已签发的复调记录。
7. 12:25 调音员用频率计复测所列钟具并记录实际调音。

## 快速启动

在本项目根目录执行。复制示例环境前先检查是否已有 `.env`。示例中的连接口令供本机演示，部署时为每个项目设置独立的 JWT 密钥和数据库口令。

```sh
test -e .env || cp .env.example .env
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
curl -fsS http://127.0.0.1:19456/healthz
```

API 使用 `http://127.0.0.1:19456`，接口定义为 `/openapi.json`。数据库端口为 `127.0.0.1:17956`。Nginx 网关、FastAPI、Python worker、PostgreSQL 16 和 Redis 组成完整服务。数据库、队列缓存和 CSV 文件使用各自的命名卷。

| 演示账号 | 权限 |
|---|---|
| `analyst@demo.local` | 读取，导入 CSV，提交计算 |
| `reviewer@demo.local` | 读取，签发或暂缓交接 |
| `viewer@demo.local` | 只读，下载结果和已签发的交接单 |

演示账号共用密码 `Yangfan-demo-2026`。关闭自动初始化可设 `SEED_DEMO=false`，也可以执行上述 seed 命令手动初始化。已有数据和账号保留原有内容。

## API 流程

| 操作 | 接口 | 要点 |
|---|---|---|
| 获取 JWT | `POST /api/auth/login` | JSON 包含 `email` 和 `password`。后续请求传 `Authorization: Bearer <token>` |
| 查看数据 | `GET /api/datasets` | 返回数据版本与校验和。附加 `/{dataset_id}/csv` 下载有效 CSV 样板 |
| 导入数据 | `POST /api/datasets` | JSON 包含 `name` 与完整 CSV 字符串 `csv` |
| 创建计算 | `POST /api/runs` | JSON 包含 `dataset_id`、`label`、`parameter`，返回计算 ID |
| 取结果 | `GET /api/runs/{run_id}` | 等待 `succeeded` 或 `failed`，完成后附加 `/csv` 下载结果 |
| 查业务交接建议 | `GET /api/domain/retuning/{run_id}` | 返回项目专用的工位、样本或处置摘要 |
| 签审 | `POST /api/runs/{run_id}/review` | JSON 包含 `decision`、`samples`、`note` |
| 下载交接单 | `GET /api/runs/{run_id}/handoff.csv` | 签发后可下载，包含选中样本与交接记录 |
| 查审计 | `GET /api/audit` | 最近 100 条业务变更 |

可用 Python 标准库解析登录返回的 JWT：

```sh
API=http://127.0.0.1:19456
TOKEN=$(curl -fsS "$API/api/auth/login" -H 'Content-Type: application/json' \
  -d '{"email":"analyst@demo.local","password":"Yangfan-demo-2026"}' \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["token"])')
curl -fsS "$API/api/datasets" -H "Authorization: Bearer $TOKEN"
```

## 开发与运行

- `backend/src/business` 实现本项目的输入、算法和业务交接，主要模块为 `algorithm.py`, `backtest.py`, `demo.py`, `observations.py`, `profile.py`, `retuning.py`, `routes.py`, `smoothing.py`。
- `backend/src/routes`、`controllers`、`services` 处理 HTTP、数据版本、异步执行、签审、导出和审计。
- `backend/src/models`、`schemas` 定义持久化和接口数据。角色 `analyst/reviewer/viewer`、任务状态 `queued/running/succeeded/failed`、决定 `approve/hold` 定义在 `backend/src/constants/workflow.py`，被路由、worker、请求模型和数据模型使用。
- `backend/migrations/bootstrap.py` 初始化数据库表。修改代码后可执行 `docker compose up -d --build --wait` 重新装载。
- 本地开发可以先用 Compose 单独启动 `db` 和 `redis`，再在 `backend` 中按 `requirements.txt` 安装 Python 3.11 依赖。通过 `DATABASE_URL`、`REDIS_URL`、`JWT_SECRET`、`JWT_ISSUER` 和可写的 `ARTIFACTS_DIR` 配置进程，运行 `uvicorn src.main:app --port 8000` 与 `python -m src.worker`。开发机的 Redis 可使用本地实例或为容器配置临时回环端口。
- `docker compose down` 停止本项目服务并保留数据卷。需要清空模拟数据时手动执行 `docker compose down -v --remove-orphans`。
- 业务示例均为模拟数据。模型输出供交接与现场复核。项目授权沿用工作区及交付方约定。

[验收记录](../../test-artifacts/yangfan-17-carillon-pitch/TESTING.md)
