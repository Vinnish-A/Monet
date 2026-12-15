# 自习室接入

从 `scripts/momo` 加载，幕号用 I 到 V。演员 ID 是寞寞、夜航、芝士焗饭、小满、27、死号借用、群众、提问箱和灰字。公屏用 `public`，四人的私聊各用 `dm:昵称`，提问箱用 `qbox`，灰字用 `composer`，同桌用 `tablemate`。私聊灰字只取本次私聊已经发出的内容，不给其他角色私聊权限。

`method` 是整段演出的回执名，具体动作由演出方安排。按 `active` 回传完成，不能用超时跳过。只有服务端能发选择、动作和小游戏结果。不能确定意图时用 `report(None, line)` 保留聊天。

目前入口是 welcome。新人明确回答考研、期末或来看看，对应 exam、finals、visiting。后两条路把正文给的替换开头与原句后半段分开登记，显示时连成一句。接着是外卖与鸡叫。鸡叫演出必须等进房满 180 秒并且时机满足。request 只认实际付费的 paid_action 或解围的 laugh，等 30 秒无人点播就伸懒腰。drop_pen 演完进 pen_wait，还笔用 return_pen，发现没有归还用 withhold。visitor 是第二幕入口。

逐位试探报 probe_digit，第二次报 probe_again，吞掉问题并锁箱。暗室通过由游戏回传 dark_done。直接问整串、查日期和名次都不算逐位试探。普通发言不影响进度。
