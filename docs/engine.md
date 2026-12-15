# Monet 引擎与接入合约

本轮只提供 Python 库、命令行工具和合成夹具。服务端持有剧本、会话与状态目录。Mogents 识别意图和事实，Momo 展示并回传执行结果。两端都不写分数。外部适配器尚未接入。

## 从仓库验证

```sh
python3 -m monet check
python3 -m monet design tests/fixture
python3 -m monet jump tests/fixture --node ok | python3 -m monet ring --stdin
echo '[{"op":"choice","name":"next"},{"op":"timeout","elapsed":8}]' | python3 -m monet play | python3 -m monet replay
python3 -m pytest -q
python3 -m pytest -qs tests/test_scale.py
```

`check` 输出 JSON。`states` 是抽象状态数，`unreachable` 是不可达节点，`unreachable_choices` 是不可达的 [节点, 选择]，`endings` 只含实际可达结局。`witnesses` 按节点给出可直接执行的命令数组。合成夹具刻意保留一个不可达节点和一个不可达选择，检查成功也会报告它们。歧义、泄密、缺必需示例、死路、自动循环和不能到达任何结局的闭环会导致非零退出。夹具的 `routes.json` 是独立编写的预设路线，供回归测试使用。

```python
from monet import Session, check, context, jump, load, ring, settlement

script = load("tests/fixture")
report = check(script)                # 发布前完整检查
session = Session(script, seed=42)
session.apply({"op":"choice", "name":"next"})
session.report({"type":"answer", "message_id":"7", "source":"open",
                "origin":"open/7", "confidence":0.92},
               {"channel":"open", "text":"R", "facts":["ready"]})
assert session.stage()["active"] == ("action", "A")
session.apply({"op":"action_settled", "name":"A"})
ctx = context(session, "a", "open")
```

## 剧本数据

一个目录含 `script.json` 和按文件名排序的 `act-*.json`。后者各自是节点 ID 到节点的对象，可一幕一文件或一拍一文件。禁止重复键、跨文件重复节点和未知字段。UTF-8。可用 `monet.schema.Script.model_json_schema()` 取得合并后 schema。严格模型和默认值见 [schema.py](../monet/schema.py)，跨表引用与条件校验见 [validate.py](../monet/validate.py)。最小头文件为 `{"entry":"a"}`，最小幕文件为 `{"a":{"act":"I","ending":true}}`。加载后请把 Script 当作只读对象。

- 头文件仅有一个 `entry`。可选表有 `variables / actors / events / facts / tables / affected`。变量用 `domain` 显式列出整数或字符串，`initial` 必须在域内，`reset:true` 在跨幕时恢复初值。条件 `{"x":[1,2],"y":["a"]}` 表示 x 取 1 或 2 且 y 为 a。空条件恒真。附加读键有 `node`、`returned`、`tier:人物`、`known:事实`、`pact:人物`、`count:事件`。布尔标志用 0 和 1。
- 事实登记 `text`、可选 `at` 和 `when`。到过 at 节点且当前满足 when 才能使用。沿捷径跳过解锁节点不会解锁。玩家已知标记与解锁分开，`known` 只影响标记，不绕过权限。
- 每拍登记 `act`。默认手段为 `method`，目的为 `goals` 事实数组。进入时目的全部成立就记为已知并直接走 `routes`。普通等待中上报也会检查目的。可指定 `wait` 为该拍允许的事件名，或用 `action_settled` 等待整段演出。动作已开始就必须等执行回执。纯路由节点自动通过。结局用 `ending:true`。
- `choices` 按本拍 ID 查找。每项直接指定 `to`，可用 `when` 控制可见性，`set` 写普通变量，`known` 标记事实，`bind` 立约。越级尝试用 `requires` 和 `failure` 成对登记，未满足时只走失败去向。超时 `timeout` 与离场 `leave` 各用 `{"seconds":8,"to":"fail"}`，未配置就拒绝该命令。
- 有序分流写作 `[{"when":{"x":[1]},"to":"a"},{"to":"b"}]`。最后一项省略 when 表示 else。每两组条件至少在一个共同维度上不相交，各组笛卡尔积大小相加后剩下的域由 else 接管。拒绝重叠、缺少 else 和空余集。只按声明域判定，不依赖登记顺序或当前可达性。
- 卡片按 `tier` 和 `when` 匹配。用 `when.node` 限定具体拍。每人每档最多一张同时有效的卡，`knows / may_hint / must_not` 互斥。没有卡时不下发任何事实。禁止项只下发编号。每拍 `required` 为人物到必须有示例的渠道列表，逐可达状态检查。事实引用要显式标注，静态检查不会从自然语言猜测遗漏的引用。

## Mogents

识别前从 `session.stage()["events"]` 取当前可上报类型。每项形如 `{"type":"clip","source":"dm","verify":true}`，verify 为是否需要核对。服务端只转交此列表给识别端。列表已应用作用域、when、离场与危机暂停和问答记录可用性。上报会重新检查，过时或无效的事件按异常处理。

事件的 scope 默认是 `"local"`，由当前拍 events 列表开放。设为 `"global"` 在所有未结局的拍开放，设为幕 ID 数组如 `["I","II"]` 则限定在这些幕，无需逐拍重复。全局和分幕事件也能作为 wait 条件。独立危机事件始终可报。

识别端只接入 `session.report(event, line=None)`。可信服务端关联原始消息和渠道，保留稳定的消息编号。不要把任意命令透传给模型。按 (message_id, type) 去重。同一消息的不同类型按上报顺序各自生效，同一对键重试返回 False。一次消息只需附带一次原话。识别弃答用 None，无附带原话时返回 False。可附带玩家原话，弃答附原话时也会保存聊天。类型、来源、必填字段、当前拍白名单、条件和证据不符时抛 ValueError，状态不变。

```json
{"type":"clip","message_id":"m2","source":"dm","origin":"dm/2","confidence":0.8,"key":"10","content":"X"}
```

`type` 引用事件词表，`source` 为登记的来源类型，`origin` 为原文出处引用，`confidence` 范围 (0,1]。只有 `verify` 事件接受 key 和 content。普通表按键精确核对，指定 `record` 可限制证据项只能取其中一条。时间区间由数据作者展开成键或由可信服务归一到片段键。`verify:"qa"` 只查本路径已显示的回答，问答键指向最近一次同键回答。每条独立问答应使用不同键。消息认证、来源引用解析、必要的语义判别归服务适配层。

`context(session, actor, channel, history_limit=None)` 只接受可发言渠道。人物 channels 为能说话也能看到的渠道，observe 追加只读渠道。用独立渠道 ID 标记每个私聊，在对应人物上声明 private，其他人物不能将它加入 channels 或 observe。下例为上面示例代码的返回结构。

```json
{
  "node":"hub","actor":"a","channel":"open","tier":"base","card":"C",
  "facts":{"public":"P"},"knows":["public"],"may_hint":[],"must_not":["locked"],"known":[],
  "history":[{"channel":"open","text":"R"}],
  "examples":[{"actor":"a","channel":"open","mode":"literal","text":"P","facts":["public"],"intent":"ask","qa":"q1"}],
  "intents":["ask"]
}
```

`known` 只含当前可用事实中玩家已知的部分。must_not 仅含禁说的事实编号。history 按原顺序提供可见原话、渠道和可选说话人，隐藏识别标签和示例下标。先过滤再取最近 history_limit 条，默认全部，0 关闭。换档后沿用历史，读档后从重放恢复的对话前缀重建。意图与对应示例通过 intent 关联。没有匹配时可沉默。调用 `validate_line(ctx, index, text, facts)`，index 为当前上下文示例下标。literal 校验原文与事实集，meaning 校验事实集完全相等，reference 只限制可用事实。语义校验依赖识别方如实给出事实 ID，无法检测未标注的编造。

实际显示后用 `session.apply(None, {"actor":"a","channel":"dm","text":"P?","facts":["public"],"example":0})` 留档。玩家原话省略 actor。自由聊天可省 example，受约束台词必须由调用端带上 example。可核对问答使用 `session.apply({"op":"display","index":0}, line)`，此处 index 是本拍原始 examples 下标，由服务端按 qa 键对应。必须是有 qa 键的 literal 或 meaning。省略 line 表示按示例原文显示，传入实际台词时校验并记录原文。聊天不会进入演出队列。

## 记分与人物状态

`events` 中每项可带 when、set、known、points、once 和 verify。分数用连续整数域，按上下界截断。非零 points 指向 score 变量或 affected 映射组，负数扣分。同组共用分数只写一次。once 仅限制该项计分，不限制事件计数。选择和事件的 set 都不能直接写分数。

人物 `score` 指定分数变量。`bands` 按 minimum 升序登记档位 tier 与上跨时永久标记的 unlock。未达线为 base。跨线换卡，选择以 tier 条件开放，事实以 tier 条件解锁并可完成本拍、触发路由。其他状态可用普通枚举变量配合卡片 when。立约要求达到人物 pact 线，之后仍计分。跌破后移出已立约集合，档位固定为 broken，保留触发事件和前后分数。一次命令跨多条线时共享同一原子断点。

## Momo 与执行顺序

每次提交后读取 `session.stage()`。包含 node、act、ending、active、away、critical、fallback、method、choices、events、timeout、grace。所有时间为整数秒，由可信服务端计时和发命令。服务端串行处理同一会话，核对回调所对应的本次演出，避免重用动作名时误收旧回调。

| 命令 op | 其他字段 | 处理 |
|---|---|---|
| choice | name | 必须是当前可用的选择 |
| timeout | elapsed | 达到等待上限后走默认分支 |
| action_settled | name | 只完成同名 action，随后推进图 |
| finish | name | 完成同名 insert、crisis 或 draining |
| leave | 无 | 即时进入离场状态，启动该拍宽限 |
| return | elapsed | 宽限内含边界时标记 returned，超过时走离场分支。无人返回时服务端也应在过期后发此命令 |
| fault | name | 记录技术原因，stage.fallback 给出本拍兜底，默认 retry。执行兜底后仍需真实完成回执 |

active 为空或 [类别, 演出 ID]。一次渲染一个完整单位。登记 `reactions` 为幕 ID 到逐次反应数组。每类计数永不回落，条件读取截到 count_limit 与最长分级表长度的较大值。排队时同类合并，出队按当下幕次与累计次数取档，超出取末档，无该幕版本就丢弃。夹具的第 4 档踢出按这一规则延后。critical 动作优先于待演插入，计时不被插入暂停。离场过期的旧动作标记 draining，等原演出结束再送 finish，不重复推进。唯一抢占为带 crisis 的独立安全事件，任意拍可报，finish 后恢复先前演出。

## 存档、断点与导出

`Store(root, session_id)` 在服务端私有目录按会话隔离。开发时用 `mktemp -d` 创建临时根目录。使用 `save(1, session)`、`load(1, script)`、`delete(1)`，槽位 1 到 6。每槽一个原子替换的 JSON 文件，内含两份分离记录。会话起点 `store.started` 为 Unix 纳秒，存在独立 session.json，不随读档改变。调度器用这个起点计算跨槽计时。

- `decisions` 含规范化剧本 SHA-256 值 script、整数 seed、起点摘要 start、按序 records。每条含 command、状态摘要 after、对应台词摘要 line、经过节点 path 和跨线列表 crossings。种子保留用于将来引入随机规则，当前转移无随机数。
- `dialogue` 每条为 `{"at":1,"line":{"channel":"open","text":"R","facts":["ready"]}}`。at 从 1 开始指向命令。消息正文和实际显示台词不重新生成。结构化证据事件保留核对用 content。纯聊天只有占位命令和摘要。
- `replay(script, session.export())` 从入口重跑，每步比较摘要与路径。哈希不同整槽失效。调试用 `debug=True` 或 `monet replay --debug` 允许异版，返回第一个不一致之前的会话，stopped 为该步编号，起点不一致为 0。摘要用于检测损坏，不提供防伪签名。只接受服务端保存的记录。
- `session.restore_checkpoint(at)` 校验断点并返回前缀重放的新会话。0 是起点，聊天和技术故障不单独留断点。调试跳转 `jump(script, report, node)` 重放见证路径。`transient` 表示只能自动通过的节点，路径会包含它，游标停在后续稳定拍。
- 设计导出 `design(script, report)` 含完整 script、统计 stats、节点数 nodes 和边数 edges，仅开发侧使用。星环 `ring(session)` 返回 `{"nodes":[{"id":"a","act":"I","to":[]}],"path":["a"],"checkpoints":[{"node":"a","at":0}]}`。同节点可有多个断点。前端只用本局已解锁的 at，禁止向玩家暴露设计图和任意见证跳转。
- 在需要冻结在线列表的节点登记 `snapshot:true`，人物 online 条件决定当时是否在线。`settlement(session)` 返回 online 快照和按人物索引的 broken，每项含 reason、from、to 和最后一条本人 private 渠道实际台词 last。没有记录时相应值为 null。

## 穷举范围与取舍

`checker.py` 复用运行时 step。反向传播后续会读的变量，跨幕截断重置变量。保留解锁节点访问标记、立约、毁约、核对记录和会影响分支的饱和计数。每个有效事件取一个新消息编号，重复的 (message_id, type) 与弃答不会产生新路径。同一证据项所有通过核对的内容有相同效果，取一个有效代表。时间只枚举阈值两侧。普通演出可排空，危机可恢复，聊天和故障本身不写图状态，故不枚举这些呈现顺序。队列的具体时序另有运行时测试。

计分等待拍可能同时有多个人物，各自能上报很多一次性证据。`factors.py` 仅在满足以下条件时分解。

1. 有无条件出口，拍内循环仅有独立的单人加扣分与纯立约。人物不共用分数，内部动作互不读取对方的结果。没有额外的等待、抢先、离场和问答写入。无副作用且计数不可见的演出可忽略。
2. 对每人穷举全部顺序，保留精确分数、已用证据位集、立约、毁约和跨线解锁。计分和立约资格复用运行时函数。不同人的动作可以任意交错，故每个人的可达前缀组合都有一条实际执行路径。
3. 反向检查本拍和出口以后的读写。后续不再读取或使用的 once 计数才可丢弃。只有精确分数不会再被读取或修改时才按档位合并。每个保留组合都用 step 执行真实代表路径，再检查卡片、示例、选择和所有出口。无条件出口保证每个组合都有后继，所有可达后继仍须通过通往结局的反向检查。
4. 无法证明独立时回到普通联合穷举。单人物超过 25 万状态、累计组合超过 2 万、普通图超过 5 万状态或 20 万次转移时，检查报“超出抽象能力”，不输出部分结论。`states` 是 `graph_states`（图搜索）、`local_states`（人物内部搜索）、`products`（出口组合检查）三者的工作量之和，不能直接与未分解的全局状态数量比较。

这种抽象针对当前封闭条件语言。若日后允许路由读取排队顺序、原话或精确时间，需同时扩展状态键与输入生成。大量长期同时有效的独立变量仍可能造成组合爆炸。规模测试用 6 幕、300 拍、50 个按幕重置变量，交替写入和条件读取，包含 CLI 启动与完整 JSON 输出，不能外推为任意剧本的耗时保证。
