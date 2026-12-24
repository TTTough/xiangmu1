# 历史版本归档证据（v0.1—v0.11）

> 归档日期：2026-12-24。`archive/versions/` 保存 v0.1—v0.11 历史版本快照，每个版本独立提交并打同名 tag；`src/` 为 v1.0 最终版源码（未修改）。归档内容排除 `data/`、`__pycache__/`、`.pytest_cache/`、`*.pyc`、`*.zip`，历史版本代码原样保留，未作任何修改。

| 版本 | 日期 | 主题 | 端口 | 测试数 | 归档路径 | 对应 tag |
|---|---|---|---|---|---|---|
| v0.1 | 2026-10-29 | Sprint 1：登录 + 座位查询 + 预约主链路 + 开始前取消 | 5001 | 14 passed | `archive/versions/v0.1/` | `v0.1` |
| v0.2 | 2026-10-29 | Sprint 2：签到/签退、自动违约与申诉、黑名单与信用状态 | 5002 | 32 passed | `archive/versions/v0.2/` | `v0.2` |
| v0.3 | 2026-10-29 | Sprint 3：资源维护、实时座位、V3 手动违约与座位历史 | 5003 | 42 passed | `archive/versions/v0.3/` | `v0.3` |
| v0.4 | 2026-10-29 | Sprint 4：记录查询分页与数据隔离 + 审计日志 | 5004 | 51 passed | `archive/versions/v0.4/` | `v0.4` |
| v0.5 | 2026-10-29 | Sprint 5：评价与投诉 | 5005 | 61 passed | `archive/versions/v0.5/` | `v0.5` |
| v0.6 | 2026-10-29 | Sprint 6：数据分析 + 通知中心 | 5006 | 70 passed | `archive/versions/v0.6/` | `v0.6` |
| v0.7 | 2026-10-29 | Sprint 7：参数配置 + 全量回归（68/68 AC） | 5007 | 74 passed | `archive/versions/v0.7/` | `v0.7` |
| v0.8 | 2026-11-12 | 架构基线对齐：sysadmin 权限、P-15 范围、参数生效点、Q-33/34/35 验证 | 5008 | 83 passed | `archive/versions/v0.8/` | `v0.8` |
| v0.9 | 2026-11-12 | S9 范围回扩：参数补种、投诉关闭路径、黑名单直接加入/延期、管理员代创建 | 5009 | 99 passed | `archive/versions/v0.9/` | `v0.9` |
| v0.10 | 2026-11-12 | S10 治理扩展：用户信息、授权维护、阈值提醒、CSV 统计导出 | 5010 | 117 passed | `archive/versions/v0.10/` | `v0.10` |
| v0.11 | 2026-11-12 | S11 预约修改：允许跨自习室、最多一次 | 5011 | 128 passed | `archive/versions/v0.11/` | `v0.11` |

## 说明

- 测试数为各版本 `VERSION.md` 记录值（`python -m pytest -q`）。
- v1.0 最终版仍在 `src/`（端口 5012，128 passed），tag `v1.0` 指向原最终提交，未被本次归档改动。
- 归档提交日期为实际执行日期 2026-12-24；版本原始日期已写入提交说明与 tag 说明。
- 2026-12-24 本地验收：`src/`（v1.0）`python -m pytest -q` → 128 passed；历史版本抽查 `archive/versions/v0.1` → 14 passed、`archive/versions/v0.8` → 83 passed、`archive/versions/v0.11` → 128 passed。测试生成的缓存已在提交前清理。
