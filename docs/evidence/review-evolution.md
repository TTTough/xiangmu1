# v1.0 后的代码审查与演化

2026-12-24 从 [24825fe](https://github.com/TTTough/xiangmu1/commit/24825fe593e1d40d1ab16fd55ba819d286ae2420) 开始。需求沿用 [SRS V1.7](../requirements/SRS-V1.7.md)，保留原 70 条 AC、历史归档与 v1.0 标签。本次按问题逐轮提交，编号仅用于跟踪变更。

## 审查起点

原版在独立副本的 `src/` 下运行 `python -m pytest -q`，128 项通过，用时 178.76 秒。下表标注的是**修复前**的代码位置。优先级高表示可能影响数据、登录状态或预约唯一性，中表示输入处理或信息一致性问题。

| 轮次 | 优先级 | 原版证据 | 对用户的影响 |
|---|---|---|---|
| E1 启动 | 高 | [模块顶层调用工厂](https://github.com/TTTough/xiangmu1/blob/24825fe/src/app.py#L6025) | 只收集测试也会打开、建表或补种默认演示库 |
| E2 登录 | 高 | [固定的默认签名密钥](https://github.com/TTTough/xiangmu1/blob/24825fe/src/config.py#L17)、[登录返回旧记录](https://github.com/TTTough/xiangmu1/blob/24825fe/src/app.py#L484-L506) | 不同默认实例沿用同一密钥，成功登录仍可能显示此前失败次数，登录页锁定提示写死 |
| E3 会话 | 高 | [超时与活动时间](https://github.com/TTTough/xiangmu1/blob/24825fe/src/app.py#L248-L265)、[自动刷新](https://github.com/TTTough/xiangmu1/blob/24825fe/src/templates/analytics.html) | 到达空闲阈值时仍能续期，挂着统计页面也会持续刷新登录状态 |
| E4 预约 | 高 | [日期解析](https://github.com/TTTough/xiangmu1/blob/24825fe/src/app.py#L96-L97)、[冲突查询](https://github.com/TTTough/xiangmu1/blob/24825fe/src/app.py#L828-L837) | 同一天若以两种文本保存，查询和冲突判定会把它们视为不同日期 |
| E5 请求 | 中 | [输入辅助函数](https://github.com/TTTough/xiangmu1/blob/24825fe/src/app.py#L671-L680) | 非对象 JSON 可能触发内部异常，纯空格可能被当成有效原因 |
| E6 参数 | 高 | [类型转换与范围校验](https://github.com/TTTough/xiangmu1/blob/24825fe/src/app.py#L3816-L3848) | 小数被截断，非有限数值和相互矛盾的预约时长可能被保存 |

## 验证记录

### E1 · 隔离模块导入与默认数据库初始化

旧版仅导入模块就在临时目录生成了数据库。现在由 `python app.py` 或显式调用 `create_app()` 建库。`test_startup.py` 用独立解释器验证导入无写入，同时运行了原有旧库补种测试，共 2 项通过。

### E2 · 修正登录回显、锁定提示和默认会话密钥

原版 3 个新增用例均失败。一次输错后再成功登录，原响应显示 1 次失败，数据库已清零。现用事务内更新后的用户记录构造响应，审计仍保留原值。登录页和失败页实时读取 P-20、P-21。不同默认实例不再共用固定密钥。新旧登录测试共 7 项通过。

### E3 · 按空闲阈值结束会话并区分人工操作与自动刷新

原版 6 个新增用例失败。改为装载用户前核对 P-17，达到阈值或缺少有效活动时间即清除会话。统计轮询不续时，不重新签发旧 Cookie。失效后停止轮询，清除页面中的账号与统计信息，提供重新登录入口。手动查询会续时。原认证、数据分析及新增用例共 16 项通过。

#### E3 扩大回归

原审计用例从 08:30 直接跳到 09:00，假设刚好 30 分钟仍可操作。按 SRS 用例 UC-01 第 4 步，保留原签退及审计断言，补充过期时返回 401、预约仍处于使用中、重新登录成功三项检查。单独复测通过。
