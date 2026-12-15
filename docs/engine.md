# Monet 引擎与接入合约

目前 Monet 只提供 Python 库、命令行工具和一套合成的测试夹具。剧本、会话和状态目录都由服务端持有。Mogents 负责识别玩家的意图和事实，Momo 负责展示演出并回传执行结果，两边都不直接写分数。连接外部服务的适配器还没有接入。

## 从仓库验证

```sh
python3 -m monet check
python3 -m monet check tests/summary
python3 -m monet design tests/fixture
python3 -m monet jump tests/fixture --node ok | python3 -m monet ring --stdin
echo '[{"op":"choice","name":"next"},{"op":"timeout","elapsed":8}]' | python3 -m monet play | python3 -m monet replay
python3 -m pytest -q
python3 -m pytest -qs tests/test_scale.py
```

`check` 输出 JSON，各字段的含义如下：

- `states`：抽象状态的数量。
- `unreachable`：到不了的节点。
- `unreachable_choices`：到不了的选择，每一项是 [节点, 选择]。
- `endings`：穷举后能到达的结局。如果用了幕间结果单，这里可能包含还没有被真实命令证明过的结局。
- `proven_endings`：只包含有真实见证的结局。
- `witnesses`：按节点给出一组可以直接执行的命令。

合成夹具故意留了一个到不了的节点和一个到不了的选择，所以即使检查成功，报告里也会列出它们。遇到歧义、泄密、缺少必需的示例、死路、自动循环，或者陷进一个到不了任何结局的循环，检查会以非零状态退出。夹具里的 `routes.json` 是另外单独写的预设路线，用于回归测试。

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

一个剧本是一个目录，里面有一个 `script.json` 和若干个 `act-*.json`，后者按文件名排序。每个 `act-*.json` 都是一个对象，键是节点 ID，值是节点；可以一幕一个文件，也可以一拍一个文件。不允许出现重复的键、跨文件重复的节点和未知的字段。文件用 UTF-8 编码。合并后的 schema 可以用 `monet.schema.Script.model_json_schema()` 取得。严格模型和默认值见 [schema.py](../monet/schema.py)，跨表引用和条件的校验见 [validate.py](../monet/validate.py)。最小的头文件是 `{"entry":"a"}`，最小的幕文件是 `{"a":{"act":"I","ending":true}}`。加载以后，请把 Script 当作只读对象使用。

- **头文件和条件。** 头文件里必填的只有 `entry` 一项，另外可以有这些表：`variables`、`actors`、`events`、`facts`、`tables`、`affected`。变量要用 `domain` 明确列出全部取值，可以是整数，也可以是字符串；`initial` 必须在取值范围之内；`reset:true` 表示跨幕时恢复成初始值。条件 `{"x":[1,2],"y":["a"]}` 的意思是 x 取 1 或 2，并且 y 等于 a；空条件永远成立。条件里还可以读这些附加的键：`node`、`returned`、`tier:人物`、`known:事实`、`pact:人物`、`count:事件`。布尔标志用 0 和 1 表示。
- **事实。** 登记事实时写 `text`，可以再写 `at` 和 `when`。只有到过 `at` 指定的节点，并且当前满足 `when`，这条事实才能使用。沿着捷径跳过了解锁节点，就不会解锁这条事实。“玩家已知”的标记和解锁是两回事：`known` 只影响这个标记，不能绕过使用权限。
- **拍。** 每一拍都要登记 `act`。这一拍默认的手段写在 `method`，目的写在 `goals`，是一个事实数组。进入这一拍时，如果目的已经全部成立，就把它们记为已知，直接走 `routes`。在普通的等待过程中，每次上报也会检查目的是否达成。可以用 `wait` 指定这一拍允许的事件名，也可以用 `action_settled` 等待整段演出结束。动作一旦开始，就必须等到执行回执。纯路由的节点会自动通过。结局节点写 `ending:true`。
- **选择。** `choices` 按本拍里的 ID 查找。每一项都直接写明 `to`；可以用 `when` 控制它是否可见，用 `set` 写普通变量，用 `known` 标记事实，用 `bind` 立约。玩家越级尝试时，用成对的 `requires` 和 `failure` 登记：条件不满足时，只走失败的去向。超时 `timeout` 和离场 `leave` 都写成 `{"seconds":8,"to":"fail"}` 这样的形式；没有配置的，就拒绝相应的命令。
- **有序分流。** 写成 `[{"when":{"x":[1]},"to":"a"},{"to":"b"}]`，最后一项省略 `when`，表示“其余情况”。任意两组条件，至少要在一个共同的维度上没有交集。把各组条件的笛卡尔积大小加起来，从全部取值里减掉，剩下的都交给最后的“其余情况”。条件有重叠、缺少“其余情况”，或者“其余情况”一个取值都不剩，都会被拒绝。判定只看声明的取值范围，不看登记的先后顺序，也不看当前能不能到达。
- **卡片。** 卡片按 `tier` 和 `when` 匹配，可以用 `when.node` 把它限定到某一拍。每个人物在每个档位上，同一时间最多只能有一张有效的卡；卡里的 `knows`、`may_hint`、`must_not` 三项互不重叠。没有卡时，不下发任何事实。禁止说的事实只下发编号。每一拍的 `required` 是从人物到渠道列表的映射，列出哪些人物在哪些渠道必须有示例；检查时会在每一个可达状态下逐一核对。引用事实时要显式标注，静态检查不会从自然语言里去猜漏掉的引用。

## Mogents

识别之前，先从 `session.stage()["events"]` 取出当前可以上报的事件类型。每一项的形式是 `{"type":"clip","source":"dm","verify":true}`，`verify` 表示是否需要核对。服务端只把这个列表转交给识别端。这个列表已经考虑了作用域、`when`、离场和危机造成的暂停，以及问答记录是否可用。上报时还会重新检查一遍，过时的或者无效的事件按异常处理。

事件的 `scope` 默认是 `"local"`，只有当前拍的 `events` 列表开放它时才可用。设成 `"global"`，就在所有还没到结局的拍里开放；设成幕 ID 的数组，例如 `["I","II"]`，就只在这几幕里开放，不用每一拍重复登记。全局事件和分幕事件也可以用作 `wait` 的条件。独立的危机事件任何时候都可以上报。

识别端只通过 `session.report(event, line=None)` 接入。可信的服务端负责把事件关联到原始的消息和渠道，并保留稳定的消息编号。不要把任意的命令直接转交给模型。去重按 (message_id, type) 进行：同一条消息的不同类型，按上报顺序分别生效；同一对键重试时，返回 False。一条消息只需要附带一次原话。识别端放弃作答时，event 传 None，这时如果没有附带原话，就返回 False。上报时可以附带玩家的原话；放弃作答但附了原话时，聊天也会保存下来。如果类型、来源、必填字段、当前拍的白名单、条件或证据不符合要求，就抛出 ValueError，状态保持不变。

```json
{"type":"clip","message_id":"m2","source":"dm","origin":"dm/2","confidence":0.8,"key":"10","content":"X"}
```

`type` 引用事件词表里的名字，`source` 是登记过的来源类型，`origin` 是原文出处的引用，`confidence` 的范围是 (0,1]。只有 `verify` 事件才接受 `key` 和 `content`。普通的表按键精确核对；指定了 `record` 时，可以限定证据只能取其中一条。时间区间要么由写数据的人展开成键，要么由可信的服务端归一到某个片段的键。`verify:"qa"` 只查本局这条路径上已经显示过的回答，问答键指向最近一次显示的同键回答，所以每一条独立的问答都应该用不同的键。消息的认证、来源引用的解析和必要的语义判断，都由服务端的适配层负责。

`context(session, actor, channel, history_limit=None)` 只接受这个人物能发言的渠道。人物的 `channels` 是既能说话也能看到的渠道，`observe` 另外追加只能看、不能说的渠道。每个私聊都用一个独立的渠道 ID 标记，并在对应的人物上声明为 `private`，其他人物不能把它加进自己的 `channels` 或 `observe`。下面是前面示例代码返回的结构。

```json
{
  "node":"hub","actor":"a","channel":"open","tier":"base","card":"C",
  "facts":{"public":"P"},"knows":["public"],"may_hint":[],"must_not":["locked"],"known":[],
  "history":[{"channel":"open","text":"R"}],
  "examples":[{"actor":"a","channel":"open","mode":"literal","text":"P","facts":["public"],"intent":"ask","qa":"q1"}],
  "intents":["ask"]
}
```

`known` 只包含当前可用的事实里玩家已经知道的那部分。`must_not` 只包含禁止说的事实编号。`history` 按原来的顺序给出看得到的原话、渠道和可选的说话人，并隐藏识别标签和示例下标；它先过滤，再取最近的 `history_limit` 条，默认全部给出，设为 0 则不给。换档以后沿用原来的历史；读档以后，从重放恢复出来的对话前缀重新建立历史。意图和对应的示例通过 `intent` 关联，找不到匹配的示例时，角色可以不说话。

生成台词以后，调用 `validate_line(ctx, index, text, facts)` 校验，其中 `index` 是当前上下文里示例的下标。三种模式的校验方式不同：`literal` 校验原文和事实集；`meaning` 校验事实集完全相等；`reference` 只限制能用哪些事实。语义校验依赖识别方如实给出事实 ID，没法发现没有标注出来的编造。

台词实际显示以后，用 `session.apply(None, {"actor":"a","channel":"dm","text":"P?","facts":["public"],"example":0})` 记下来。记录玩家的原话时省略 `actor`。自由聊天可以省略 `example`，但受约束的台词必须由调用方带上 `example`。可以核对的问答用 `session.apply({"op":"display","index":0}, line)` 记录，这里的 `index` 是本拍原始 `examples` 的下标，由服务端根据 `qa` 键对应。这种示例必须是带 `qa` 键的 `literal` 或 `meaning`。省略 `line` 表示按示例原文显示；传入实际台词时，会先校验，再记录原文。聊天不会进入演出队列。

## 记分与人物状态

`events` 里的每一项都可以带 `when`、`set`、`known`、`points`、`once` 和 `verify`。分数使用连续的整数取值范围，超出上下界时截断。非零的 `points` 指向一个 score 变量或者一个 `affected` 映射组，负数表示扣分。同一组共用的分数只写一次。`once` 只限制这一项计不计分，不限制事件的计数。选择和事件里的 `set` 都不能直接写分数。

人物的 `score` 指定这个人物用哪个分数变量。`bands` 按 `minimum` 从低到高登记各个档位，每档写明档位名 `tier`，以及向上越过这条线时永久打上的标记 `unlock`。一条线都没达到时，档位是 `base`。越线时换卡；选择可以用 tier 条件开放，事实也可以用 tier 条件解锁，并由此完成本拍或者触发路由。其他状态可以用普通的枚举变量，配合卡片的 `when` 来表达。立约要求分数达到人物的 `pact` 线，立约之后仍然继续计分。分数跌破以后，人物会被移出已立约的集合，档位固定为 `broken`，并保留触发的事件和前后的分数。如果一条命令一次跨过了多条线，这些越线共用同一个原子断点。

## Momo 与执行顺序

每次提交命令以后，都读一次 `session.stage()`。它包含 `node`、`act`、`ending`、`active`、`away`、`critical`、`fallback`、`method`、`choices`、`events`、`timeout`、`grace`。所有时间都是整数秒，由可信的服务端计时并发出命令。服务端串行处理同一个会话的命令，并核对每个回调对应的是哪一次演出，以免同一个动作名被重复使用时，误收了旧演出的回调。

| 命令 op | 其他字段 | 处理 |
|---|---|---|
| choice | name | 必须是当前可用的选择 |
| timeout | elapsed | 到达等待上限以后，走默认分支 |
| action_settled | name | 只完成同名的 action，然后推进剧情图 |
| finish | name | 完成同名的 insert、crisis 或 draining |
| leave | 无 | 立即进入离场状态，开始计算这一拍的宽限时间 |
| return | elapsed | 在宽限时间之内回来（含边界）就标记为 returned，超过宽限就走离场分支。如果一直没人回来，服务端也应该在宽限过期后发出这条命令 |
| fault | name | 记录技术原因，由 stage.fallback 给出这一拍的兜底方案，默认是 retry。执行兜底以后，仍然需要真实的完成回执 |

`active` 要么为空，要么是 [类别, 演出 ID]。一次只渲染一个完整的单位。`reactions` 登记成从幕 ID 到逐次反应数组的映射。每一类的计数只增不减；条件读取计数时，最多读到 `count_limit` 和最长分级表长度两者中较大的那个值。排队时，同一类的反应会合并；出队时，按当时的幕次和累计次数取对应的档，超出分级表就取最后一档，这一幕没有对应版本的就丢弃。夹具里第 4 档的踢出，就是按这条规则往后延的。`critical` 动作优先于等待中的插入演出，它的计时也不会被插入演出暂停。离场过期时还没演完的旧动作会被标记为 `draining`，等原来的演出结束后再发 `finish`，不会重复推进剧情。唯一能抢占当前演出的，是带 `crisis` 的独立安全事件：它在任何一拍都能上报，`finish` 以后恢复之前的演出。

## 存档、断点与导出

`Store(root, session_id)` 在服务端的私有目录里按会话分开存放。开发时用 `mktemp -d` 建一个临时的根目录。接口有 `save(1, session)`、`load(1, script)` 和 `delete(1)`，槽位从 1 到 6。每个槽是一个用原子替换方式写入的 JSON 文件，里面有两份分开的记录。会话的起点 `store.started` 是 Unix 时间的纳秒数，单独存在 session.json 里，不会随读档改变。调度器用这个起点计算跨槽的计时。

- `decisions` 包含规范化剧本的 SHA-256 值 `script`、整数种子 `seed`、起点摘要 `start`，以及按顺序排列的 `records`。每条记录包含命令 `command`、执行后的状态摘要 `after`、对应台词的摘要 `line`、经过的节点 `path`、越线列表 `crossings`，以及这一步生成的幕间结果单 `summaries`。种子是为将来引入随机规则留的，目前的状态转移里没有随机数。
- `dialogue` 的每一条形如 `{"at":1,"line":{"channel":"open","text":"R","facts":["ready"]}}`，`at` 从 1 开始，指向对应的命令。消息正文和实际显示过的台词不会重新生成。结构化的证据事件会保留用于核对的 `content`。纯聊天只记一条占位命令和摘要。
- `replay(script, session.export())` 从入口重新跑一遍，每一步都比较摘要和路径。剧本哈希不同时，整个槽失效。调试时用 `debug=True` 或 `monet replay --debug` 允许版本不同，这时返回第一个不一致之前的会话，`stopped` 是出问题那一步的编号，起点就不一致时为 0。摘要只用来发现损坏，不提供防伪签名。只接受服务端自己保存的记录。
- `session.restore_checkpoint(at)` 校验断点，并返回一个重放到该前缀的新会话。0 表示起点；聊天和技术故障不单独留断点。调试跳转 `jump(script, report, node)` 会重放见证路径。`transient` 表示只能自动通过的节点，路径里会包含它，但游标会停在它后面那一个稳定的拍上。
- 设计导出 `design(script, report)` 包含完整的 `script`、统计 `stats`、节点数 `nodes` 和边数 `edges`，只在开发侧使用。星环 `ring(session)` 返回 `{"nodes":[{"id":"a","act":"I","to":[]}],"path":["a"],"checkpoints":[{"node":"a","at":0}]}`。同一个节点可以有多个断点。前端只能使用本局已经解锁的 `at`，不能把设计图和任意的见证跳转暴露给玩家。
- 需要冻结在线列表的节点，登记 `snapshot:true`，每个人物的 `online` 条件决定他当时是否在线。`settlement(session)` 返回在线快照，以及按人物索引的 `broken`；其中每一项包含 `reason`、`from`、`to`，还有 `last`，也就是这个人物在本人 private 渠道里实际说的最后一句台词。没有记录时，对应的值为 null。

## 穷举范围与取舍

`checker.py` 复用运行时的 step。它通过反向传播找出后续还会读到的变量，并在跨幕时截掉需要重置的变量。穷举时保留的状态有：解锁节点的访问标记、立约、毁约、核对记录，以及会影响分支的饱和计数。每个有效事件取一个新的消息编号；重复的 (message_id, type) 和放弃作答都不会产生新路径。同一个证据项里，所有能通过核对的内容效果都相同，所以只取一个有效的代表。时间只枚举阈值两侧的情况。普通演出可以排空，危机演出可以恢复，聊天和故障本身也不写剧情图的状态，所以不枚举这些东西的呈现顺序。队列的具体时序另有运行时测试覆盖。

## 幕间结果单

如果某一幕内部的组合太多，可以在 `script.json` 的 `summaries` 表里，按幕 ID 给它登记一张结果单。没有登记的幕仍然逐步穷举。完整的四人合成夹具见 [tests/summary](../tests/summary/script.json)，下面是其中登记的一段。

```json
{
  "IV": {
    "to": "r",
    "fields": {"A":"stateA","B":"stateB","C":"stateC","D":"stateD","swap":"swap"},
    "departed": {"A":{"A":["out"]},"B":{"B":["out"]},"C":{"C":["out"]},"D":{"D":["out"]}},
    "carry": ["entry_flag"]
  }
}
```

- `to` 是所有离开这一幕的边共同指向的节点。如果需要多个去向，就先进入下一幕的某一拍，再按结果单分流。不允许回到已经结算过的幕。
- `fields` 把摘要里的字段名映射到这一幕的状态键，取值范围沿用变量或派生键的有限取值。结果要用枚举、标记、档位等来表示，不能直接导出分数。可选的 `exclude` 是一组要排除的字段条件，例如 `[{"A":["out"],"swap":[1]}]`；命中其中任意一条的组合不参与枚举，实际结算时如果落到这样的组合上，也会报错。
- `departed` 按人物 ID 给出基于结果字段的退网条件。实际运行时，会按先后顺序记录谁满足了条件；重新上线的人会被移出，之后再退网就追加到队尾。同一步里同时退网的人按 ID 排序。枚举时只对满足条件的人做排列，列表为空时只有一种顺序。
- `carry` 明确列出之后还允许继续使用的跨幕状态键。从入口带进来、在本幕没有变过的标记会直接保留。如果某个跨幕状态在本幕会变化，之后又要直接读取，例如全局事件的 `count:事件`，就要同时把它登记为 `fields` 的来源，供穷举时初始化。只在本幕有效的事件计数、内部计分和按幕重置的变量，不能借 `carry` 绕过幕的边界。
- 之后用 `summary:IV:A` 读取 A 的结果，用 `rank:IV:A` 读取 A 的退网顺位：0 表示没有退网，1 表示第一个退网。路由、选择、事件、示例、卡片、事实等处的条件，都要经过跨幕读取的校验。如果之后的卡片依赖本幕里打分得出的人物档位，结果单还需要导出 `tier:人物`。不经过这一幕也能到达的节点，不能直接引用这张结果单。

玩家实际执行的每一条命令，分数、立约、毁约、累计次数和队列都照常处理。引擎在跨幕重置之前生成 `{"fields":{...},"order":["C","A","D","B"]}`，写进这条命令的 `summaries[幕ID]`。断点会保存当时已经生成的结果单，之后的变化不会改写历史。读档时会重放并核对结果单。玩家和识别端都不能提交一张结果单来代替实际的执行过程。

### 如何证明，以及怎么读报告

每一幕可以配置 `proofs`，键是预设路线的名字。每一项的 `commands` 从全剧的入口开始执行，`expect` 是完整的结果单，包括所有字段和有序的名单。命令无效、没有越过幕的边界、字段或顺序对不上，都会让检查失败。夹具里的 `all_out` 和 `switched` 两条路线，分别演示全员退网和标记切换。

`check` 会跳过已登记结果单的幕内部的步骤，对每一个不同的入口状态，枚举出全部合法的结果，然后直接从 `to` 继续检查。之后遇到等价的状态，仍然会合并。报告里的 `summaries[幕ID]` 包含下面这些统计和证明信息：

- `entries` 是入口状态的数量，`starts` 是送进下一幕的起点总数。合成夹具有两个入口状态，每个各有 336 种结果，一共 672 个起点。
- `proven` 列出每一张已经有真实路线的结果单，以及对应的路线名；`unproven` 列出还没有证明的结果单。证明按结果单归类，一条证明只说明存在一条真实的路线。没有证明本身只是提示，但后续检查如果发现死路或泄密，仍然会报错。
- 顶层的 `skipped` 列出没有逐步穷举的节点，这样它们和其中的选择就不会被误报为不可达。`unproven_nodes` 标出只能经由假设的结果才能到达的后续节点。只有真实的命令才能进入 `witnesses`，并用于跳转。

结果单划定了后续检查能看到的边界。幕内的计分、顺序和立约变化，由单元测试和预设路线来验证。假设的结果不会重新模拟内部的记分过程，也不能证明私有分数在后续扣分下的所有变化。需要验证这类变化时，请提供一条经过相应操作的真实路线，或者写一个回归测试。每多一个摘要字段，枚举范围就会变大，所以建议只保留后续确实要用的字段。
