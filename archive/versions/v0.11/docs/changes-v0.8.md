# v0.8 改动清单

| 项目 | 内容 |
|---|---|
| 版本 | v0.8 |
| 日期 | 2026-11-12 |
| 基线 | v0.7（保留可运行，端口 5007） |
| SRS | V1.4（2026-11-12） |
| 主题 | 架构基线对齐（TASK-BASE-01—04） |
| 端口 | 5008 |
| 数据库 | `data\app.db`（本版独立，复制时排除） |
| 测试结果 | **83 passed；AC 覆盖 68 / 68（不变）** |

## 1. 范围

- 只做架构基线对齐，不新增业务功能，不实现 v0.9 Backlog，不改 SRS。
- v0.7 目录未改动；v0.8 使用独立端口 5008、独立数据库。
- 复制时排除 `data/app.db`、`__pycache__`、`.pytest_cache`。

## 2. TASK-BASE-01：sysadmin 权限矩阵对齐

按 SRS 权限矩阵逐项放开，不对 `/api/admin/*` 整体放开。

允许：
- 资源维护（矩阵第 15、16 行）：新增/管理自习室、区域、座位，停用/恢复座位。
- 实时座位与历史（第 17、19 行）：实时视图、座位历史。
- 投诉与申诉（第 20、30 行）：受理、反馈、申诉复核。
- 黑名单（第 21 行）：查询、提前解除。
- 评价（第 27 行）：隐藏评价。
- 参数（第 24 行）、审计（第 25 行）、分析（第 22 行）。

禁止：
- 手动违约（第 18 行）：`POST /api/admin/seats/{id}/manual-violation` 对 sysadmin 返回 403。
- 提前释放/管理员取消（第 29 行）：`POST /api/admin/reservations/{id}/release` 对 sysadmin 返回 403。
- 直接改写座位状态（第 31 行）仍对所有角色 403。

数据范围：
- `admin_room_ids`、`get_admin_rooms`、`require_room_access` 对 sysadmin 覆盖全部自习室。
- sysadmin 新增自习室不写入 `admin_room_assignments`，避免无意义的授权记录。

界面：
- sysadmin 导航增加资源维护、实时座位、申诉复核、黑名单、评价管理、投诉处理、记录查询。
- 实时座位页对 sysadmin 隐藏“V3 手动违约登记”和“提前释放当前预约”，保留座位历史入口。
- `/admin`、`/admin/maintenance`、`/api/admin/scan` 仍仅自习室管理员；矩阵未列 sysadmin 的扫描权限。

## 3. TASK-BASE-02：P-15 范围 10—60 秒

- `config.py`：`RULE_PARAM_RANGES["P-15"]` 从 `(10, 300)` 改为 `(10, 60)`。
- seed 写入 `min_value=10`、`max_value=60`，参数页范围文本为“10—60 秒”。
- 与 NFR-03“延迟不超过 1 分钟”一致；61 秒保存返回 400 `PARAM_OUT_OF_RANGE`。

## 4. TASK-BASE-03：参数生效点标注

- `config.py` 新增 `PARAM_EFFECT_POINTS`，只列已接入运行时判定的参数。
- `list_rule_params` 返回 `effect_status`（已接入/未接入）与 `effect_point`。
- 参数页新增“生效点”列；未接入参数显示“未接入”，不宣称即时生效。
- 当前 15 项已接入：P-01—P-09、P-13—P-15、P-17、P-20、P-21。
- 当前 13 项未接入：P-10、P-11、P-12、P-16、P-18、P-19、P-22—P-28。
- AC-13-01 的测试与文档只对已接入参数宣称生效。

## 5. TASK-BASE-04：Q-33/34/35 行为核对

结论：代码已符合基线，只补测试与文档，未改业务逻辑。

- Q-33：`create_reservation` 只以“停用/不可约”和时段冲突判定，不因 `seat.status=已预约` 阻止其他时段预约；座位状态仅展示。
- Q-34：`run_maintenance_scan` 在签到窗口起点（`start - checkin_early_minutes`）将待生效推进为待签到；窗口内签到可直接推进。
- Q-35：V1 生成后预约单转为“已违约”，V2 只扫描“使用中”，同一预约单不会生成 V1+V2 双记录。

## 6. 测试

新增 `tests/test_sprint8_baseline.py`，9 条：
1. sysadmin 权限矩阵与禁止项。
2. sysadmin 受理投诉、解除黑名单。
3. sysadmin 审核申诉。
4. P-15 范围与页面同步。
5. 28 项参数生效点标注。
6. Q-33 座位状态仅展示。
7. Q-34 签到窗口起点推进。
8. Q-35 单条违约。
9. v0.8 独立端口与数据库。

运行结果：**83 passed**（v0.7 的 74 条 + v0.8 新增 9 条），AC 仍为 68/68。

## 7. 未做

- 未实现 v0.9 Backlog：管理员代创建、预约修改、用户信息管理、黑名单直接加入/延期、投诉不成立/确认关闭、接近阈值提醒、授权维护界面、强制回避、服务端幂等、服务端单会话、投诉超期提醒、统计导出等。
- 未改 SRS；v0.8 对应 SRS V1.4。
- 未改 v0.7 目录与数据库。
- 未做压测、恢复演练、真实 SSO。

## 8. 文件清单

- `app.py`：sysadmin 授权、对象范围、参数生效点返回。
- `config.py`：端口 5008、P-15 范围、`PARAM_EFFECT_POINTS`。
- `templates/base.html`、`admin_realtime.html`、`parameter_config.html`、`sysadmin_home.html`。
- `tests/test_sprint8_baseline.py`。
- `VERSION.md`、`docs/changes-v0.8.md`、`docs/AC-mapping.md`、`docs/run.md`、`docs/environment.md`。
- `system/README.md`、`system/versions.md`、`system/启动系统.bat`。
