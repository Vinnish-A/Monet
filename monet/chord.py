"""Layer 3: Player-input-centric choices, multi-track ReactionChords, Supernodes, and MacroEdges."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

InputChannel = Literal[
    "public",          # 公屏弹幕 / @角色 / 点动作 / 发暗号
    "dm",              # 私聊常驻观众 (27 / 芝士焗饭 / 小满 / 夜航)
    "qbox",            # 主界面常驻匿名提问箱 / 笔仙板
    "composer",        # 采纳或删改输入框 Composer 灰字 / 第1031天抢退格
    "physical_ui",     # 跨屏拖拽旧圆珠笔 / 弹窗遮挡 / 切标签页 / 暂停回放 / 摄像头权限 / 筒子楼交互
    "vod_dm",          # 历史回放聊天窗私聊死人暗渠 (412 / 655 / 868)
    "nickname_gate",   # 入场起名提交与草稿删改
    "silence_timeout", # 玩家选择沉默挂机 / 超时不操作
]

BranchCategory = Literal[
    "omega_pure",        # 零污点、通往 Ω《光荣的进化》的纯净主干选择
    "c_gambit",          # C 线灰色博弈、公证、暗渠或安全屋策略选择
    "diegetic_fallback", # 世界观内化的 Agent 兜底吸收分支（零空气墙、零出戏）
    "curse_trap",        # 犯忌、泄密、误发实弹暗号、夺舍或 Dead End 陷阱分支
]

EdgeKind = Literal[
    "advance",   # 实线主干推进边：驱动章节/拍子游标向前跃迁
    "latch",     # 跨幕因果虚线弦：上游写入的状态锁直接决定下游节点的分支分流
    "interrupt", # 作用域中断跳线：在指定幕次内随时响应犯忌踢出或提前误发暗号
]

DiegeticAttribution = Literal[
    "shell_inertia",     # 第0天原主播躯壳的刷题/喝水/拢发肌肉记忆惯性
    "paper_contract",    # 笔仙纸面铁律与有问必答/手不离笔契约约束
    "active_projection", # 异形心智主动操纵1-to-1投影镜像、跨空间叩指或抹除暗渠
]


@dataclass(frozen=True)
class PlayerInputSpec:
    """Player-centric input trigger defining WHY this branch fires."""

    channel: InputChannel
    intent_id: str
    label: str
    examples: tuple[str, ...]
    target_actor: str = "寞寞"
    touched_secret: str | None = None


@dataclass(frozen=True)
class MomoTrack:
    """Momo's registered embodied, facial, vocal, and Ghost-Pen reaction on a branch."""

    disposition: str
    speech_contract: str
    sample_line: str
    visage_id: str
    motion_code: str
    effectors: tuple[str, ...] = ()
    ghost_pen_next: str = ""
    homotopic_motions: tuple[str, ...] = ()
    allowed_visages: tuple[str, ...] = ()
    mandatory_motion_lock: bool | None = None
    diegetic_attribution: DiegeticAttribution | None = None


@dataclass(frozen=True)
class ActorReaction:
    """Individual choice made by a secondary cast member on the same player input branch."""

    actor_id: str
    channel: Literal["public", "dm", "silent", "offline_exit"]
    choice: str
    line_guide: str = ""
    recall_immediately: bool = False
    system_delete_ms: int | None = None


@dataclass(frozen=True)
class OmegaHonestSlice:
    """Honest runtime audit slice rendered when a player inspects this branch in Ending Ω."""

    viewer_projections_1to1: dict[str, str] = field(default_factory=dict)
    attribution_5layer: tuple[str, ...] = ()
    seed_math_note: str = ""


@dataclass(frozen=True)
class PlayerChoiceBranch:
    """One player-input-driven branch inside a Supernode, binding a complete 5-track ReactionChord."""

    choice_id: str
    category: BranchCategory
    guard: dict[str, tuple[str, ...]]  # state_key -> allowed finite domain values
    player_input: PlayerInputSpec
    momo: MomoTrack
    cast_reactions: tuple[ActorReaction, ...]
    mutations: dict[str, str]          # state_key -> new finite domain value
    exit_port_value: str               # Project onto Supernode's narrow exit port enum
    is_default_absorption: bool = False
    max_self_loops: int | None = None  # Mandatory finite bound if branch loops inside node
    omega_slice: OmegaHonestSlice | None = None


@dataclass(frozen=True)
class SupernodeSpec:
    """Compound hierarchical plot unit encapsulating fine-grained player choices behind a narrow exit port."""

    node_id: str
    act: int                           # 0..5
    lane: int                          # 0..6 parallel swimlane index
    title: str
    subtitle: str
    precondition: dict[str, tuple[str, ...]]
    exit_port_key: str                 # Must match a registered StateVarSpec key
    choices: tuple[PlayerChoiceBranch, ...]
    is_terminal: bool = False
    ending_code: Literal["NONE", "DEAD_END", "A", "B", "C", "OMEGA"] = "NONE"


@dataclass(frozen=True)
class MacroEdgeSpec:
    """Directed structural or cross-act causal link between two registered Supernodes."""

    edge_id: str
    from_node: str
    to_node: str
    kind: EdgeKind
    guard: dict[str, tuple[str, ...]] = field(default_factory=dict)
    causal_label: str = ""
