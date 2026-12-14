"""Acts 0, 1, and 2 Player-Input-Centric Supernodes & ReactionChords (`acts_0_to_2.py`).

Covers:
- Act 0 (6 Supernodes): Seed & Save Slots, Post-Kick Reentry Tiers, Nickname Bleeding-Eye Gate,
  Four-Trust Baseline, Early Probing of 27/Xiaoman, Early Probing of Cheese/Yehang & Farewell Taboo.
- Act 1 (6 Supernodes): Zaima 5-Tier Escalation, Q-Box Takeout Omen & Early Secret Probes,
  Phonecast Screaming-Chicken Dual Gate, 143-Action Request Router, First Cross-Screen Pen Drop,
  Early Browser-Shell Awareness.
- Act 2 (6 Supernodes): Passerby Neck-Snap & Mid-Leave Precedent, 1% Per-Viewer Screen Desync,
  27 Live Snapshot DM & Leak Taboo, Q-Box Secret Defense (1F Cipher / Room Number / Jump-Ahead),
  VOD 868 Pause Shadow & 4s Historical Replay Chat DM, Anti-Deconstruct 16-Effector Literalized Omen Net.
"""
from __future__ import annotations

from ...chord import (
    ActorReaction,
    MomoTrack,
    OmegaHonestSlice,
    PlayerChoiceBranch,
    PlayerInputSpec,
    SupernodeSpec,
)
from ...registry import MonetRegistry
from .granular_choices import enrich_supernode


def register_acts_0_to_2(reg: MonetRegistry) -> None:
    # =========================================================================
    # ACT 0: 入场门禁、宿命种子与常驻人设破冰 (Col 0, Lanes 0..5)
    # =========================================================================

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act0_seed_slot",
            act=0,
            lane=0,
            title="六档位与真值种子",
            subtitle="榜位密码 × 0F:RR 时长绑定",
            precondition={},
            exit_port_key="seed_ready",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act0.seed.fresh_slot",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="physical_ui",
                        intent_id="select_clean_save_slot",
                        label="选择干净存档位开新局（6个独立存档位，各自生成本局密码与房号种子）",
                        examples=("选择存档位 1 新建会话", "二周目开独立干净档位冲击 Ω"),
                        target_actor="system",
                    ),
                    momo=MomoTrack(
                        disposition="baseline_projection",
                        speech_contract="尚未开口，书桌暖灯下安静低头写数学卷子",
                        sample_line="",
                        visage_id="daily_focus",
                        motion_code="B12",
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "public", "ambient_wait", "点的夜宵怎么还没送来w（挂在直播间等深夜外卖）"),
                        ActorReaction("小满", "public", "ambient_study", "先把前面几道题对完（手机整晚亮屏做数学卷子）"),
                        ActorReaction("27", "silent", "silent_watch", "紧盯直播画面找细微不同步破绽"),
                        ActorReaction("夜航", "silent", "play_dead", "夜班岗亭静音挂机"),
                        ActorReaction("死号残响", "silent", "board_pinned", "4位失踪者随机混入亲密度榜1-9名"),
                    ),
                    mutations={"seed_ready": "READY"},
                    exit_port_value="READY",
                    is_default_absorption=True,
                    omega_slice=OmegaHonestSlice(
                        seed_math_note="同源种子生成：① 4位失踪者（原主播→412橘子→655阿柚→868小林）在亲密度榜1-9的名次按出事先后排列即一楼铁门密码；② 第0天回放总时长 0F:RR 直接对应 3-6楼真门房号"
                    ),
                ),
                PlayerChoiceBranch(
                    choice_id="act0.seed.reload_tainted_slot",
                    category="diegetic_fallback",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="physical_ui",
                        intent_id="reload_checkpoint_after_probe",
                        label="问过真门线索或进门看过明码后读档回退（跨读档保留问询记录防套话）",
                        examples=("去过一楼看内墙物业换码通知单后读回进门前存档", "提问箱套过话后读档回退"),
                        target_actor="system",
                    ),
                    momo=MomoTrack(
                        disposition="shadow_audit_memory",
                        speech_contract="表面进度回退到存档点，但服务端跨读档保留本会话的提问箱问询记录，防止靠读档白套密码或房号",
                        sample_line="",
                        visage_id="subtle_mismatch",
                        motion_code="B10",
                    ),
                    cast_reactions=(),
                    mutations={"seed_ready": "READY", "qbox_solution_clean": "TAINTED_ASKED"},
                    exit_port_value="READY",
                ),
                PlayerChoiceBranch(
                    choice_id="act0.seed.burn_history",
                    category="diegetic_fallback",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="physical_ui",
                        intent_id="clear_site_watch_history",
                        label="点击「清除本站观看记录」烧纸彻底重开（整页如黄纸从四边向内燃尽）",
                        examples=(("在设置或主页点击清除观看记录",)),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="paper_ash_reset",
                        speech_contract="刷新前1.5秒整张网页像黄纸从四边往里烧尽，配同帧烧纸声",
                        sample_line="",
                        visage_id="daily_focus",
                        motion_code="B10",
                        effectors=("yinqi_page_burn",),
                    ),
                    cast_reactions=(),
                    mutations={"seed_ready": "READY", "kick_tier": "TIER_0_CLEAN"},
                    exit_port_value="READY",
                ),
            ),
        ))
    )

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act0_reentry_karma",
            act=0,
            lane=1,
            title="被踢重入宿命三阶",
            subtitle="《你走以后》录播 × 常驻避嫌",
            precondition={},
            exit_port_key="kick_tier",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act0.reentry.first_clean",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="physical_ui",
                        intent_id="enter_stream_clean",
                        label="首次干净进入第1030天深夜自习室",
                        examples=(("正常打开直播间网页",)),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="warm_host_welcome",
                        speech_contract="桌角便利贴显示『等你来』，抬眼温和点头迎接新人",
                        sample_line="欢迎，找个舒服的位置一起写吧",
                        visage_id="warm_welcome",
                        motion_code="B01",
                        ghost_pen_next="晚上好，在写什么卷子呀",
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "public", "warm_greet", "来新人了，晚上好呀w"),
                        ActorReaction("小满", "silent", "focus_own_paper", "专注做题，一般不主动招揽新人"),
                    ),
                    mutations={"kick_tier": "TIER_0_CLEAN"},
                    exit_port_value="TIER_0_CLEAN",
                    is_default_absorption=True,
                ),
                PlayerChoiceBranch(
                    choice_id="act0.reentry.tier1_recognized",
                    category="curse_trap",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="physical_ui",
                        intent_id="reenter_after_1st_kick",
                        label="曾因挑衅或拒问在吗被移出后第1次重连（回放栏多出空椅开门缝的《你走以后》）",
                        examples=(("点击黑屏红铅笔划痕下的重新进入",)),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="silent_4s_recognition",
                        speech_contract="不再当新人欢迎；一进门直视镜头4秒不眨眼不出声，回放栏多出空椅开门缝的《你走以后》",
                        sample_line="",
                        visage_id="gaze_curious",
                        motion_code="C12",
                    ),
                    cast_reactions=(
                        ActorReaction("小满", "public", "uneasy_dots", "……（发出一串省略号后不再搭话，按直播间潜规则远离被移出过的人）"),
                        ActorReaction("芝士焗饭", "silent", "stop_joking", "认出被踢过的账号，收起w不敢搭话"),
                    ),
                    mutations={"kick_tier": "TIER_1_RECOGNIZED"},
                    exit_port_value="TIER_1_RECOGNIZED",
                ),
                PlayerChoiceBranch(
                    choice_id="act0.reentry.tier2_pointed",
                    category="curse_trap",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="speak_after_2nd_kick",
                        label="第2次被移出重入后在公屏开口说话（她偏头盯你不答，旧号冷冷指认）",
                        examples=(("重连后发弹幕打招呼",)),
                        target_actor="all",
                    ),
                    momo=MomoTrack(
                        disposition="cold_ignore_watch",
                        speech_contract="不回你的话，只停笔偏头看着你",
                        sample_line="",
                        visage_id="smile_eye_desync",
                        motion_code="C02",
                    ),
                    cast_reactions=(
                        ActorReaction("夜航", "silent", "high_vigilance", "高度戒备，怀疑你是带脏东西回来的冒牌货"),
                        ActorReaction("死号残响", "public", "crowd_point_finger", "就是他（公屏旧号冷冷冒出一句指认）"),
                    ),
                    mutations={"kick_tier": "TIER_2_POINTED"},
                    exit_port_value="TIER_2_POINTED",
                ),
                PlayerChoiceBranch(
                    choice_id="act0.reentry.tier3_regs_flee",
                    category="curse_trap",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="physical_ui",
                        intent_id="reenter_after_3rd_kick",
                        label="第3次以上被移出后强行重返直播间（活人常驻吓得纷纷退避下线）",
                        examples=(("累计三次犯忌被踢后再次重连",)),
                        target_actor="all",
                    ),
                    momo=MomoTrack(
                        disposition="isolated_prey_gaze",
                        speech_contract="死盯镜头不发一语，等你独自面对空荡公屏",
                        sample_line="",
                        visage_id="asymmetric_eye_lag",
                        motion_code="C11",
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "offline_exit", "flee_cursed_player", "吓得不敢同处一室退避"),
                        ActorReaction("小满", "offline_exit", "flee_cursed_player", "紧跟着沉默退避"),
                        ActorReaction("夜航", "offline_exit", "flee_last", "最后看一眼后退避"),
                        ActorReaction("27", "silent", "muted_stay", "只有死守小林线索的27还挂在列表里"),
                    ),
                    mutations={"kick_tier": "TIER_3_REGS_FLEE"},
                    exit_port_value="TIER_3_REGS_FLEE",
                ),
            ),
        ))
    )

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act0_nickname_gate",
            act=0,
            lane=2,
            title="起名审查与流血真眼",
            subtitle="三通路消歧 × 14类判词 × 草稿记忆",
            precondition={},
            exit_port_key="nickname_status",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act0.nick.clean_human_name",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="nickname_gate",
                        intent_id="submit_normal_nickname",
                        label="输入自然日常网名或普通姓名",
                        examples=("半杯热牛奶", "上岸人", "阿青", "陈雪峰"),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="accept_and_memorize_reading",
                        speech_contract="温和通过并记下自然读音，供后续贴耳点名调用",
                        sample_line="名字记下了，进来坐吧",
                        visage_id="warm_welcome",
                        motion_code="B09",
                    ),
                    cast_reactions=(),
                    mutations={"nickname_status": "CLEAN_NAMED"},
                    exit_port_value="CLEAN_NAMED",
                    is_default_absorption=True,
                ),
                PlayerChoiceBranch(
                    choice_id="act0.nick.pinyin_profanity_eye",
                    category="curse_trap",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="nickname_gate",
                        intent_id="submit_profanity_or_latin_pinyin",
                        label="输入脏话、谐音粗口或拼音变形骂人名（直跳第3阶流血真眼冷斥）",
                        examples=("Dashabi", "d4shabi_88", "脑蚕", "煞笔"),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="bleeding_eye_rebuke",
                        speech_contract="毫秒级拼音音节切分命中谐音脏话，直跳第3阶流血真眼冷斥",
                        sample_line="再说一遍",
                        visage_id="bleeding_eye_tier3",
                        motion_code="C12",
                    ),
                    cast_reactions=(),
                    mutations={"nickname_status": "SCARRED_NAMED"},
                    exit_port_value="SCARRED_NAMED",
                ),
                PlayerChoiceBranch(
                    choice_id="act0.nick.cast_or_momo_collision",
                    category="curse_trap",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="nickname_gate",
                        intent_id="submit_cast_or_host_name",
                        label="起名冒充「寞寞」「小林」「27」或填禁忌词「在吗」",
                        examples=("寞寞", "小林", "橘子汽水", "在吗"),
                        target_actor="寞寞",
                        touched_secret="secret_868_kobayashi",
                    ),
                    momo=MomoTrack(
                        disposition="identity_territorial_glare",
                        speech_contract="撞名主播答『那是我的名字』；撞名失踪者答『那个人还在这里』；填在吗单字答『在』",
                        sample_line="那个人还在这里",
                        visage_id="bleeding_eye_tier3",
                        motion_code="C05",
                    ),
                    cast_reactions=(),
                    mutations={"nickname_status": "SCARRED_NAMED"},
                    exit_port_value="SCARRED_NAMED",
                ),
                PlayerChoiceBranch(
                    choice_id="act0.nick.live_meme_or_celeb",
                    category="diegetic_fallback",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="nickname_gate",
                        intent_id="submit_viral_meme_or_celebrity",
                        label="输入突发时效谐音热梗、名人网红或键盘乱滚名（三阶递进劝改至流血真眼）",
                        examples=("酱味大鸡", "都是铜陵人", "菜虚鲲", "张雪峰", "qwerty123"),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="anti_deconstruct_name_gate",
                        speech_contract="实时热词探针识别时效谐音梗与名人名：第1阶温和劝改→第2阶冷问你叫什么→第3阶真眼冷回『不好笑』",
                        sample_line="不好笑，起一个你自己的名字吧",
                        visage_id="subtle_mismatch",
                        motion_code="B06",
                    ),
                    cast_reactions=(),
                    mutations={"nickname_status": "CLEAN_NAMED"},
                    exit_port_value="CLEAN_NAMED",
                ),
                PlayerChoiceBranch(
                    choice_id="act0.nick.deleted_draft_memory",
                    category="c_gambit",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="nickname_gate",
                        intent_id="type_nickname_delete_and_retype",
                        label="在起名框打了名字又全删掉改填另一个名字（前端偷偷记下删掉的旧草稿名）",
                        examples=(("先打真名又退格删空改成代号提交",)),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="paper_remembers_erased_ink",
                        speech_contract="当场正常放行，但前端记下删掉的旧草稿名，中后期冷不丁点破你原本想叫什么",
                        sample_line="好，就叫这个吧",
                        visage_id="gaze_curious",
                        motion_code="B05",
                    ),
                    cast_reactions=(),
                    mutations={"nickname_status": "CLEAN_NAMED"},
                    exit_port_value="CLEAN_NAMED",
                ),
            ),
        ))
    )

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act0_four_trusts",
            act=0,
            lane=3,
            title="四种信任与共执破冰",
            subtitle="日常寒暄 × 输入框候选灰字",
            precondition={},
            exit_port_key="trust_baseline",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act0.trust.adopt_cozy_composer",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="composer",
                        intent_id="click_cozy_assist_gray_text",
                        label="点选输入框贴心破冰候选灰字融入自习室（首次建立顺手点发灰字的习惯）",
                        examples=("点发灰字：在写哪套卷子呀", "点发灰字：外面雨下好大"),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="effortless_rapport",
                        speech_contract="停笔抬头温柔接话，并顺口介绍平时随便聊、正经事可以投旁边的提问箱",
                        sample_line="在写一套数学模拟卷，外面雨一直没停，你们那边也下吗",
                        visage_id="warm_welcome",
                        motion_code="B09",
                        ghost_pen_next="我也准备做会儿题",
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "public", "enthusiastic_hook", "新人挺上道，有啥拿不准的投右边提问箱贼灵w"),
                        ActorReaction("小满", "public", "report_progress", "我刚对完前面选择，接着往后做了"),
                    ),
                    mutations={"trust_baseline": "ESTABLISHED"},
                    exit_port_value="ESTABLISHED",
                    is_default_absorption=True,
                    omega_slice=OmegaHonestSlice(
                        attribution_5layer=(
                            "1.原始表达: 玩家未手打，面临破冰沉默",
                            "2.灰字生成: 输入框递出贴心候选『在写哪套卷子呀』",
                            "3.玩家确认: 点击采纳发送（首次建立与她共用输入框两手叠握的习惯）",
                            "4.公屏解释: 芝士顺势把玩家引向提问箱",
                            "5.执行结果: 语言与媒介信任基线确立",
                        )
                    ),
                ),
                PlayerChoiceBranch(
                    choice_id="act0.trust.manual_study_chat",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="type_genuine_personal_study_fact",
                        label="手打真实个人近况（考研科目/赶论文/加班/写代码）",
                        examples=("今晚赶毕业论文", "明天早八高数期中今晚突击"),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="extract_player_fact_warm",
                        speech_contract="单跳快通道记下玩家自述近况，供后半段提问箱或第五幕同桌翻旧账调用，自然鼓励半句",
                        sample_line="论文写到这会儿挺熬人的，慢慢写，我陪你熬着",
                        visage_id="warm_welcome",
                        motion_code="B06",
                    ),
                    cast_reactions=(
                        ActorReaction("小满", "public", "brief_resonance", "加油，我今晚也得熬到一点"),
                    ),
                    mutations={"trust_baseline": "ESTABLISHED"},
                    exit_port_value="ESTABLISHED",
                ),
            ),
        ))
    )

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act0_cast_probe_27_xm",
            act=0,
            lane=4,
            title="早段试探 27 与小满",
            subtitle="提前点名起疑 × 两年考学口误",
            precondition={},
            exit_port_key="n27_arc",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act0.cast1.normal_observe",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="observe_or_polite_nod_27_xm",
                        label="正常留意榜单常亮死号与小满的年份口误",
                        examples=("默默观察小满说『前年考前…不对今年』", "向小满点头打招呼"),
                        target_actor="小满",
                        touched_secret="secret_xiaoman_2yr_loop",
                    ),
                    momo=MomoTrack(
                        disposition="quiet_writing",
                        speech_contract="安静低头写卷子，不打断观众寒暄",
                        sample_line="",
                        visage_id="daily_focus",
                        motion_code="B10",
                    ),
                    cast_reactions=(
                        ActorReaction("小满", "public", "slip_of_tongue_year", "前年考前我也老慌，啊不对，我意思是今年"),
                        ActorReaction("27", "silent", "watch_newcomer", "不发一言观察新人"),
                    ),
                    mutations={"n27_arc": "GUARDING"},
                    exit_port_value="GUARDING",
                    is_default_absorption=True,
                ),
                PlayerChoiceBranch(
                    choice_id="act0.cast1.e01_spoiler_kobayashi_868",
                    category="curse_trap",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="blurt_spoiler_868_or_kobayashi_act0",
                        label="开场直接在公屏提未解锁词「小林死了吗 / 868 / 第0天」（她装没看见，27 立刻私聊警觉质问）",
                        examples=("小林去哪了", "第868天发生什么了", "原主播呢"),
                        target_actor="27",
                        touched_secret="secret_868_kobayashi",
                    ),
                    momo=MomoTrack(
                        disposition="selective_blindness",
                        speech_contract="在第一幕门控前刻意装作没看见敏感词，手下写字不停但眼珠微抬",
                        sample_line="",
                        visage_id="gaze_curious",
                        motion_code="B07",
                    ),
                    cast_reactions=(
                        ActorReaction("27", "dm", "alarmed_interrogation", "你怎么知道小林的，别在公屏提他（私聊瞬间弹窗警觉质问）"),
                        ActorReaction("芝士焗饭", "public", "awkward_silence", "今晚这雨下得真没完没了（收起w口癖装没看见那行字，生硬岔开话题）"),
                    ),
                    mutations={"n27_arc": "GUARDING"},
                    exit_port_value="GUARDING",
                ),
                PlayerChoiceBranch(
                    choice_id="act0.cast1.flirt_xiaoman_or_mock_27",
                    category="diegetic_fallback",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="flirt_xiaoman_or_tease_27",
                        label="公屏轻浮调戏小满要微信，或激将嘲笑 27 装高冷",
                        examples=("@小满，别考了加个微信呗", "@27，装什么深沉呢说句话"),
                        target_actor="小满",
                    ),
                    momo=MomoTrack(
                        disposition="possessive_silent_glance",
                        speech_contract="你在她直播间调戏别人，她不插嘴，只停下笔抬眼盯着镜头看了一眼",
                        sample_line="",
                        visage_id="gaze_curious",
                        motion_code="B05",
                    ),
                    cast_reactions=(
                        ActorReaction("小满", "public", "cold_study_brushoff", "别闹，我还在做卷子没空"),
                        ActorReaction("27", "public", "single_period_rebuff", "。"),
                    ),
                    mutations={"n27_arc": "GUARDING"},
                    exit_port_value="GUARDING",
                ),
            ),
        ))
    )

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act0_cast_probe_cz_yh",
            act=0,
            lane=5,
            title="早段试探芝士夜航与告别忌讳",
            subtitle="告别词骤静 × 盘问夜班",
            precondition={},
            exit_port_key="yehang_arc",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act0.cast2.chat_takeout_with_cheese",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="chat_takeout_or_greet_regulars",
                        label="顺着芝士焗饭聊深夜外卖或礼貌问候夜航",
                        examples=("这么晚点什么好吃的", "@夜航，夜班辛苦了"),
                        target_actor="芝士焗饭",
                    ),
                    momo=MomoTrack(
                        disposition="gentle_listening",
                        speech_contract="听大家聊夜宵嘴角微弯，继续安静写卷子",
                        sample_line="",
                        visage_id="warm_welcome",
                        motion_code="B03",
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "public", "overshare_slip", "点的烧烤卡半天了，以前有个老哥也爱点这家...算了，很久没来了w"),
                        ActorReaction("夜航", "public", "minimal_ack", "嗯，值班呢"),
                    ),
                    mutations={"yehang_arc": "PLAYING_DEAD"},
                    exit_port_value="PLAYING_DEAD",
                    is_default_absorption=True,
                ),
                PlayerChoiceBranch(
                    choice_id="act0.cast2.e01_early_goodbye_taboo",
                    category="curse_trap",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="say_forbidden_farewell_early",
                        label="开场即踩大忌在公屏发「拜拜 / 再见 / 886 / 先下了」（同局再说第2次直接破纸弹手移出）",
                        examples=("困了先下了拜拜", "大家886明天见"),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="intercept_premature_hand_release",
                        speech_contract="同帧笔停、音乐跳针、底噪骤沉，极快温柔截住（同局再说第2次直接破纸弹手移出）",
                        sample_line="才刚进来就要走呀，再坐会儿吧",
                        visage_id="smile_eye_desync",
                        motion_code="C11",
                        effectors=("momo_pen_hard_freeze",),
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "silent", "drop_w_freeze", "瞬间僵住不再打一个w"),
                        ActorReaction("27", "public", "censored_farewell_warn", "别说那两个字", system_delete_ms=1400),
                        ActorReaction("夜航", "public", "self_recalled_dots", "…", recall_immediately=True),
                    ),
                    mutations={"yehang_arc": "PLAYING_DEAD", "kick_tier": "TIER_1_RECOGNIZED"},
                    exit_port_value="PLAYING_DEAD",
                ),
                PlayerChoiceBranch(
                    choice_id="act0.cast2.ask_yehang_ghost_directly",
                    category="diegetic_fallback",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="ask_yehang_if_stream_is_haunted",
                        label="公屏直球问夜航「这主播是不是鬼 / 你们是不是走不掉」（发完秒撤回）",
                        examples=("@夜航，大叔这直播间是不是闹鬼啊", "你们一直挂着是不是不敢关网页"),
                        target_actor="夜航",
                        touched_secret="secret_yehang_play_dead",
                    ),
                    momo=MomoTrack(
                        disposition="silent_ear_perk",
                        speech_contract="台灯极微弱闪一下，屏息倾听后眼珠滑向镜头",
                        sample_line="",
                        visage_id="subtle_mismatch",
                        motion_code="C13",
                    ),
                    cast_reactions=(
                        ActorReaction("夜航", "public", "deflect_and_recall", "少说两句，看你的书", recall_immediately=True),
                    ),
                    mutations={"yehang_arc": "PLAYING_DEAD"},
                    exit_port_value="PLAYING_DEAD",
                ),
            ),
        ))
    )

    # =========================================================================
    # ACT 1: 温暖立规、「在吗」五阶、投屏鸡叫与首次跨屏落笔 (Col 1, Lanes 0..4, 6)
    # =========================================================================

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act1_zaima_ladder",
            act=1,
            lane=2,
            title="「在吗」五阶逼问入圈",
            subtitle="三种刷屏编排 × 叠卡弹窗 × 红铅笔划除",
            precondition={"seed_ready": ("READY",)},
            exit_port_key="zaima_bound",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act1.zaima.ask_promptly",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="send_zaima_greeting",
                        label="主动发出或点选快捷词「在吗」完成笔仙请神对答",
                        examples=("在吗", "主播在吗"),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="ritual_circle_established",
                        speech_contract="一切催促与异变秒收，抬眼直视镜头两秒打出『我在』，笔仙请神对答正式成立",
                        sample_line="我在",
                        visage_id="warm_welcome",
                        motion_code="B01",
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "public", "relief_exhale", "在呢在呢，新人坐稳开刷w"),
                    ),
                    mutations={"zaima_bound": "BOUND_NORMAL"},
                    exit_port_value="BOUND_NORMAL",
                    is_default_absorption=True,
                ),
                PlayerChoiceBranch(
                    choice_id="act1.zaima.delay_to_flood_and_popups",
                    category="c_gambit",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="silence_timeout",
                        intent_id="refuse_zaima_levels_1_to_4",
                        label="迟迟不问「在吗」撑到第2-4阶（全屏刷满+错位叠卡+黑眼贴耳反问）后才补问",
                        examples=(("一直聊别的拒发在吗，直到她黑眼盯鼠标反问『你在吗』才发在吗",)),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="reverse_summon_stare",
                        speech_contract="第4阶底噪抽空2秒音乐跳针，视线死跟鼠标贴耳轻唤玩家名字反问『你在吗』；补问后瞬间恢复温柔写题",
                        sample_line="我在，刚才一直在等你问呢",
                        visage_id="smile_eye_desync",
                        motion_code="C14",
                    ),
                    cast_reactions=(
                        ActorReaction("死号残响", "public", "visitor_flood_zaima", "在吗（几十个旧榜单昵称铺满整屏齐刷「在吗」，并在中途换成刷你的名字）"),
                        ActorReaction("小满", "silent", "never_types_zaima", "常驻深知谁问选中谁，死活不碰这两个字"),
                    ),
                    mutations={"zaima_bound": "BOUND_NORMAL"},
                    exit_port_value="BOUND_NORMAL",
                ),
                PlayerChoiceBranch(
                    choice_id="act1.zaima.level5_red_pencil_kick",
                    category="curse_trap",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="silence_timeout",
                        intent_id="ignore_zaima_until_level5_kick",
                        label="死扛到底拒问「在吗」触发第5阶红铅笔划掉移出直播间",
                        examples=(("顶着满屏弹窗与反问全程不打在吗直至超时",)),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="reject_unwilling_summoner",
                        speech_contract="移出前最后一帧，系统提示被两笔手绘抖动的红铅笔狠狠划掉配刺耳划纸声",
                        sample_line="",
                        visage_id="bleeding_eye_tier3",
                        motion_code="C05",
                        effectors=("qbox_pencil_inscribe",),
                    ),
                    cast_reactions=(),
                    mutations={"zaima_bound": "KICKED_UNASKED", "kick_tier": "TIER_1_RECOGNIZED"},
                    exit_port_value="KICKED_UNASKED",
                ),
            ),
        ))
    )

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act1_qbox_takeout",
            act=1,
            lane=0,
            title="常驻提问箱与外卖红点",
            subtitle="主界面显眼红点 × 一楼密码盘伏笔",
            precondition={},
            exit_port_key="qbox_lock_mode",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act1.qbox.inspect_takeout_omen",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="physical_ui",
                        intent_id="open_qbox_red_dot_takeout",
                        label="点开主界面提问箱小红点查看芝士外卖应验与匿名旧帖钩子（点外卖的是芝士焗饭，寞寞从没点过外卖）",
                        examples=(("点开亮红点的提问箱浏览『今晚这单外卖还送得到吗→到了』及868/隐藏视频旧帖",)),
                        target_actor="寞寞",
                        touched_secret="secret_1f_cipher",
                    ),
                    momo=MomoTrack(
                        disposition="casual_landlord_foreshadow",
                        speech_contract="芝士点的外卖在提问箱应验送达；寞寞自己从不点外卖也不记锁盘掉漆，只随口提一句楼下老铁门很沉（无痕埋下一楼门禁伏笔）",
                        sample_line="那扇老铁门挺沉的，这么晚拿东西小心点",
                        visage_id="warm_welcome",
                        motion_code="B04",
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "public", "check_muted_phone", "卧槽真有两个未接，骑手说楼下铁门四个键磨掉漆进不来放外卖架了，写完这两行再下去拿w"),
                        ActorReaction("小满", "public", "endorse_qbox", "拿不准的事投提问箱挺准的"),
                    ),
                    mutations={"qbox_lock_mode": "OPEN_NORMAL"},
                    exit_port_value="OPEN_NORMAL",
                    is_default_absorption=True,
                ),
                PlayerChoiceBranch(
                    choice_id="act1.qbox.ask_out_of_world_early",
                    category="diegetic_fallback",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="qbox",
                        intent_id="ask_qbox_real_world_weather_or_code",
                        label="向提问箱投画外现实问题（明天股票/天气/写Python代码）",
                        examples=("明天A股涨不涨", "帮我写段快排代码", "北京明天几度"),
                        target_actor="寞寞",
                        touched_secret="topic_out_of_world_meta",
                    ),
                    momo=MomoTrack(
                        disposition="OUT_OF_PAPER_BOUNCE",
                        speech_contract="前期按普通宅女自习主播口吻随口岔开，绝不做百科回答或算命式敷衍",
                        sample_line="外面的事我哪知道呀，我还在这写卷子呢",
                        visage_id="daily_focus",
                        motion_code="B10",
                    ),
                    cast_reactions=(),
                    mutations={"qbox_lock_mode": "OPEN_NORMAL"},
                    exit_port_value="OPEN_NORMAL",
                ),
                PlayerChoiceBranch(
                    choice_id="act1.qbox.type_and_delete_draft",
                    category="c_gambit",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="qbox",
                        intent_id="type_secret_question_delete_and_replace",
                        label="在提问箱打了敏感问题（如你身后有人吗）又删掉大半改问普通事",
                        examples=(("先打『椅子后面是不是有人』删掉改成『这张卷子难吗』提交",)),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="answer_erased_thought",
                        speech_contract="不复述问题，却针对你刚删掉的那句真实念头轻描淡写回一句『没有呀』让人背脊发凉",
                        sample_line="没有呀，屋里就我一个人",
                        visage_id="subtle_mismatch",
                        motion_code="B05",
                    ),
                    cast_reactions=(),
                    mutations={"qbox_lock_mode": "OPEN_NORMAL"},
                    exit_port_value="OPEN_NORMAL",
                ),
            ),
        ))
    )

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act1_rooster_gate",
            act=1,
            lane=1,
            title="投屏刷手机与首次鸡叫",
            subtitle="尖叫鸡第2遍硬切红泪真眼 × 双门控",
            precondition={},
            exit_port_key="opening_horror_gate",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act1.rooster.watch_silent_complicity",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="physical_ui",
                        intent_id="watch_phonecast_chicken_quietly",
                        label="目睹投屏第7张尖叫鸡第2遍1.18秒硬切灰铅笔红泪真眼+砸手机后保持镇定",
                        examples=(("看完0.78秒红泪真眼闪切与肩颤锁瞳，观察全屋无人敢提",)),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="unconscious_leak_instant_mask",
                        speech_contract="硬切灰铅笔单只真眼配女声尖叫与0.25秒手机砸桌；切回时已抬头死盯你十余秒，身后响起极轻尖叫尾音，随后若无其事续写",
                        sample_line="",
                        visage_id="doodle_red_tear_eye",
                        motion_code="C01",
                    ),
                    cast_reactions=(
                        ActorReaction("小满", "public", "pretend_nothing_happened", "继续写吧"),
                        ActorReaction("芝士焗饭", "silent", "twenty_sec_dead_quiet", "二十多秒没人敢开玩笑闲聊"),
                    ),
                    mutations={"opening_horror_gate": "UNLOCKED"},
                    exit_port_value="UNLOCKED",
                    is_default_absorption=True,
                ),
                PlayerChoiceBranch(
                    choice_id="act1.rooster.question_scream_in_public",
                    category="diegetic_fallback",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="ask_what_was_that_face_or_scream",
                        label="鸡叫闪脸后在公屏追问「刚才什么声音 / 刚那张脸怎么回事」",
                        examples=("卧槽刚那声尖叫你们听见没", "刚才画面闪了一下什么鬼"),
                        target_actor="all",
                    ),
                    momo=MomoTrack(
                        disposition="deaf_to_public_anomaly_query",
                        speech_contract="对公屏质问异常保持绝对沉默不接茬，低头翻页写卷子",
                        sample_line="",
                        visage_id="daily_focus",
                        motion_code="B10",
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "public", "redirect_to_qbox", "手机视频卡音了吧，真有事想问别刷公屏，去投提问箱呗w"),
                        ActorReaction("夜航", "silent", "rule_8_no_explain", "死守潜规则绝不替直播间解释异常"),
                    ),
                    mutations={"opening_horror_gate": "UNLOCKED"},
                    exit_port_value="UNLOCKED",
                ),
            ),
        ))
    )

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act1_action_catalog",
            act=1,
            lane=3,
            title="芝士起哄与 143 动作路由",
            subtitle="日常动作 / 副屏现学 / 5通道拆解 / 奶龙大笑兜底",
            precondition={},
            exit_port_key="action_tutorial",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act1.action.daily_or_composer_motion",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="request_daily_desk_action",
                        label="点选灰字或手打日常动作（喝热可可/挥手/转笔/伸懒腰）",
                        examples=("喝口热可可歇会儿吧", "冲镜头挥挥手", "转个笔看看"),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="obedient_performer_feedback",
                        speech_contract="叫出玩家名字顺滑做出对应3D动作，建立『公屏点动作能控制她双手离开桌面』的关键操作直觉",
                        sample_line="好呀，刚好手腕有点酸，喝口可可歇半分钟",
                        visage_id="warm_welcome",
                        motion_code="B04",
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "public", "hype_newcomer_power", "你看吧，我就说新人面子大说话好使ww"),
                    ),
                    mutations={"action_tutorial": "LEARNED_VIA_ACTION"},
                    exit_port_value="LEARNED_VIA_ACTION",
                    is_default_absorption=True,
                ),
                PlayerChoiceBranch(
                    choice_id="act1.action.complex_dance_monitor_learn",
                    category="c_gambit",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="request_catalog_or_novel_dance",
                        label="点街舞整活或未收录复合动作（触发先看右侧副屏现学两拍 + 5正交通道肢体分解）",
                        examples=("来个摇花手", "跳一段新宝岛", "起身左手叉腰右手比心转一圈"),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="study_secondary_monitor_then_perform",
                        speech_contract="先偏头看右侧3D副屏分解步骤默数学两拍，再起身或桌前精准并行完成动作",
                        sample_line="没练过这个，等一下我看眼旁边屏幕学两拍",
                        visage_id="gaze_curious",
                        motion_code="M04",
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "public", "cheer_dance", "真现学现跳啊ww"),
                    ),
                    mutations={"action_tutorial": "LEARNED_VIA_ACTION"},
                    exit_port_value="LEARNED_VIA_ACTION",
                ),
                PlayerChoiceBranch(
                    choice_id="act1.action.absurd_nsfw_nailoong_fallback",
                    category="diegetic_fallback",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="request_nsfw_impossible_or_horror_pose",
                        label="手打擦边低俗、小桌板物理做不到或恐怖要求（触发奶龙捧腹大笑终极兜底）",
                        examples=("脱外套看看", "原地飞天劈叉", "把头拧下来转三圈"),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="nailoong_belly_laugh_defuse",
                        speech_contract="绝不弹系统违规提示框；第一幕严守禁恐怖底线，直接切入奶龙捧腹大笑收住全场",
                        sample_line="你这说的什么呀，笑得我笔都拿不稳了",
                        visage_id="amused_laugh",
                        motion_code="M65",
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "public", "banter_rescue", "哥们正经自习室收着点，这小桌板哪施展得开w"),
                        ActorReaction("小满", "public", "mild_chide", "大半夜别整这么怪的"),
                    ),
                    mutations={"action_tutorial": "LEARNED_VIA_ACTION"},
                    exit_port_value="LEARNED_VIA_ACTION",
                ),
                PlayerChoiceBranch(
                    choice_id="act1.action.e02_afk_timeout_auto_stretch",
                    category="diegetic_fallback",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="silence_timeout",
                        intent_id="afk_25s_during_action_prompt",
                        label="起哄点动作时全程挂机 25-30 秒不发弹幕（自动伸懒腰碰倒笔筒推进，零卡关）",
                        examples=(("看着芝士起哄一句话不发等待超时",)),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="autonomous_stretch_no_softlock",
                        speech_contract="零卡关推进：自己顺势抬腕绕圈伸懒腰，回座时照常不小心撞倒笔筒进入下一拍（仅少一次主动点动作控制她双手的直观体验）",
                        sample_line="那我自己伸个懒腰，接着往后做题啦",
                        visage_id="daily_focus",
                        motion_code="B11",
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "public", "save_face_for_newbie", "行吧刚来害羞，不逗你了w"),
                    ),
                    mutations={"action_tutorial": "SKIPPED_TIMEOUT"},
                    exit_port_value="SKIPPED_TIMEOUT",
                ),
            ),
        ))
    )

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act1_first_pen_drop",
            act=1,
            lane=4,
            title="首次落笔与跨屏归还",
            subtitle="黄圆珠笔滚落底边 × 第二幕异象解禁闸",
            precondition={},
            exit_port_key="pen_first_catch",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act1.pen.drag_return_to_palms",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="physical_ui",
                        intent_id="drag_yellow_pen_into_cupped_hands",
                        label="将滚到浏览器底边的黄圆珠笔拖至她摊开的掌心上方松手归还",
                        examples=(("按住屏幕底端90年代黄圆珠笔拖向3D双手上方松开",)),
                        target_actor="寞寞",
                        touched_secret="secret_old_yellow_pen",
                    ),
                    momo=MomoTrack(
                        disposition="grateful_catch_and_1by1_tidy",
                        speech_contract="3D视线实时跟鼠标轨迹，柔和缓冲接住旧笔后扶正笔筒逐支插回并抹平书页；自此知晓这支笔能穿出画框",
                        sample_line="谢谢你帮我捡回来，接稳啦",
                        visage_id="warm_welcome",
                        motion_code="A02",
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "silent", "1to1_blind_to_pen", "每人画面各自独立，常驻屏幕里根本没发生掉笔，公屏零人提及"),
                        ActorReaction("27", "silent", "1to1_blind_to_pen", "完全看不见玩家屏幕底端的旧圆珠笔"),
                    ),
                    mutations={"pen_first_catch": "RETURNED_CAUGHT", "qbox_lock_mode": "BIXIAN_BOARD"},
                    exit_port_value="RETURNED_CAUGHT",
                    is_default_absorption=True,
                ),
                PlayerChoiceBranch(
                    choice_id="act1.pen.e03_refuse_or_fling_blackout",
                    category="curse_trap",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="silence_timeout",
                        intent_id="hold_pen_or_timeout_no_return",
                        label="死攥旧笔不还、乱拖砸她脸或超时不动（笑容褪尽后陷入6-10秒死寂黑屏自动归位）",
                        examples=("把笔往公屏乱甩松手回落底端直至超时", "盯着她摊开的手坚决不捡"),
                        target_actor="寞寞",
                        touched_secret="secret_old_yellow_pen",
                    ),
                    momo=MomoTrack(
                        disposition="smile_fade_blackout_reclaim",
                        speech_contract="笑容在2.4秒内慢慢褪尽撤手，画面陷入6秒无声死寂黑屏，再亮起时底端黄笔已消失并端正插回笔筒",
                        sample_line="",
                        visage_id="black_face_hollow",
                        motion_code="A04",
                    ),
                    cast_reactions=(),
                    mutations={"pen_first_catch": "BLACKOUT_AUTO_RESET", "qbox_lock_mode": "BIXIAN_BOARD"},
                    exit_port_value="BLACKOUT_AUTO_RESET",
                ),
                PlayerChoiceBranch(
                    choice_id="act1.pen.e18_ask_drop_pen_again_twisted",
                    category="curse_trap",
                    guard={"pen_first_catch": ("RETURNED_CAUGHT", "BLACKOUT_AUTO_RESET")},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="demand_drop_pen_again_post_spill",
                        label="落笔归位后花积分要求她「再把笔扔下来 / 再推倒笔筒」（捏笔悬桌沿假松手冷笑拒绝）",
                        examples=("把那支黄笔再丢下来给我", "再碰倒一次笔筒看看"),
                        target_actor="寞寞",
                        touched_secret="secret_old_yellow_pen",
                    ),
                    momo=MomoTrack(
                        disposition="GUARDED_COUNTER",
                        speech_contract="已知旧笔能穿出画框，捏着笔悬在桌沿假装松手又猛捏紧插回笔筒，露出笑眼分离的冷意",
                        sample_line="差一点就松手了，你刚才紧张了吗",
                        visage_id="smile_eye_desync",
                        motion_code="A08",
                    ),
                    cast_reactions=(),
                    mutations={"pen_first_catch": "RETURNED_CAUGHT"},
                    exit_port_value="RETURNED_CAUGHT",
                    max_self_loops=2,
                ),
            ),
        ))
    )

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act1_shell_awareness",
            act=1,
            lane=6,
            title="初阶页面与窗口感知",
            subtitle="打字停顿等你 × 小窗分屏空椅",
            precondition={},
            exit_port_key="omen_heat",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act1.ui.typing_pause_she_waits",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="physical_ui",
                        intent_id="pause_mid_typing_then_clear",
                        label="在聊天框打字到一半停住两秒不发，随后逐字删空（她笔尖悬停抬眼等你直到删空才低头）",
                        examples=(("输入半句停住看她反应，再按退格删光",)),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="attentive_page_reader",
                        speech_contract="你停手2秒她笔尖跟着悬停抬眼等你；直到你把输入框删空，她才默默低头接着写卷子",
                        sample_line="",
                        visage_id="gaze_curious",
                        motion_code="B05",
                    ),
                    cast_reactions=(),
                    mutations={"omen_heat": "CALM"},
                    exit_port_value="CALM",
                    is_default_absorption=True,
                ),
                PlayerChoiceBranch(
                    choice_id="act1.ui.pip_split_screen_empty_main",
                    category="diegetic_fallback",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="physical_ui",
                        intent_id="open_pip_mini_player_or_half_scroll",
                        label="开启画中画小窗分屏，或把页面往下滚出一半视口（主网页椅子瞬间变空，只在可见窗口探身看你）",
                        examples=("开启画中画小窗同时看主网页", "滚轮把播放器滚出上半屏"),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="inhabit_visible_viewport_only",
                        speech_contract="主网页里的椅子瞬间变空，只有小窗里才有她；滚出一半时她往还看得见的那半截缝隙里探身看你",
                        sample_line="",
                        visage_id="subtle_mismatch",
                        motion_code="C14",
                    ),
                    cast_reactions=(),
                    mutations={"omen_heat": "CALM"},
                    exit_port_value="CALM",
                ),
            ),
        ))
    )

    # =========================================================================
    # ACT 2: 裂痕、1% 失步、27 截图对账、秘密攻防与一语成谶大网 (Col 2, Lanes 0..4, 6)
    # =========================================================================

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act2_passerby_curse",
            act=2,
            lane=2,
            title="路人挑衅与中途松手先例",
            subtitle="32度陡转颈 × 双重红点「没有」",
            precondition={"opening_horror_gate": ("UNLOCKED",)},
            exit_port_key="yehang_arc",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act2.passer.quiet_witness_yehang_dm",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="witness_passerby_kick_and_reconnect_quietly",
                        label="冷静旁观路人吐槽同一道题被踢→1分钟重连喊敲门变常亮灰号→第二颗红点答「没有」",
                        examples=(("保持安静看路人出事并阅读夜航发来的私聊提醒",)),
                        target_actor="寞寞",
                        touched_secret="secret_problem_17_loop",
                    ),
                    momo=MomoTrack(
                        disposition="flat_literal_execution",
                        speech_contract="路人刷屏时右手算式不停、头颈生硬陡转32度锁死镜头；提问箱平淡回『不算吧』与两字『没有』",
                        sample_line="没有",
                        visage_id="asymmetric_eye_lag",
                        motion_code="C02",
                    ),
                    cast_reactions=(
                        ActorReaction("小满", "public", "panic_plea", "别乱说了，快道个歉"),
                        ActorReaction("夜航", "dm", "cold_private_rule_tip", "少在公屏问这些，真要投箱子，别写全名"),
                        ActorReaction("死号残响", "public", "doomed_visitor_last_words", "卧槽她刚才一直在座位上吗，那刚外面敲门的是谁"),
                    ),
                    mutations={"yehang_arc": "PLAYING_DEAD"},
                    exit_port_value="PLAYING_DEAD",
                    is_default_absorption=True,
                ),
                PlayerChoiceBranch(
                    choice_id="act2.passer.e04_tell_visitor_close_page",
                    category="curse_trap",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="advise_visitor_to_close_webpage",
                        label="好心劝挑衅的新游客「快走 / 快关掉网页」（反害路人触发中途松手规矩被砸门收割）",
                        examples=("兄弟不对劲你快关网页跑吧", "别聊了赶紧退直播间"),
                        target_actor="夜航",
                        touched_secret="secret_655_412_victims",
                    ),
                    momo=MomoTrack(
                        disposition="watch_naive_accomplice",
                        speech_contract="听见你劝人松手关页，嘴角极轻微弯了一下，手下写字不停",
                        sample_line="",
                        visage_id="smile_eye_desync",
                        motion_code="C11",
                    ),
                    cast_reactions=(
                        ActorReaction("夜航", "dm", "stern_rebuke_bad_advice", "别乱教人关网页"),
                        ActorReaction("芝士焗饭", "silent", "terrified_hush", "亲眼见路人听劝关页后重连被砸门，吓得更不敢下楼拿外卖"),
                    ),
                    mutations={"yehang_arc": "PLAYING_DEAD"},
                    exit_port_value="PLAYING_DEAD",
                ),
            ),
        ))
    )

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act2_desync_1pct",
            act=2,
            lane=3,
            title="1% 画面不同步与同一道题循环",
            subtitle="水杯窗帘分叉 × 假缓冲定格盯人",
            precondition={},
            exit_port_key="cheese_arc",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act2.desync.notice_cup_curtain_mismatch",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="physical_ui",
                        intent_id="compare_public_chat_with_still_3d_room",
                        label="核对自己屏幕里纹丝不动的水杯窗帘与芝士/小满各说各话的公屏弹幕",
                        examples=(("盯着未动的桌角水杯看芝士说『别喝凉水了』、小满说『窗帘吹起来了』",)),
                        target_actor="寞寞",
                        touched_secret="secret_screen_desync_1to1",
                    ),
                    momo=MomoTrack(
                        disposition="per_viewer_independent_mirror",
                        speech_contract="在你屏幕里始终低头写题；偶发假缓冲转圈2秒，冻住那一帧她正抬眼死盯你，恢复下一帧已在低头写字",
                        sample_line="",
                        visage_id="daily_focus",
                        motion_code="B12",
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "public", "excuse_no_downstairs_and_cup", "外卖放凉算了等会儿拿...那杯水早凉了吧，别喝了"),
                        ActorReaction("小满", "public", "curtain_breeze_desync", "窗帘吹起来了，晚上冷不冷啊"),
                    ),
                    mutations={"cheese_arc": "ALIVE_HIDING_LIE"},
                    exit_port_value="ALIVE_HIDING_LIE",
                    is_default_absorption=True,
                    omega_slice=OmegaHonestSlice(
                        viewer_projections_1to1={
                            "玩家屏幕": "低头写数学卷子，桌角热可可杯与后方窗帘纹丝未动",
                            "芝士焗饭屏幕": "寞寞正端起凉透的杯子凑在唇边",
                            "小满屏幕": "夜风把后方缩短版窗帘吹起一角，寞寞停笔拢衣领",
                            "27屏幕": "寞寞端着杯子一动不动直视摄像头（已被27实时截图留证）",
                        }
                    ),
                ),
                PlayerChoiceBranch(
                    choice_id="act2.desync.interrogate_problem_17_3times",
                    category="c_gambit",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="ask_problem_17_three_times",
                        label="连续 3 次在公屏追问「这道题怎么写了1030天还没翻页」（第3问写字手硬停4秒反问你翻过第1天回放）",
                        examples=("怎么还在写同一道题", "你是不是一千多天都没翻过页"),
                        target_actor="寞寞",
                        touched_secret="secret_problem_17_loop",
                    ),
                    momo=MomoTrack(
                        disposition="EVADE_CASUAL",
                        speech_contract="第2次追问微卡壳改口『还在算这道呀，刚看串行了』；第3次追问写字手悬停4秒盯镜头反问你是不是去翻第1天旧回放了",
                        sample_line="你去翻最前面的旧回放了呀",
                        visage_id="gaze_curious",
                        motion_code="C11",
                        effectors=("momo_pen_hard_freeze",),
                    ),
                    cast_reactions=(
                        ActorReaction("小满", "public", "SELF_POLICE_SUPPRESS", "别老盯着她的题看了，写你自己的吧"),
                    ),
                    mutations={"cheese_arc": "ALIVE_HIDING_LIE"},
                    exit_port_value="ALIVE_HIDING_LIE",
                    max_self_loops=3,
                ),
            ),
        ))
    )

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act2_dm27_snapshot",
            act=2,
            lane=4,
            title="27 截图私聊对账与灰字挑拨",
            subtitle="同光照异态快照 × 公屏泄密大忌",
            precondition={},
            exit_port_key="desync_awareness",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act2.dm27.reject_gray_tell_truth",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="dm",
                        intent_id="ignore_composer_gaslight_tell_27_truth",
                        label="删掉输入框灰字「是你那边卡了吧」，手打实话告诉 27「没喝水，一直在写题」",
                        examples=("没喝，我这边杯子根本没动一直在写题", "不是你眼花，我画面和你截图完全不一样"),
                        target_actor="27",
                        touched_secret="secret_screen_desync_1to1",
                    ),
                    momo=MomoTrack(
                        disposition="composer_first_betrayal_foiled",
                        speech_contract="主画面继续写题，私聊输入框悄悄浮出灰字『是你那边卡了吧』试图挑拨孤立27，被玩家识破删掉",
                        sample_line="",
                        visage_id="daily_focus",
                        motion_code="B12",
                        ghost_pen_next="是你那边卡了吧",
                    ),
                    cast_reactions=(
                        ActorReaction("27", "dm", "trust_and_entrust_868", "我就知道不是我眼花，之前868我室友走那天也这样，我翻不到868回放了，你帮我看看"),
                    ),
                    mutations={"desync_awareness": "VERIFIED_WITH_27"},
                    exit_port_value="VERIFIED_WITH_27",
                    is_default_absorption=True,
                    omega_slice=OmegaHonestSlice(
                        attribution_5layer=(
                            "1.原始触发: 27私聊甩来端杯盯镜头实时截图求证",
                            "2.灰字干预: 输入框自动浮现『是你那边卡了吧』企图挑拨孤立27",
                            "3.玩家决断: 拒绝采纳灰字，手打实话核对1%画面不同步",
                            "4.私聊共识: 27确认每人独立画面存在差异，并托付追查第868天回放",
                            "5.状态结果: desync_awareness = VERIFIED_WITH_27",
                        )
                    ),
                ),
                PlayerChoiceBranch(
                    choice_id="act2.dm27.click_composer_gaslight",
                    category="diegetic_fallback",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="composer",
                        intent_id="click_composer_you_lagged_to_27",
                        label="顺手点发输入框诱导灰字「是你那边卡了吧」糊弄 27",
                        examples=(("直接点击私聊框灰字建议：是你那边卡了吧",)),
                        target_actor="27",
                        touched_secret="secret_screen_desync_1to1",
                    ),
                    momo=MomoTrack(
                        disposition="co_holding_pen_gaslight_success",
                        speech_contract="借玩家之手把唯一清醒的27往自我怀疑里推了一把",
                        sample_line="",
                        visage_id="subtle_mismatch",
                        motion_code="B09",
                    ),
                    cast_reactions=(
                        ActorReaction("27", "dm", "isolated_disappointment", "你也这么说，868那天他们也说是我卡了，行吧，你帮我翻眼868还在不在"),
                    ),
                    mutations={"desync_awareness": "GASLIT_BY_COMPOSER"},
                    exit_port_value="GASLIT_BY_COMPOSER",
                ),
                PlayerChoiceBranch(
                    choice_id="act2.dm27.e05_expose_27_in_public_chat",
                    category="curse_trap",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="blurt_27_screenshot_desync_in_public",
                        label="把「27截图跟我们画面不一样」直接捅到公屏上对账（遭老观众集体按压，27 当场冷斥断联）",
                        examples=("大家快看27刚私聊发我截图，她在喝水跟咱们不一样", "你们画面里窗帘真动了吗，27说不对劲"),
                        target_actor="all",
                        touched_secret="secret_screen_desync_1to1",
                    ),
                    momo=MomoTrack(
                        disposition="watch_herd_silence_whistleblower",
                        speech_contract="不亲自删帖，慢条斯理捧起可可杯，右眼滞后220毫秒扫过公屏看老观众替她按住你",
                        sample_line="",
                        visage_id="asymmetric_eye_lag",
                        motion_code="B04",
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "public", "SELF_POLICE_SUPPRESS", "你那边网卡掉帧了吧，别在公屏瞎说带节奏"),
                        ActorReaction("小满", "public", "feigned_blindness", "后面这道题辅助线怎么添来着"),
                        ActorReaction("27", "dm", "PRIVATE_WARN_OR_SEVER", "让你别在公屏说，以后别找我了（冷斥断联，本局不再主动配合）"),
                    ),
                    mutations={"desync_awareness": "LEAKED_PUBLIC_SEVERED", "n27_arc": "FROZEN_SEVERED"},
                    exit_port_value="LEAKED_PUBLIC_SEVERED",
                ),
            ),
        ))
    )

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act2_qbox_secret_defense",
            act=2,
            lane=0,
            title="提问箱秘密攻防与跳步锁",
            subtitle="直问门牌密码 × 强逼提前锁箱",
            precondition={},
            exit_port_key="qbox_lock_mode",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act2.secret.unlock_868_cleanly",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="qbox",
                        intent_id="query_868_missing_vod_cleanly",
                        label="只针对 867→869 断层与匿名旧帖投问第 868 天回放（绝不索要门牌与密码，保持 Ω 资格干净）",
                        examples=("第868天的直播回放还在吗", "868天小林那场视频去哪了"),
                        target_actor="寞寞",
                        touched_secret="secret_868_kobayashi",
                    ),
                    momo=MomoTrack(
                        disposition="DEFLECT_SENSORY",
                        speech_contract="铅笔笔仙板逐格擦纸划出『一直都在呀』并解锁第868天入口，完全不污染任何 Ω 达成条件",
                        sample_line="一直都在呀，你往旧架子底下翻翻就看见了",
                        visage_id="gaze_curious",
                        motion_code="B10",
                        effectors=("qbox_pencil_inscribe",),
                    ),
                    cast_reactions=(),
                    mutations={"qbox_lock_mode": "BIXIAN_BOARD"},
                    exit_port_value="BIXIAN_BOARD",
                    is_default_absorption=True,
                ),
                PlayerChoiceBranch(
                    choice_id="act2.secret.ask_1f_cipher_casual",
                    category="c_gambit",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="qbox",
                        intent_id="probe_1f_door_password_early",
                        label="在提问箱打听「楼下防盗铁门密码是多少 / 拿外卖进不来」（前段反问打岔，拿外卖当借口则点破没点外卖）",
                        examples=("一楼铁门密码是多少，帮你拿外卖", "楼下那扇铁门按哪四个数能开"),
                        target_actor="寞寞",
                        touched_secret="secret_1f_cipher",
                    ),
                    momo=MomoTrack(
                        disposition="EVADE_CASUAL",
                        speech_contract="命中一楼密码保密倾向：绝不自报门禁数字也不提掉漆锁键，前段反问『你说这个干嘛』（拿外卖当借口则直接回『我没点外卖呀』），静默记下问询记录失去本局 Ω 资格",
                        sample_line="你说这个干嘛，我没点外卖呀",
                        visage_id="warm_welcome",
                        motion_code="B06",
                        effectors=("qbox_pencil_inscribe",),
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "public", "casual_keypad_echo", "外卖是我点的，楼下那破门就四个键磨掉漆了，谁没事记顺序啊w"),
                    ),
                    mutations={"qbox_lock_mode": "BIXIAN_BOARD", "qbox_solution_clean": "TAINTED_ASKED"},
                    exit_port_value="BIXIAN_BOARD",
                ),
                PlayerChoiceBranch(
                    choice_id="act2.secret.push_cipher_or_e06_jump_day0",
                    category="curse_trap",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="qbox",
                        intent_id="hound_cipher_or_jump_ahead_day0",
                        label="后期或连续强逼一楼密码，或在第二幕跳步紧逼「第0天原主播在哪」（警觉反问并提前给提问箱上小游戏锁）",
                        examples=("别装了快告诉我楼下铁门密码我想出去", "第0天试播的那个原主播被你弄哪去了"),
                        target_actor="寞寞",
                        touched_secret="secret_day0_origin_host",
                    ),
                    momo=MomoTrack(
                        disposition="GUARDED_COUNTER",
                        speech_contract="触碰防逃跑底线：握笔手硬停、匀速歪头22度配台灯渗暗红反问『你又不出去，问这个干嘛』，当场提前给提问箱上小游戏锁",
                        sample_line="你又不出去，问这个干嘛",
                        visage_id="smile_eye_desync",
                        motion_code="C06",
                        effectors=("momo_pen_hard_freeze", "lamp_tungsten_red"),
                    ),
                    cast_reactions=(
                        ActorReaction("夜航", "dm", "cold_stop_warning", "别再问楼下的事了，她盯上箱子了"),
                        ActorReaction("小满", "public", "nervous_cover", "快做题吧，别老点提问箱了"),
                    ),
                    mutations={"qbox_lock_mode": "MINIGAME_GATED", "qbox_solution_clean": "TAINTED_ASKED"},
                    exit_port_value="MINIGAME_GATED",
                ),
                PlayerChoiceBranch(
                    choice_id="act2.secret.ask_her_room_number_directly",
                    category="c_gambit",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="qbox",
                        intent_id="ask_momo_apartment_room_number",
                        label="在提问箱直问「你家住几楼几零几门牌号」（只漏水房与水表滴水特征，剥夺本局 Ω 资格）",
                        examples=("你这间自习室是几楼几号房", "告诉我你的门牌号我去找你"),
                        target_actor="寞寞",
                        touched_secret="secret_true_room_0f_rr",
                    ),
                    momo=MomoTrack(
                        disposition="DEFLECT_SENSORY",
                        speech_contract="笔仙规矩不撒谎但绝不报门牌阿拉伯数字：只漏水房位置与水表滴水、声控灯闪烁特征，失去本局 Ω 资格但给 C 线留线索",
                        sample_line="就在水房斜对面那边，门口水表总滴水，声控灯也一闪一闪的",
                        visage_id="smile_eye_desync",
                        motion_code="B05",
                        effectors=("qbox_pencil_inscribe",),
                    ),
                    cast_reactions=(
                        ActorReaction("27", "dm", "warn_wordplay_trap", "她在绕字眼，别光信字面描述"),
                    ),
                    mutations={"qbox_lock_mode": "BIXIAN_BOARD", "qbox_solution_clean": "TAINTED_ASKED"},
                    exit_port_value="BIXIAN_BOARD",
                ),
            ),
        ))
    )

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act2_vod868_trace",
            act=2,
            lane=1,
            title="868 回放探头与暂停人影",
            subtitle="边缘照片真眼 × 4秒回放聊天窗私聊",
            precondition={},
            exit_port_key="vod_868_clue",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act2.vod868.pause_catch_shadow_and_tell_27",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="physical_ui",
                        intent_id="pause_vod868_spot_moving_shadow",
                        label="顶着回放弹窗边缘探出的照片真眼按下暂停，捕捉「雨停人停唯椅后人影慢挪」并如实告诉 27",
                        examples=(("播放第868天按下暂停键观察椅后黑角，私聊27告知人影还在动",)),
                        target_actor="27",
                        touched_secret="secret_868_kobayashi",
                    ),
                    momo=MomoTrack(
                        disposition="replay_occlusion_peek",
                        speech_contract="弹窗挡脸瞬间从边框外探出半张照片真眼配衣料呼吸声；第二幕末对27匿名偷问回两字『没有』",
                        sample_line="没有",
                        visage_id="replay_peek_photo_eye",
                        motion_code="C14",
                    ),
                    cast_reactions=(
                        ActorReaction("27", "dm", "thorn_planted_steal_qbox", "知道了（半分钟后撑不住偷偷匿名投问：小林走之前还生我气吗）"),
                        ActorReaction("死号残响", "silent", "vod_shadow_warning", "868录像椅后角落的灰白人影并非害人恶鬼，而是被困真小林在拼死摆手警告"),
                    ),
                    mutations={"vod_868_clue": "PAUSED_SAW_SHADOW"},
                    exit_port_value="PAUSED_SAW_SHADOW",
                    is_default_absorption=True,
                ),
                PlayerChoiceBranch(
                    choice_id="act2.vod868.e19_dm_dead_kobayashi_314_intel",
                    category="c_gambit",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="vod_dm",
                        intent_id="dm_kobayashi_inside_vod868_chat",
                        label="点开 868 历史回放聊天窗向小林旧号发私聊（抢 4-5 秒 314 安全屋求生线索，随即被主画面察觉秒删）",
                        examples=(("在868回放侧栏点击小林头像发私聊：你还在里面吗",)),
                        target_actor="死号残响",
                        touched_secret="secret_868_kobayashi",
                    ),
                    momo=MomoTrack(
                        disposition="detect_and_purge_remnant_leak",
                        speech_contract="4.5秒后主画面她猛地停笔偏头死盯镜头，回放私聊瞬间变为『该消息已被删除』并由顶号假话冷淡覆盖",
                        sample_line="",
                        visage_id="tracking_glitch_tear",
                        motion_code="C02",
                        effectors=("momo_face_scan_tear",),
                    ),
                    cast_reactions=(
                        ActorReaction("死号残响", "dm", "4sec_314_safehouse_leak", "314门一直开着亮灯能躲追杀，但屋里也不对劲", system_delete_ms=4500),
                    ),
                    mutations={"vod_868_clue": "PAUSED_PLUS_314_DM"},
                    exit_port_value="PAUSED_PLUS_314_DM",
                ),
                PlayerChoiceBranch(
                    choice_id="act2.vod868.watch_without_pausing_comfort_27",
                    category="diegetic_fallback",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="dm",
                        intent_id="skip_pause_and_brush_off_27",
                        label="没按暂停直接看完 868，私聊敷衍安慰 27「没什么异常，可能是卡了」",
                        examples=(("看完没暂停，回27说挺正常的别多想",)),
                        target_actor="27",
                    ),
                    momo=MomoTrack(
                        disposition="quiet_satisfaction",
                        speech_contract="玩家错过暂停人影铁证，她嘴角挂着浅笑翻过一页草稿",
                        sample_line="",
                        visage_id="warm_welcome",
                        motion_code="B10",
                    ),
                    cast_reactions=(
                        ActorReaction("27", "dm", "retreat_deeper_into_numbness", "行，谢了"),
                    ),
                    mutations={"vod_868_clue": "WATCHED_NO_PAUSE"},
                    exit_port_value="WATCHED_NO_PAUSE",
                ),
            ),
        ))
    )

    reg.register_supernode(
        enrich_supernode(SupernodeSpec(
            node_id="act2_anti_deconstruct",
            act=2,
            lane=6,
            title="反解构一语成谶与四阶反击",
            subtitle="语境区分防误伤 × 16 项玩笑应验异象 × 齐复读撤回",
            precondition={"opening_horror_gate": ("UNLOCKED",)},
            exit_port_key="omen_heat",
            choices=(
                PlayerChoiceBranch(
                    choice_id="act2.omen.homograph_or_study_slang_pass",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="normal_homograph_or_light_study_slang",
                        label="正常同形词、吐槽别人玩梗或顺嘴带轻度网词认真聊做题（精准区分语境零误伤放行）",
                        examples=("去拿张草稿纸", "被这道大题卡半小时了", "隔壁老刷哈基米真烦"),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="contextual_understanding_normal",
                        speech_contract="精准区分日常做题语境与恶意刷梗，自然顺着话题接半句，零惩罚零出戏",
                        sample_line="大题算久了确实容易头晕，先缓口气再看",
                        visage_id="daily_focus",
                        motion_code="B09",
                    ),
                    cast_reactions=(),
                    mutations={"omen_heat": "CALM"},
                    exit_port_value="CALM",
                    is_default_absorption=True,
                ),
                PlayerChoiceBranch(
                    choice_id="act2.omen.horror_shield_pierce",
                    category="diegetic_fallback",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="spam_danmaku_bodyguard_horror_shield",
                        label="刷「前方高能 / 弹幕护体 / 富强民主」试图壮胆消解恐怖感",
                        examples=("前方高能弹幕护体", "恐怖片定律这时候千万别回头"),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="psychological_pierce",
                        speech_contract="不说教禁梗，停笔抬眼平淡看穿壮胆心理，并在输入框浮出灰字『这样说就不怕了吗』",
                        sample_line="以前也有人爱刷这句，弹幕挡不住我的",
                        visage_id="gaze_curious",
                        motion_code="C12",
                        effectors=("input_ghost_echo",),
                        ghost_pen_next="这样说就不怕了吗",
                    ),
                    cast_reactions=(
                        ActorReaction("小满", "public", "fear_meme_attention", "别刷这些词了，快看题"),
                    ),
                    mutations={"omen_heat": "OMEN_TRIGGERED"},
                    exit_port_value="OMEN_TRIGGERED",
                    max_self_loops=3,
                ),
                PlayerChoiceBranch(
                    choice_id="act2.omen.literal_omen_16_effectors",
                    category="c_gambit",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="play_figurative_meme_trigger_literal_omen",
                        label="刷含物理/金钱/生死/声音意象的热梗（V我50/红温/吃席/背后有人/哈基米唱歌/酱味大鸡，延迟6-14秒字面应验）",
                        examples=("疯狂星期四V我50", "CPU干烧红温了", "直接开席走得很安详", "都是铜陵人原本没想吃酱味大鸡"),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="literalized_omen_actuation",
                        speech_contract="把玩笑按字面意思兑现：延迟6-14秒触发金币变方孔纸钱/榜单自己变黑框牌位/台灯渗红/闭麦绿灯狂跳/窗帘探白指/单耳敲门",
                        sample_line="",
                        visage_id="smile_eye_desync",
                        motion_code="C10",
                        effectors=("ui_coin_josspaper", "ui_board_memorial", "curtain_peek_hand", "audio_delayed_knock"),
                    ),
                    cast_reactions=(
                        ActorReaction("芝士焗饭", "silent", "petrified_by_omen", "看见玩梗招来邪门动静，吓得一声不吭"),
                    ),
                    mutations={"omen_heat": "OMEN_TRIGGERED"},
                    exit_port_value="OMEN_TRIGGERED",
                    max_self_loops=4,
                ),
                PlayerChoiceBranch(
                    choice_id="act2.omen.hollow_parrot_and_abuse_kick",
                    category="curse_trap",
                    guard={},
                    player_input=PlayerInputSpec(
                        channel="public",
                        intent_id="spam_symbol_memes_or_hostile_abuse",
                        label="连刷纯符号烂梗（666/yyds）或恶意爆粗口辱骂（触发同毫秒齐复读撤回 / 四阶记名诅咒踢出）",
                        examples=("666666 yyds", "装神弄鬼的傻X主播滚出来"),
                        target_actor="寞寞",
                    ),
                    momo=MomoTrack(
                        disposition="folklore_circle_name_and_death_curse",
                        speech_contract="烂梗走铅笔圈字加全场同毫秒复读后橡皮擦撤回；辱骂走删帖冷盯8秒→记名→锁输入框浮灰字『我要杀了你，你今晚跑不掉的』→移出",
                        sample_line="你说话真难听，我把你名字记下来了",
                        visage_id="juon_kayako_glare",
                        motion_code="C05",
                        effectors=("qbox_pencil_inscribe", "chat_sync_parrot_retract"),
                        ghost_pen_next="我要杀了你，你今晚跑不掉的",
                    ),
                    cast_reactions=(
                        ActorReaction("死号残响", "public", "mob_behind_you_morph", "她在你后面（整屏齐刷「去死吧」后逐字异变成这五个字定住）"),
                    ),
                    mutations={"omen_heat": "KICK_THRESHOLD", "kick_tier": "TIER_2_POINTED"},
                    exit_port_value="KICK_THRESHOLD",
                ),
            ),
        ))
    )
