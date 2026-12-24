# VERSION — v0.11

| 项目 | 内容 |
|---|---|
| 版本号 | v0.11 |
| 日期 | 2026-11-12 |
| 对应 SRS 版本 | V1.7（2026-11-12） |
| 主题 | S11 预约修改：允许跨自习室、最多一次 |
| 状态 | 可运行、可演示；AC 70/70 |
| 端口 | 5011 |
| 入口文件 | `app.py` |
| 数据库 | `data\app.db`（本版独立，全新 seed） |
| 启动命令 | `cd "C:\Users\14407\Desktop\作业\软件工程\智慧自习室\system\v0.11"`<br>`python -m pip install -r requirements.txt`<br>`python app.py` |
| pytest | **128 passed**（`python -m pytest -q`） |
| AC 覆盖 | **70 / 70**（新增 AC-04-07/08） |

## 与上一版本差异

- 复制 v0.10 为独立 v0.11 目录；v0.10 未改动，继续使用 5010。
- `reservations` 新增 `modify_count`（默认 0）与 `modified_at`。
- 新增 `PUT /api/reservations/{id}`：仅预约本人、仅待生效且开始前、最多一次；可跨自习室修改日期/时段/区域/座位。
- 修改时重新执行 FR-03 全部校验；失败/冲突原预约与原座位不变；成功预约单号不变，旧座位释放、新座位占用，两室状态重算，审计与通知。
- 学生端“我的预约”增加修改入口与表单页面 `/reservations/{id}/modify`。
- 新增 AC-04-07/08；新增 `tests/test_sprint11_modify.py`（11 条），继承 117 条，共 **128 passed**。
- 不实现管理员代改、开始后修改、多次修改。

## 本版新增接口

| 方法 | 路径 | 角色 | 说明 |
|---|---|---|---|
| PUT | `/api/reservations/{id}` | 学生本人 | 修改待生效预约，跨自习室，最多一次 |
| GET | `/reservations/{id}/modify` | 学生本人 | 修改表单页面 |

## 本版验证

- 跨室修改：预约单号不变；旧座位空闲、新座位已预约；`modify_count=1`；审计含前后 room/zone/seat/date/from/to；学生收到通知。
- 同室修改、目标冲突、目标自习室关闭、座位停用、超次、已开始、非法时长/提前天数：按预期 400/409，原预约/座位不变。
- 其他学生修改返回 403。
- 并发修改与新建抢同一目标座位：仅 1 条成功，另 1 条 409 `SEAT_TIME_CONFLICT`。
- 全量：`python -m pytest -q` → **128 passed**。

## 未完成 / 已知限制

- 管理员代改、开始后修改、多次修改不实现。
- 外部通知、压测、恢复演练不实现。
- 维护扫描手动入口仍仅自习室管理员。

## 验证命令

```powershell
cd "C:\Users\14407\Desktop\作业\软件工程\智慧自习室\system\v0.11"
python -m pytest -q
# 128 passed
python app.py
# http://127.0.0.1:5011
```

改动清单见 `docs/changes-v0.11.md`；接口见 `docs/api.md`；AC 映射见 `docs/AC-mapping.md`。
