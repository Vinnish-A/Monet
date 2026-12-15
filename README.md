# Monet

Monet 维护《寞寞》的剧情状态图、人物卡、分幕台词规则和动作绑定。Mogents 根据合约执行对话和动作请求，Motions 提供素材与演出。

## 剧情与角色

- `monet/catalog/momo/` 的注册表包含 40 个节点、126 条玩家分支、55 条边和 25 项状态变量。剧情分支、守卫和结局条件在注册表维护，`monet/runtime.py` 执行选择和读档。
- `cast.py` 保存人物底卡，`actors.py` 按幕分发角色当时知道的事和说话方式。合约中的 `actor_cards[角色名][幕号字符串]` 覆盖 0 至 5 幕，开场使用第一幕口吻。前两幕说小林考上研后就不来了，第三幕起提到他还在列表里，只是不再说话。
- `monet/stage_cards.py` 定义场景和频道规则。第一幕提问箱是匿名树洞，第二幕起用几个字到半句话回答。门禁密码和门牌号都问不出来。逐位问到第二位关闭提问箱，完成暗室游戏后恢复。直接索要真门牌号会失去 Ω 资格，询问密码、失踪日期或榜单名次不影响资格。655 回放私聊保留阿柚的两位提示。
- 第三幕敲桌救援要求实际执行已付积分动作。只刷梗或表情包不能救人。冒犯笔仙或故意消解严肃性会引来反击。

## 工作台

调试服务器启动时从当前注册表生成工作台数据，调试页面能跳转到指定幕或节点，设置断点，查看动作并回退。静态构建只写入 `dist/`。游戏服务不需要运行静态构建。

## 常用命令

```bash
# 1. 生成 dist/generated/story.js、工作台与 dist/contracts/*.json
python3 tools/build.py

# 2. 命令行静态校验或单独导出契约文件
python3 -m monet check
python3 -m monet export --out-dir dist/contracts

# 3. 启动本地交互式断点调试与可视化工作台
python3 -m monet debug-server --port 19121

# 4. 运行全量单元测试
pytest -q
```

## 对接直播间

人物底卡在 `monet/catalog/momo/cast.py`，角色台词、共享前缀和场景要求分别在同目录的 `cards/cast`、`cards/shared` 和 `cards/scene`。阶段卡由 `monet/stage_cards.py` 选择。修改后运行 `python3 -m monet check`，再重启加载合约的服务。Mogents 启动时直接编译当前源码，无需手工复制导出文件。

```python
from monet import export_agent_executor_bundle
from monet.catalog.momo import build_momo_registry
from monet.story import StorySessions

bundle = export_agent_executor_bundle(build_momo_registry(freeze=True))
stories = StorySessions({})
graph = stories.graph()
current = stories.current("session-1")
stories.save("session-1", 1)
next_node = stories.choose("session-1", current["choices"][0]["choice_id"])
stories.restore("session-1", 1)
stories.forget("session-1")
```

`graph()` 只导出前端需要的节点、输入与连线。服务端按当前节点校验选择，并计算下个节点。每个会话有六个存档位，编号 1 至 6。上例用字典做离线测试。Momo 注入磁盘存储，将剧情快照和不可逆标记写入 `MOMO_STATE/story/`。进程重启后需明确读档，未存档的普通进度会丢失。会话过期只释放运行时，主动清除记录会删除该会话的全部剧情存档。调试器模拟积分点播时需勾选「已付积分」。
