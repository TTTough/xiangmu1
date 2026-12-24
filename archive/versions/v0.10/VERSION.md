# VERSION — v0.10

| 项目 | 内容 |
|---|---|
| 版本号 | v0.10 |
| 日期 | 2026-11-12 |
| 对应 SRS 版本 | V1.6（2026-11-12） |
| 主题 | S10 治理扩展：用户信息、授权维护、阈值提醒、CSV 统计导出 |
| 状态 | 可运行、可演示；AC 68/68 不变 |
| 端口 | 5010 |
| 入口文件 | `app.py` |
| 数据库 | `data\app.db`（本版独立，全新 seed） |
| 启动命令 | `cd "C:\Users\14407\Desktop\作业\软件工程\智慧自习室\system\v0.10"`<br>`python -m pip install -r requirements.txt`<br>`python app.py` |
| pytest | **117 passed**（`python -m pytest -q`） |
| AC 覆盖 | **68 / 68**（不新增、不改编号） |

## 与上一版本差异

- 复制 v0.9 为独立 v0.10 目录；v0.9 未改动，继续使用 5009。
- TASK-S10-01：学生可改本人联系方式；系统管理员可查询用户（联系方式脱敏）；学号/姓名不可改；写审计。
- TASK-S10-02：系统管理员可授予/撤销“管理员—自习室”授权；管理员资源、投诉、实时、历史接口按授权范围过滤；写审计。
- TASK-S10-03：有效违约达到 `threshold-1` 时发送一次“接近黑名单阈值”通知；扫描去重。
- TASK-S10-04：`GET /api/analytics/export` 导出 CSV；按日期/自习室筛选；只含统计值；admin/sysadmin/logistics 可用，学生 403；写审计。
- 新增 `tests/test_sprint10_governance.py`（18 条），继承 v0.9 的 99 条，共 **117 passed**。
- 不实现：预约修改、外部通知、压测/恢复。

## 本版新增接口

| 方法 | 路径 | 角色 | 说明 |
|---|---|---|---|
| PUT | `/api/me/contact` | 已登录 | 修改本人联系方式 |
| GET | `/api/system/users` | 系统管理员 | 查询用户（联系方式脱敏） |
| GET | `/api/system/admin-room-assignments` | 系统管理员 | 授权列表 |
| POST | `/api/system/admin-room-assignments` | 系统管理员 | 授予授权 |
| POST | `/api/system/admin-room-assignments/revoke` | 系统管理员 | 撤销授权 |
| GET | `/api/analytics/export` | 管理员/系统管理员/后勤 | 导出统计 CSV |

## 本版验证

- 用户信息：改联系方式成功；学号修改 400；admin/学生查用户 403；sysadmin 查询联系方式脱敏。
- 授权：授予后资源可见；撤权后实时 403；跨室 403；审计记录存在。
- 阈值提醒：阈值 2、两条 V1 时发送 1 次“接近黑名单阈值”，入黑后重复扫描不重复发送。
- 导出：admin/sysadmin/logistics 200，学生 403；CSV 无姓名/学号/联系方式；写审计。
- 全量：`python -m pytest -q` → **117 passed**。

## 未完成 / 已知限制

- 预约修改、外部通知、用户授权界面以外的扩展不在本期。
- 压测、恢复演练、真实 SSO 维持演示口径。
- 维护扫描手动入口仍仅自习室管理员。

## 验证命令

```powershell
cd "C:\Users\14407\Desktop\作业\软件工程\智慧自习室\system\v0.10"
python -m pytest -q
# 117 passed
python app.py
# http://127.0.0.1:5010
```

改动清单见 `docs/changes-v0.10.md`；接口见 `docs/api.md`；AC 映射见 `docs/AC-mapping.md`。
