# v1.0 后的代码审查与演化

2026-12-24 从 [24825fe](https://github.com/TTTough/xiangmu1/commit/24825fe593e1d40d1ab16fd55ba819d286ae2420) 开始。需求沿用 [SRS V1.7](../requirements/SRS-V1.7.md)，保留原 70 条 AC、历史归档与 v1.0 标签。本次按问题逐轮提交，编号仅用于跟踪变更。

## 结果摘要

最影响预约正确性的问题是同一天存在不同日期写法。例如，两名学生分别用 `2027-1-2` 和 `2027-01-02` 同时预约同座同时段，旧版返回两次 201。修复后，一个请求返回 201，另一个返回 409，临时库里只有一条预约。

| 运行对象 | 测试范围 | 通过 | 失败 | 耗时 |
|---|---|---:|---:|---:|
| 24825fe | 原有测试 | 128 | 0 | 178.76 秒 |
| 24825fe 的独立副本 | 8 个新增文件 | 2 | 34 | 37.47 秒 |
| 2591c6e | 主线全部测试 | 164 | 0 | 270.50 秒 |

8 个新增文件经逐一校验，前后内容相同。原版 34 个失败用例包含同一问题的多组输入，不能据此认定有 34 个独立缺陷。原有审计测试保留成功断言并增加到期后的重登步骤，详见 E3。

## 从问题定位到代码提交

[审查计划](../plans/分阶段实现与测试计划.md)和[任务卡](../tasks/任务卡.md)记录了两次范围登记，对应 [dfde89e](https://github.com/TTTough/xiangmu1/commit/dfde89e131616e50d2cf8e44abb03b9657187b01) 和 [6ef58c7](https://github.com/TTTough/xiangmu1/commit/6ef58c7075034d58f16846433e8f7d15b6744017)。下表的提交链接打开各轮差异，测试文件链接打开相应的回归场景。

| 轮次 | 核心检查 | 代码提交 | 新增测试文件 | 用例数 |
|---|---|---|---|---:|
| E1 | 导入不碰演示库 | [b58d041](https://github.com/TTTough/xiangmu1/commit/b58d041180ecefb811756a8bfed9cabe6cffaf5c) | [test_startup.py](../../tests/test_startup.py) | 1 |
| E2 | 正确登录清零与密钥配置 | [3bf10eb](https://github.com/TTTough/xiangmu1/commit/3bf10ebbacb5bdf4c4878be3e1123b224af961f4) | [test_login_state.py](../../tests/test_login_state.py) | 3 |
| E3 | 会话到期与自动刷新 | [61ebe68](https://github.com/TTTough/xiangmu1/commit/61ebe681632a7be51d54d96dbfbd49cefc4f4647)、[e11c908](https://github.com/TTTough/xiangmu1/commit/e11c90883109f36a29e7d1fa0ca424ff4e111eae) | [test_session_idle.py](../../tests/test_session_idle.py) | 6 |
| E4 | 日期和并发预约 | [5bef27d](https://github.com/TTTough/xiangmu1/commit/5bef27d723127b25b91b61fe92f6c04d49e80c73) | [test_booking_dates.py](../../tests/test_booking_dates.py) | 3 |
| E5 | 空白原因与请求类型 | [7c6dd1c](https://github.com/TTTough/xiangmu1/commit/7c6dd1cfac8f2ac1dbf9d3ffdfe11680f3f94708) | [test_request_fields.py](../../tests/test_request_fields.py) | 11 |
| E6 | 规则类型与上下限 | [082309a](https://github.com/TTTough/xiangmu1/commit/082309adbd2b6b336712b9f1e3ba78ad64ec680c) | [test_rule_consistency.py](../../tests/test_rule_consistency.py) | 9 |
| E7 | 房间关闭及空档筛选 | [d557329](https://github.com/TTTough/xiangmu1/commit/d557329660338ae11d8755ca8ee9ee2ff8291e05) | [test_room_availability.py](../../tests/test_room_availability.py) | 2 |
| E8 | 统计定时器 | [2591c6e](https://github.com/TTTough/xiangmu1/commit/2591c6ecf8296c378f81094f72108888c329f5e9) | [test_refresh_setting.py](../../tests/test_refresh_setting.py) | 1 |

用本地 Git 查看过程时，在仓库根目录运行以下命令。

```powershell
git log --reverse --oneline 24825fe..2591c6e
git show 5bef27d -- src/app.py tests/test_booking_dates.py
git diff 24825fe 2591c6e -- src tests
```

## 审查起点

原版在独立副本的 `src/` 下运行 `python -m pytest -q`，128 项通过，用时 178.76 秒。下表标注的是**修复前**的代码位置。优先级高表示可能影响数据、登录状态或预约唯一性，中表示输入处理或信息一致性问题。

| 轮次 | 优先级 | 原版证据 | 对用户的影响 |
|---|---|---|---|
| E1 启动 | 高 | [模块顶层调用工厂](https://github.com/TTTough/xiangmu1/blob/24825fe593e1d40d1ab16fd55ba819d286ae2420/src/app.py#L6025) | 只收集测试也会打开、建表或补种默认演示库 |
| E2 登录 | 高 | [固定的默认签名密钥](https://github.com/TTTough/xiangmu1/blob/24825fe593e1d40d1ab16fd55ba819d286ae2420/src/config.py#L17)、[登录返回旧记录](https://github.com/TTTough/xiangmu1/blob/24825fe593e1d40d1ab16fd55ba819d286ae2420/src/app.py#L484-L506) | 不同默认实例沿用同一密钥，成功登录仍可能显示此前失败次数，登录页锁定提示写死 |
| E3 会话 | 高 | [超时与活动时间](https://github.com/TTTough/xiangmu1/blob/24825fe593e1d40d1ab16fd55ba819d286ae2420/src/app.py#L248-L265)、[自动刷新](https://github.com/TTTough/xiangmu1/blob/24825fe593e1d40d1ab16fd55ba819d286ae2420/src/templates/analytics.html) | 到达空闲阈值时仍能续期，挂着统计页面也会持续刷新登录状态 |
| E4 预约 | 高 | [日期解析](https://github.com/TTTough/xiangmu1/blob/24825fe593e1d40d1ab16fd55ba819d286ae2420/src/app.py#L96-L97)、[冲突查询](https://github.com/TTTough/xiangmu1/blob/24825fe593e1d40d1ab16fd55ba819d286ae2420/src/app.py#L828-L837) | 同一天若以两种文本保存，查询和冲突判定会把它们视为不同日期 |
| E5 请求 | 中 | [输入辅助函数](https://github.com/TTTough/xiangmu1/blob/24825fe593e1d40d1ab16fd55ba819d286ae2420/src/app.py#L671-L680) | 非对象 JSON 可能触发内部异常，纯空格可能被当成有效原因 |
| E6 参数 | 高 | [类型转换与范围校验](https://github.com/TTTough/xiangmu1/blob/24825fe593e1d40d1ab16fd55ba819d286ae2420/src/app.py#L3816-L3848) | 小数被截断，非有限数值和相互矛盾的预约时长可能被保存 |
| E7 查座 | 中 | [空档与可用性](https://github.com/TTTough/xiangmu1/blob/24825fe593e1d40d1ab16fd55ba819d286ae2420/src/app.py#L604-L634) | 关闭的自习室仍显示整天空档，查询下一天时又可能漏掉可用座位 |
| E8 统计 | 中 | [初始化和定时器](https://github.com/TTTough/xiangmu1/blob/24825fe593e1d40d1ab16fd55ba819d286ae2420/src/templates/analytics.html#L68-L72) | 设置新间隔后定时器仍每十秒执行，旧请求可能覆盖后来选定的范围 |

## 验证记录

### E1 · 隔离模块导入与默认数据库初始化

旧版仅导入模块就在临时目录生成了数据库。现在由 `python app.py` 或显式调用 `create_app()` 建库。`test_startup.py` 用独立解释器验证导入无写入，同时运行了原有旧库补种测试，共 2 项通过。

### E2 · 修正登录回显、锁定提示和默认会话密钥

原版 3 个新增用例均失败。一次输错后再成功登录，原响应显示 1 次失败，数据库已清零。现用事务内更新后的用户记录构造响应，审计仍保留原值。登录页和失败页实时读取 P-20、P-21。不同默认实例不再共用固定密钥。新旧登录测试共 7 项通过。

### E3 · 按空闲阈值结束会话并区分人工操作与自动刷新

原版 6 个新增用例失败。改为装载用户前核对 P-17，达到阈值或缺少有效活动时间即清除会话。统计轮询不续时，不重新签发旧 Cookie。失效后停止轮询，清除页面中的账号与统计信息，提供重新登录入口。手动查询会续时。原认证、数据分析及新增用例共 16 项通过。

#### E3 扩大回归

原审计用例从 08:30 直接跳到 09:00，假设刚好 30 分钟仍可操作。按 SRS 用例 UC-01 第 4 步，保留原签退及审计断言，补充过期时返回 401、预约仍处于使用中、重新登录成功三项检查。单独复测通过。

### E4 · 统一预约日期并兼容旧库未补零的占座记录

两名学生同时预约同一天同一个座位，原版两个请求都返回 201。修复后两条独立 SQLite 连接得到 201 和 409，库中仅一笔。创建和修改共用事务内冲突检查，兼容旧库短日期，未批量重写历史数据。旧版 3 个新增用例均失败，修复后均通过。扩大回归初测 28 项通过、1 项审计场景失败，修正测试前置步骤后该项通过。

### E5 · 统一校验 JSON 对象与必填文本

非对象 JSON 曾导致内部异常或被当作缺少字段。统一封装解析后，受保护接口先判断会话和角色，再检查请求体。必填文本去除首尾空白后必须有内容，数字标识仍可用整数提交。停用原因缺失或类型错误时，座位和操作日志均不改变。原版 10 项结构与原因测试失败，修复后连同凭据类型、既有用例共 20 项通过。

### E6 · 校验规则参数类型与预约时长上下限

原版 9 个新增用例中 7 项失败，包括两个管理员同时把下限设为 120、上限设为 60 时都成功。现在同一写事务内读取另一端并比较，两连接并发仅一笔变更成功，另一笔返回 400，审计只新增一条成功记录。整数、小数和非有限值分别验证，9 项新增和 4 项既有用例通过。

### E7 · 修正关闭自习室的可约空档并清理过期选座结果

新增两项在旧版失败。关闭后座位仍能查看，但不列出空档，重开后恢复。只查日期时按当天实际空档筛选。选择改变时移除旧预约面板，旧查询返回也不覆盖新结果。成功提示移到面板外，刷新后仍可查看。日期与查座相关 6 项通过。

### E8 · 让统计页刷新定时器跟随 P-14 并忽略过期请求

旧版修改 P-14 为 7 秒后页面仍以 10 秒启动。现在首屏从数据库读取，局部刷新收到新值时更换定时器，默认 10 秒。上次请求未结束时跳过自动轮询，手动筛选优先，较早的响应不覆盖最新结果。分析页、配置与会话测试 13 项通过。

## 如何复核

环境为 Windows、Python 3.13.14、Flask 3.1.2、Werkzeug 3.1.4、SQLite 3.50.4 和 pytest 9.2.0。在仓库根目录进入 `src`，先运行最容易观察结果的两个并发场景，再跑完整回归。

```powershell
cd src
python -m pytest -q ../tests/test_booking_dates.py::test_same_day_concurrent_writes_use_one_date_key ../tests/test_rule_consistency.py::test_concurrent_updates_cannot_invert_limits
python -m pytest -q
```

在**独立副本**复核原版时，从仓库根目录运行下列 PowerShell 命令。只把新增测试复制进旧版，避免旧版初始化逻辑接触现用数据库。

```powershell
$copy = Join-Path ([IO.Path]::GetTempPath()) ("study-review-" + [guid]::NewGuid())
git clone --quiet --no-hardlinks . $copy
if ($LASTEXITCODE -ne 0) { throw '复制失败' }
git -C $copy switch --detach 24825fe
if ($LASTEXITCODE -ne 0) { throw '未找到基线版本' }
$tests = git diff --name-only --diff-filter=A 24825fe 2591c6e -- 'tests/test_*.py'
foreach ($path in $tests) { Copy-Item -LiteralPath $path -Destination (Join-Path $copy $path) }
Push-Location $copy
try { python -m pytest -q --tb=no @tests } finally { Pop-Location }
```

## 额外验证与边界

- 用临时 SQLite 库在本机回环地址启动 HTTP 服务，分别通过表单登录四类演示账号，工作台均为 200。学生和自习室管理员退出后访问 `/api/me` 均为 401。后勤账号在第 29 分钟轮询成功，第 30 分钟返回 401。
- 用 Node.js 24.24.0 执行 Flask 渲染出的页面脚本，以模拟的请求、计时器和页面元素检查 10 秒切为 7 秒、筛选响应乱序、会话过期后清屏并停止轮询、选座重置、防重复点击和预约结果提示。以上是补充检查，不计入 164 项 pytest。
- 浏览器插件缺少运行组件，未执行真实浏览器走查。未执行压力测试、生产容量验证或备份恢复演练。两个 SQLite 连接的功能验证不能证明峰值吞吐能力。
- 本地演示数据库与已有备份前后 SHA-256 一致。保留 v1.0 标签、历史快照、需求原文与材料 A/B。

## 后续审查建议

| 关注点 | 下一步 | 可验证的完成条件 |
|---|---|---|
| 历史日期 | 对已有库做只读核查，单列过去已经重复的记录，先由管理员决定如何处理 | 旧数据处理有确认和回滚记录，已存在的预约不会被静默删除 |
| 业务数字字段 | 复核黑名单天数和评分的整数转换，与规则参数的校验约定对齐 | 非整数不能静默截断，原记录和审计保持一致 |
| 实际浏览器 | 在浏览器检查弱网下切换日期、切换统计范围及超时重登 | 旧结果不会回填，重复点击只产生一次预约，超时可回到登录页 |
| 部署边界 | 当前仍使用本机模拟 SSO 和公开演示账号。联网部署前单独评审身份接入、HTTPS、Cookie 和跨站请求保护 | 具有独立的部署验收证据，演示凭据不进入正式环境 |
