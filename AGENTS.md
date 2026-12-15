# Monet 开发约定

Monet 是可执行剧情和人物设定的权威来源。与 Momo 一起开发时，查阅主仓的 `docs/development.md` 和 `docs/storyline/README.md`，对照相关分幕、底卡与决定这些规则的提交。

- 剧情节点、玩家选择、前置条件、秘密、状态变更和结局规则放在 `monet/catalog/momo/` 与 `monet/runtime.py`。改动同时覆盖合法、禁止、沉默或中断等相关路径。
- `cast.py` 登记人物底卡，`actors.py` 按幕给出人物可用信息，`cards/` 保存场景和共享文本。共享前缀不提前透露后幕事实。通过 `monet/agent_protocol.py` 向 Mogents 提供合约。
- 引用 Motions 已登记的动作 ID。动作实现归 Motions，界面与播放归 Momo，模型调用和语言识别归 Mogents。
- 直接替换旧定义，删除失效分支和重复文本。不维护兼容别名，不手改或提交生成的剧情包。
- 在本仓运行 `python3 -m monet check`、`python3 -m pytest -q`。合约变化还要在 Mogents 和 Momo 验证实际消费结果。
