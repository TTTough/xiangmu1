# AI 使用记录

| 日期 | 任务 | AI 做了什么 | 人工改了什么 | 如何验证 |
|---|---|---|---|---|
| 2026-11-12 | 仓库初始化 | 写入 AGENTS.md、README.md 与目录骨架 | 待补 | 检查目录与文件 |
| 2026-11-13 | 导入 v1.0 项目基线 | 按映射导入 v1.0 源码、SRS V1.7、历史材料 A/B、架构/设计/计划/任务/evidence、图模型、原型、附件与脚本；更新附件清单路径与根 README；执行 pytest 与 5012 启动检查 | 人工复核项：PR diff、附件清单 E-01—E-11 路径、README 文档索引、四角色页面走查 | `cd src && python -m pytest -q` → 128 passed；5012 `/login` 200；四角色登录与抽查页面 200；附件/图/原型数量核对 |
| 2026-11-13 | 对齐 AGENTS 与基线索引到 v1.0 | 核对 AGENTS.md 已为 v1.0 规则版（v1.0/5012/SRS V1.7/70 AC/128 passed、v0.11 记为历史）；修正 `docs/architecture/基线索引.md` 过期引用：代码版本改 v1.0、端口 5012、数据路径改 `src/data/app.db` 并注明首次启动自动建库、过程文档版本改 v1.0、版本快照改 v1.0 + 2026-11-13、提交标识留“待回填” | 人工复核项：AGENTS 条目与基线索引表格是否与 v1.0 事实一致；合并后回填真实 commit hash | `cd src && python -m pytest -q` → 128 passed；基线索引 grep 确认无 v0.11 作为当前版本 |
| 2026-12-24 | 归档 v0.1—v0.11 历史版本 | 从 system 复制 11 个版本到 `archive/versions/`，按数值顺序逐个提交并打同名 tag；新增 `docs/evidence/version-iteration.md`，README 增加“历史版本归档”，更新 version-history 说明 | 待人工复核：PR diff 与 tag 列表 | `git tag --list "v0.*"` 11 个、`v1.0` 指向 6dcaf8e；`cd src && python -m pytest -q` → 128 passed；抽查 archive v0.1 14 / v0.8 83 / v0.11 128 passed；归档无 data/缓存/zip |
| 2026-12-24 | 演化审查 | 核对 SRS、架构、实现与原测试，登记 E1—E6 | 用户指定本地仓库并要求合并，技术复核待办 | 干净副本 128 passed，独立导入用例在旧版失败 |
| 2026-12-24 | E1 | 隔离模块导入与默认数据库初始化 | 暂无人工改动记录 | 导入隔离与旧库补种 2 项通过 |
| 2026-12-24 | E2 | 修正登录回显、锁定提示和默认会话密钥 | 暂无人工改动记录 | 新增 3 项与原登录 4 项通过 |
