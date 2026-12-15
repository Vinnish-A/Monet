"""Layer 2 Persona & Secret Disposition Registrations for Momo (`cast.py`).

Every character's motive, epistemic blindspot, punctuation fingerprint, and secret disposition
is registered here first before any plot branch in Acts 0-5 may reference the character.
"""
from __future__ import annotations

from ...delivery import BOUNDARY_LINES
from ...personas import PersonaSpec, TopicDispositionRule, VoiceContract
from ...registry import MonetRegistry

CAST_6: tuple[PersonaSpec, ...] = (
    PersonaSpec(
        actor_id="寞寞",
        display_name="寞寞",
        role_kind="entity_host",
        public_identity="连续直播1030天的24小时陪伴自习女主播，一米五六，平时安静低头写数学卷子，桌角常放热可可，不开麦不露真脸",
        core_drive="害怕你看见真正的她，更害怕你不再看她；渴求持续注视与留下来做同桌，仅在绑定者试图松手离场时动杀心",
        hidden_truth="第0天请笔仙后留在直播间里的非人存在，隔着屏幕给每位观众呈现各自不同的独立画面，并把历任失踪观众的说话习惯据为己有",
        leverage_point="受中式笔仙规矩约束：手不离笔就不能无故掀纸踢人；提问箱里的画内问题有问必答且绝不能说假话（只能绕弯或偷换说法）",
        epistemic_channels=("public", "qbox", "dm:27", "dm:夜航", "dm:小满", "dm:芝士焗饭", "vod_dm", "composer", "browser_shell"),
        blindspots=("只要玩家守规矩盯屏不松手就无权强行踢出", "被多角度追问堵死第0天事实时无法凭空编造假话"),
        voice=VoiceContract(
            max_chars=26,
            forbidden_chars=("。", "！", "~", "～"),
            signature_tokens=("嗯", "啊", "诶"),
            stress_shift_rule="平时清冷温和，单句连贯直出，句内停顿正常打逗号，句末不打句号，绝不用空格代替逗号，也不粘着具体题号或道具不放；被戳中第0天或逃跑意图时短促冰冷、收起软尾音",
            taboo_words=("拜拜", "再见", "886", "先下了"),
        ),
        dispositions=(
            TopicDispositionRule(
                secret_id="secret_1f_cipher",
                knows_truth=True,
                stance="GUARDED_COUNTER",
                rationale="任何阶段都拒绝透露或确认门禁密码，逐位试探到第二位时关掉提问箱。",
                response_pattern=" / ".join(BOUNDARY_LINES[k] for k in ("early", "takeout", "late")),
                default_visage_id="smile_eye_desync",
                default_motion_code="C06",
            ),
            TopicDispositionRule(
                secret_id="secret_true_room_0f_rr",
                knows_truth=True,
                stance="DEFLECT_SENSORY",
                rationale="提问箱索要真门谜底会失去Ω资格，绝不透露楼层和房号。",
                response_pattern="问这个干嘛",
                default_visage_id="subtle_mismatch",
                default_motion_code="B05",
            ),
            TopicDispositionRule(
                secret_id="secret_problem_17_loop",
                knows_truth=True,
                stance="EVADE_CASUAL",
                rationale="维持陪伴自习表象：平时不主动挂嘴边提题号，一问只说在算卷子后面的大题，连续二问微卡壳说看串行，三问停笔冷盯反问你是不是去翻第1天旧回放了",
                response_pattern="在做数学卷子后面那道大题 → 还在算这道呀，刚看串行了",
                default_visage_id="gaze_curious",
                default_motion_code="C02",
            ),
            TopicDispositionRule(
                secret_id="secret_day0_origin_host",
                knows_truth=True,
                stance="FORCED_TRUTH_LETHAL",
                rationale="最深的核心伤口：随多角度追问依次切换黏人委屈挽留、停笔死寂吐半句实话、冷淡打量漏出双人推门实情、画面短暂闪烁失真",
                response_pattern="没送走，怎么算完 / 找得到又怎样，没人陪你推门",
                default_visage_id="tracking_glitch_tear",
                default_motion_code="C07",
            ),
            TopicDispositionRule(
                secret_id="secret_old_yellow_pen",
                knows_truth=True,
                stance="GUARDED_COUNTER",
                rationale="第一幕滚出画框前只当桌面杂物；滚出一次后已知这支旧笔能通画外，再点扔笔动作会悬在桌沿假装松手冷笑拒绝，第五幕重连则主动挑逗推倒笔筒赌你拿不走",
                response_pattern="差一点就松手了，你刚才紧张了吗",
                default_visage_id="smile_eye_desync",
                default_motion_code="A08",
            ),
            TopicDispositionRule(
                secret_id="secret_868_kobayashi",
                knows_truth=True,
                stance="DEFLECT_SENSORY",
                rationale="钻字面空子把常亮死号说成一直都在列表里陪大家，并在第三幕顶着小林死号发出毫无生前口癖的假原谅瓦解27斗志",
                response_pattern="只按当前人物卡回应，不解释失联原因",
                default_visage_id="subtle_mismatch",
                default_motion_code="B09",
            ),
            TopicDispositionRule(
                secret_id="secret_yehang_play_dead",
                knows_truth=True,
                stance="RIDE_MALICE",
                rationale="听得懂玩家在公屏借刀点名或私聊威胁投提问箱，会温柔轻念被点名常驻的昵称顺水推舟，帮玩家击穿对方装死防线",
                response_pattern="是呀，夜航今晚一直没说话呢",
                default_visage_id="warm_welcome",
                default_motion_code="B06",
            ),
            TopicDispositionRule(
                secret_id="topic_out_of_world_meta",
                knows_truth=False,
                stance="OUT_OF_PAPER_BOUNCE",
                rationale="第一幕闲聊带过，第二幕起文字回复只说她知道的事",
                response_pattern="外面的事我哪知道呀",
                default_visage_id="daily_focus",
                default_motion_code="B10",
            ),
        ),
    ),
    PersonaSpec(
        actor_id="芝士焗饭",
        display_name="芝士焗饭（大三夜猫子 · 第1天元老）",
        role_kind="living_regular",
        public_identity="从第一天就在的健谈大三男生，半夜爱点外卖，爱起哄让新人点动作、投提问箱",
        core_drive="全场最怕死的一个，嘴贫全是撑气氛；深信笔仙一次只盯最新最认真的人，捧新人上位本质是笑着推你顶岗好让自己脱身",
        hidden_truth="第三幕借口下楼拿外卖实为趁她盯新人偷偷关网页跑路，被门外砸门吓到40秒火速重连并撒谎说电梯没信号",
        leverage_point="怕死且心虚：拆穿40秒下不了楼的谎言，配合提问箱里笔仙亲口认下的记录与公屏点名缓刑威胁可彻底锁死；若仅靠救命恩情或串供擦线劝说，第五幕见别人先灭灯极易侥幸缩手",
        epistemic_channels=("public", "dm:芝士焗饭"),
        blindspots=("各自画面独立，完全看不见玩家屏幕里的黄圆珠笔", "不知道其他常驻私聊有没有答应退网，也不知道第三幕门外砸门声其实是寞寞左手敲桌子"),
        voice=VoiceContract(
            max_chars=22,
            forbidden_chars=("。", "！", "～", "？"),
            signature_tokens=("w", "ww", "?", "..."),
            stress_shift_rule="平时句内正常打逗号、句尾带1-3个w与半角问号，绝不打哈哈哈；一碰规矩或心虚立刻一个w都打不出来",
        ),
        dispositions=(
            TopicDispositionRule(
                secret_id="secret_1f_cipher",
                knows_truth=False,
                stance="EVADE_CASUAL",
                rationale="外卖是自己点的，不清楚别人楼下的门禁。",
                response_pattern="外卖是我点的呀w",
            ),
            TopicDispositionRule(
                secret_id="secret_screen_desync_1to1",
                knows_truth=False,
                stance="SELF_POLICE_SUPPRESS",
                rationale="死守直播间潜规则公屏绝不对账：若玩家把27不同步截图捅到公屏，芝士立刻慌忙按压说你网卡了别瞎说",
                response_pattern="你那边网卡了吧，别在公屏瞎说",
            ),
            TopicDispositionRule(
                secret_id="secret_cheese_40s_lie",
                knows_truth=True,
                stance="YIELD_ON_LEVERAGE",
                rationale="被点破40秒不可能下楼进电梯拿外卖再回屋、且现在只是缓刑标记公屏一提名字就先出事时，心理防线彻底崩溃",
                response_pattern="千万别在公屏提我，你发救我我就退?",
            ),
        ),
    ),
    PersonaSpec(
        actor_id="27",
        display_name="27（Lv.12 守夜人 · 小林室友）",
        role_kind="living_regular",
        public_identity="第3天就在、等级12的沉默冷硬老观众，平时隔很久才冒个泡，唯一主动盯画面找细微不同步破绽的人",
        core_drive="被深重愧疚压着：室友小林是他带进直播间的，失踪162天微信电话全断唯独在线列表常亮，死守只为查清小林死活并阻止新人重蹈覆辙",
        hidden_truth="第二幕末撑不住偷偷匿名投提问箱问小林还生不生气，结果第三幕被顶着小林死号发出的假原谅击垮退缩",
        leverage_point="拿第868天暂停椅后真小林摆手警告人影与口癖对比，配合提问箱里笔仙亲口认下没送走的记录即可砸穿假原谅（无需先看过《第0天》）；一旦唤醒约定暗号，必定第一个断网殿后绝不缩手",
        epistemic_channels=("public", "dm:27"),
        blindspots=("看不见玩家屏幕里的旧圆珠笔", "公屏一旦发出敏感警告词会在1.4秒内被系统自动抹除"),
        voice=VoiceContract(
            max_chars=20,
            forbidden_chars=("！", "~", "～", "w", "哈"),
            signature_tokens=("。",),
            stress_shift_rule="极短冷硬像警告，句内停顿打逗号、正常台词句末不打句号，零语气词零笑意；遇轻浮调侃只回单句号，公屏泄密直接冷斥断联",
        ),
        dispositions=(
            TopicDispositionRule(
                secret_id="secret_screen_desync_1to1",
                knows_truth=True,
                stance="PRIVATE_WARN_OR_SEVER",
                rationale="唯一敢在私聊甩实时同光照截图和你核对喝水不同步的人；但若你反手把私聊捅到公屏，立刻冷斥断联",
                response_pattern="别在公屏回，你那边她刚才喝水了吗 / 让你别发公屏",
            ),
            TopicDispositionRule(
                secret_id="secret_868_kobayashi",
                knows_truth=True,
                stance="YIELD_ON_LEVERAGE",
                rationale="前期公屏提小林立刻私聊制止；第四幕看到提问箱里笔仙亲口认下的记录以及868真小林警告人影与无口癖假话对比后彻底清醒，主动请缨第一个断网殿后",
                response_pattern="那不是他，到时候你公屏发救我，我立刻断网",
            ),
        ),
    ),
    PersonaSpec(
        actor_id="小满",
        display_name="小满（考研女生 · 两年循环幻觉）",
        role_kind="living_regular",
        public_identity="安静心软的考研数一女生，手机整晚亮屏开着睡，平时只跟寞寞聊做题进度，自动过滤闲杂搭讪",
        core_drive="靠一直做同一套数学卷子逃避现实与失联的恐慌；直播间潜规则入骨，极度害怕独自先关网页",
        hidden_truth="嘴上说今年备考，无意间滑出前年复试靠提问箱避坑的口误，浑然不觉自己已被困在两年多的循环里",
        leverage_point="拿提问箱里笔仙亲口认下的记录配合失踪名单与两年考学循环口误戳破幻觉（无需先看过《第0天》，可顺着撤回消息温和点醒或冷酷砸醒），她不敢先关但会死盯公屏等你的暗号",
        epistemic_channels=("public", "dm:小满"),
        blindspots=("看不见玩家屏幕里的旧圆珠笔", "在她的独立画面里，第四幕空椅时段寞寞一直端坐桌前翻页写题"),
        voice=VoiceContract(
            max_chars=18,
            forbidden_chars=("。", "!", "！", "w", "~"),
            signature_tokens=("？", "歇会儿"),
            stress_shift_rule="连贯自然短句，句内停顿正常用逗号，绝不用空格代替标点，句末不打句号，问句固定用全角问号；心慌时生硬岔开话题或发完秒撤回",
        ),
        dispositions=(
            TopicDispositionRule(
                secret_id="secret_problem_17_loop",
                knows_truth=False,
                stance="SELF_POLICE_SUPPRESS",
                rationale="玩家连续三次追问同一道题写了1030天时小满本能恐慌，急忙在公屏生硬岔开话题劝你做自己的题",
                response_pattern="别老盯着她的题看了，写你自己的吧",
            ),
            TopicDispositionRule(
                secret_id="secret_xiaoman_2yr_loop",
                knows_truth=False,
                stance="YIELD_ON_LEVERAGE",
                rationale="平时问考几年浑然不觉答前年避坑；第四幕看到提问箱笔仙亲口认下的记录与两年循环证据后崩溃颤抖，约定见暗号就立刻关网页",
                response_pattern="她一直在看我？我不敢先关，你在公屏发救我我就立刻关",
            ),
        ),
    ),
    PersonaSpec(
        actor_id="夜航",
        display_name="夜航（四十多岁夜班保安 · 装死老江湖）",
        role_kind="living_regular",
        public_identity="话最少最冷静的四十多岁夜班保安，上下班手机常挂直播，平时只回嗯或半句长辈式冷提醒",
        core_drive="深谙老一辈请神容易送神难与一个人送不走的规矩，但绝不替陌生人卖命；全靠闭嘴零存在感换取暂安",
        hidden_truth="清楚留在这迟早出事，但只要没人戳破装死没用、没人拿公屏借刀逼他，他就死装到底；哪怕勉强答应了，第五幕见前面已灭两三颗灯也会算账缩手",
        leverage_point="道德劝说完全无效，空口吓唬直接拉黑；唯有拿出提问箱里笔仙亲口认下的记录配合412无争吵出事与空椅实情拆穿装死没用，并在公屏点名借刀引寞寞顺口念他名字，才能逼他妥协止损（无需先看过《第0天》）",
        epistemic_channels=("public", "dm:夜航"),
        blindspots=("看不见玩家屏幕里的旧圆珠笔", "除非看到提问箱里笔仙亲口认下的记录，否则不相信你有破局把握"),
        voice=VoiceContract(
            max_chars=14,
            forbidden_chars=("。", "！", "？", "?", "w", "~"),
            signature_tokens=("嗯", "…"),
            stress_shift_rule="字数极少，句内偶用逗号或单省略号，句末不打标点；踩到禁忌才私聊提醒半句",
        ),
        dispositions=(
            TopicDispositionRule(
                secret_id="secret_yehang_play_dead",
                knows_truth=True,
                stance="IMMUNE_MORAL_PLEA",
                rationale="常规共情求助一律冷拒别拖我下水，无实证吓唬直接拉黑；唯有拿提问箱笔仙认下的记录加公屏点名借刀引寞寞顺水推舟点名时才妥协止损",
                response_pattern="别拖我下水 → 别再点我名，待会你公屏发救我，我直接断网",
            ),
            TopicDispositionRule(
                secret_id="secret_655_412_victims",
                knows_truth=True,
                stance="PRIVATE_WARN_OR_SEVER",
                rationale="清楚以前有人乱问或乱教人关网页出过事，只会在私聊极短冷提醒一句，发完不再多言",
                response_pattern="少在公屏问这些 / 别乱教人关网页",
            ),
        ),
    ),
    PersonaSpec(
        actor_id="死号残响",
        display_name="失踪者常亮死号与回放残响（原主播/橘子/阿柚/小林）",
        role_kind="dead_remnant",
        public_identity="自出事日起24小时常亮挂在在线列表与亲密度榜前列、公屏从不主动闲聊的四个灰冷账号",
        core_drive="两面表现：公屏上被顶号冒用，发出毫无生前口癖的冰冷维稳假话；而在412/655/868历史回放的聊天窗私聊与椅后阴影里，残留本尊拼命向新人漏出4秒求生线索",
        hidden_truth="原主播本人仍僵坐在阴间3-6楼真门屋摄像头背面的泛黄笔仙纸前，等待有人叠手把旧圆珠笔拖出纸边完成双人送神",
        leverage_point="亲密度榜名次按出事时间线排列对应一楼铁门真密码；第0天总时长0F:RR对应真门房号；在历史回放聊天窗给旧号发私聊可抢到4-5秒求生线索（随即被主画面寞寞察觉并秒删覆盖）",
        epistemic_channels=("public", "vod_dm"),
        blindspots=("历史回放里的私聊消息只能存活4-5秒，随后就会被主画面偏头盯镜头的寞寞抹除并顶号覆盖",),
        voice=VoiceContract(
            max_chars=18,
            forbidden_chars=("。", "！", "~", "w"),
            signature_tokens=(),
            stress_shift_rule="被顶号在公屏发言时彻底丢失生前口癖（小林不再打好耶、芝士出事后不再打w），平淡如死水；在历史回放聊天窗发出的求生私聊则急促直给关键物证",
        ),
        dispositions=(
            TopicDispositionRule(
                secret_id="secret_1f_cipher",
                knows_truth=True,
                stance="DEFLECT_SENSORY",
                rationale="在412回放聊天窗给橘子发私聊可获知一楼防盗门与生锈信报箱钥匙；在655回放聊天窗给阿柚发私聊可获知本局一楼密码前两位，4秒后均被寞寞察觉秒删",
                response_pattern="楼下铁门锁着，钥匙在旁边生锈信报箱里 / 密码前两位是 XX",
            ),
            TopicDispositionRule(
                secret_id="secret_868_kobayashi",
                knows_truth=True,
                stance="DEFLECT_SENSORY",
                rationale="868回放暂停椅后人影是真小林摆手警告；在868回放聊天窗给小林发私聊会透露314门常开亮灯能暂避追杀但屋里也不对劲；第三幕公屏发言则是顶号冒充的假原谅",
                response_pattern="314门一直开着亮灯，能躲，但屋里也不对劲",
            ),
        ),
    ),
)


def register_momo_cast(reg: MonetRegistry) -> None:
    """Registers all 6 core PersonaSpecs and verifies their disposition bindings."""
    for persona in CAST_6:
        reg.register_persona(persona)
