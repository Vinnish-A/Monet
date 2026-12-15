# 自习室接入

从 `scripts/momo` 加载，幕号用 I 到 V。演员 ID 是寞寞、夜航、芝士焗饭、小满、27、死号借用、群众、提问箱和灰字。公屏用 `public`，四人的私聊各用 `dm:昵称`，提问箱用 `qbox`，灰字用 `composer`，同桌用 `tablemate`。私聊灰字只取本次私聊已经发出的内容，不给其他角色私聊权限。

`method` 是整段演出的回执名，具体动作由演出方安排。按 `active` 回传完成，不能用超时跳过。只有服务端能发选择、动作和小游戏结果。不能确定意图时用 `report(None, line)` 保留聊天。

目前入口是 welcome。新人明确回答考研、期末或来看看，对应 exam、finals、visiting。后两条路把正文给的替换开头与原句后半段分开登记，显示时连成一句。接着是外卖与鸡叫。鸡叫演出必须等进房满 180 秒并且时机满足。request 只认实际付费的 paid_action 或解围的 laugh，等 30 秒无人点播就伸懒腰。drop_pen 演完进 pen_wait，还笔用 return_pen，发现没有归还用 withhold。visitor 是第二幕入口。

逐位试探报 probe_digit，第二次报 probe_again，吞掉问题并锁箱。暗室通过由游戏回传 dark_done。直接问整串、查日期和名次都不算逐位试探。普通发言不影响进度。

## 第二、三幕

游客被踢和重连、画面错位、截图、匿名提问、假原谅、借号和专注力测试都等演完。screenshot 是新人给 27 的答复，archive 可查回放，也可继续等 27 自己去问。只有点了暂停，才进入人影靠近的那段。三个日期没有先后限制，问有没有别的隐藏回放必须在三场都解锁后。直接问第零天不算。第二幕以后才解锁的试播不开放第三幕捷径。

tapping 给玩家 45 秒。私聊劝芝士开门或关网页报 open_door。说“别开”、拆穿他撒谎、空喊动作都不能停下敲击。扣分后的喝水、其他动作、扔笔分别用 drink、paid_action、throw_pen。扔笔后的拖入用 drag，错过窗口用 miss。实际付费和完成回执都由服务端核对。回放私聊只允许每位死者一次，演出方在 4 到 5 秒后删掉原话。

## 第四幕

进入 empty 时锁箱，暗室通过后报 dark_done。回放片段用 tables.vod 的键和原文核对。正文没给绝对秒数的片段用语义位置，不能拿任意秒数冒充该片段。问答先按实际显示内容登记 display，再转给指定的人。私聊核对后分数只算一次，模糊回放先给一半，补准以后只给差额。两项门槛分别核对旧笔和能进去的门。灰字代发不记分。

replays 结束前，芝士出事时可以拿真实问答或 868 唤醒 27。question 是公屏试探和取证，negotiate 才能逐人立约。谈妥用 bind_昵称，提前喊暗号用 early_昵称，同批其他人用 also_昵称。小满提前受惊或 27 自己离开时，须等整段演出完成。幕间结果单在转入 clear 时冻结，保留每人的结果、试播入口和先前重连次数。实际退网发生在第五幕，不能把立约顺序填成退网顺序。

三条从进房开始的预设路线在 script.json 的 summaries.IV.proofs 里。all_firm 逐条出示真实问答与回放后四人坚定，another_light 没救下芝士也没及时唤醒 27，alone 救下芝士但未立约。

## 第五幕

同桌模式里她全程开口说话，字幕同步，玩家打字。clear 清场，camera 的选择只改变当场答复。stay1 到 stay3 里，亲口答应或采纳灰字都会签字，只有明确拒绝才能进入 kick。回避、切屏或本轮沉默到期用 evade。前面重连零次、一次、两次以上分别走 reconnect、half_grace、recognized。前两者分别等 60、30 秒，服务端按实际时间回传 back 或 timeout。

spill 演完才可碰笔。pen、lit、called、ready 分别表示未操作、已经拖亮、已经发暗号、两件事都做了。发暗号后有 30 秒，拖亮和分批退网都不重新计时。enter 只在窗口发光后出现。还笔走 good。签过字的人必到 A，其他人从 erase1 开始，任何一轮发送成功都到 A，只有第 11 轮允许在最后一轮删空后到 B。

第三幕捷径和第五幕正常入口在 landing 汇合。gate 接受门禁和钥匙的实际核对结果。走捷径上楼会进入 mislead。stairs 可以进 314、误开假门、被扑倒或推开真门。真门结果只按服务端的进房时钟回传，30 分钟内用 under_30，超过用 true_door。后者进屋后等 25 秒，第一次碰笔后按真实拖动结果给出松手或越过纸边。三次松手破门，连续拖满 3 秒并越过纸边才送走她。

## 同一局的随机数和退网顺序

服务端可以从 `scripts.momo.rules` 导入以下函数。它们只依赖 Monet 会话和种子，不联网。

- `world(session.seed)` 返回四位门禁密码和四位试播时长编码。密码各位依次是原主播、橘子汽水、阿柚、小林在前九名里的名次。沿用当前榜单洗牌顺序和 314 的排除办法。两项都不送给语言模型。回放私聊收到 dm_412、dm_655 或 dm_868 后，用 `replay_message(session, 655)` 这样的调用取原话，阿柚只能拿到前两位。
- `push_door(session, store, room)` 只在实际推开门时调用。room 是整数房号。计时取 Store.started，和存档槽的进度无关。不要把选择名、种子或时间交给浏览器猜。
- Mogents 为每位立约人记住约好的原话。暗号生效后，在 called 或 ready 用 `departures(session, addressed)` 传本次暗号叫到的人，得到按分数排好的候选名单。同分按进房顺序，同批按昵称拼音。实际关页前用 `wait_seconds(session, actor, sees_dark)` 查询是否需要观望，sees_dark 取认知延迟后当事人能看到的列表。真正灭灯才按发生顺序报 exit_昵称。分批喊人可以重复查询，已经灭灯的人不会重复加入。
- `visits(session)` 按实际灭灯顺序给出进楼后每次上门的累计秒数和人物。服务端在处理同一时刻的玩家操作前调用 `advance_visits(session, elapsed)`，按返回名单逐一播放远处的惨叫。名单耗尽后才播一次尖啸，空名单一落地就播。跨出纸面后不再结算新死亡。`outcome(session)` 从记录还原死亡名单、实际退网顺序、毁约原因和称号。只把结算信息交给结算页。

[玩家原话与剧本事件](momo-events.md)按意图列了例子。识别前可调用 `scripts.momo.rules.language(session, channel)` 取得本轮需要的类别。分数、演出回执和其他角色的证据不放进这份提示。选定事实后再按 `stage()["events"]` 的白名单核对，未知内容走普通聊天。

[待确认清单](momo-open-questions.md)列出了分幕正文中说法不一致的地方、缺失的数值和执行方还要提供的回执。


## SCRIPT-2 临时规则

完整数值见[暂定表](momo-open-questions.md)。暗室赢报 dark_done，输报 dark_lost。没有额度限制的早期，quota 为零而 box 开放。进入额度制后，每次正常回答完成报 box_spent，致命问题或惹怒她报 box_cooldown。probe_digit 和 probe_again 已各自扣过一次，不能再报 box_spent。首次试探正好用尽额度，重新过暗室后仍按第二位算。被吞的问题不能登记 display。

E04 用 urge_leave。嘲弄小林、阿柚或橘子汽水分别用 mock_小林、mock_阿柚、mock_橘子汽水。嘲弄当晚受害者用 mock_visitor 或 mock_cheese。对在场常驻说反话用 sarcasm_昵称。原主播没有关联扣分。E11 先报完同批灭灯，premature 演完统一扣分。
