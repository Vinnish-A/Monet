# Monet 开发约定

Monet 是剧情引擎：它读入一份 JSON 剧本，检查剧本本身有没有漏洞，并在游戏进行时推进剧情、给出人物此刻能用的信息、记录和重放存档。接入方式写在 [docs/engine.md](docs/engine.md)。和 Momo 一起开发时，剧情以主仓的 `docs/storyline/` 为准，先读 `docs/development.md` 和 `docs/storyline/README.md`，再对照相关的分幕文档和人物底卡。

- 剧本是一个目录，由 `script.json` 和各幕的 `act-*.json` 组成，格式由 `monet/schema.py` 严格校验。《寞寞》的剧情登记在 `scripts/momo/`，`tests/` 下另有合成夹具。登记剧情时，要把每个节点的各条路径都覆盖到，包括合法的、被禁止的、沉默的和中断的。
- 引擎代码按职责分在 `monet/` 下：`runtime.py` 负责推进，`session.py` 负责会话和存档，`context.py` 给出人物当时能用的信息，`checker.py` 和 `summary.py` 负责穷举检查和幕间结果单，`validate.py` 做静态校验，`export.py` 导出设计图，`cli.py` 是命令行入口。人物卡里可以提示的内容和不能说的内容分开写，不能提前透露后面几幕的事实。
- 动作只引用 Motions 已经登记的动作 ID。动作的实现归 Motions，界面和播放归 Momo，模型调用和语言识别归 Mogents。
- 改定义时直接替换旧定义，同时删除失效的分支和重复的文本，不维护兼容别名。生成出来的剧情包既不要手改，也不要提交。
- 在本仓库运行 `python3 -m monet check`、`python3 -m monet check tests/summary` 和 `python3 -m pytest -q`。接入合约有变化时，还要到 Mogents 和 Momo 里验证它们实际用到的结果。
