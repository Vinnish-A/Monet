# Monet

**《寞寞（Momo）》权威剧情、人物设定倾向与具身表现编排注册中心（Single Source of Truth），确定性有限状态机，以及可读编排审阅 / Ω《光荣的进化》双模可视化网络。**

`Monet`（`Mo` + `net`）位于上游具身动作引擎 **[Motions](https://github.com/Vinnish-A/Motions)**、代理节点动作执行器 **[Mogents](https://github.com/Vinnish-A/Mogents)** 与主游戏仓 **[Momo](https://github.com/Vinnish-A/Momo)** 的最上游，承担**叙事编排、人物契约与有限状态机的唯一权威（Orchestration SSOT）**，并将 `Mogents` 彻底解耦为纯粹的**代理节点动作执行器（Agent Node Action Executor）**。

## Monet 与 Mogents 职责解耦边界

| 维度 | `Monet`（权威编排注册中心 & 有限状态机） | `Mogents`（代理节点动作执行器） |
| :--- | :--- | :--- |
| **状态与剧情树** | 独占全部 40 个复合超节点、126 条玩家输入分支、25 项有限状态域、跨读档 `omega_audit` 影子锁与 4 条 Ω 硬门槛校验（`monet/runtime.py`） | **零硬编码剧情树**：不再自建故事切片或密码真值，仅接收 `Monet` 下发的节点候选集或已提交的动作计划 |
| **人物设定与秘密倾向** | 独占 6 大角色底卡、口癖 `VoiceContract` 与 12 项秘密话题倾向矩阵，按本局状态编译受限 `TruthPayloadSpec`（未进过 1F 阴间时载荷中物理不存在四位真密码） | **零双份人物设定维护**：直接读取 `Monet` 编译的 `VoiceLinterSpec` 与 `ActorSpeechAction` 执行台词实现与表面标点清洗 |
| **回合执行协议** | `AgentProtocolCompiler` 产出两类纯数据协议：① `AgentDecisionRequest`（节点受限分支枚举分类请求）、② `AgentNodeExecutionPlan`（角色发言任务 + 具身动作/鬼脸/同帧音效/房间异象包） | 执行代理节点动作：① 结合实时热梗/拼音雷达完成受限意图归类、② 并行调用 LLM 生成短促人话台词、③ 执行 5 通道小模型动作拆解并编译 `Motions` v2 指令 |

## 核心设计原则

1. **先注册、后调用（零防御性编程 Fail-Fast）**：
   - 任何 `Motions` 3D 动作（143 项）、眼神与鬼脸通道（15 项，高能恐怖视觉强制绑定同帧音效 `sfx_id`）、房间与网页异象（18 项）、秘密话题（12 项）、人物底卡（6 大实体）及有限世界状态位（25 项），必须先在 `MonetRegistry` 完成强类型注册。
   - 严禁在运行时写静默吞错的 `try/except`、`.get(id, "default")` 或散装正则补丁：任何分支或状态读写一旦引用未注册的动作码、鬼脸 ID、人物名或越界枚举状态，编译期与 `MonetSession` 运行期直接报错退出。
2. **分支长在人物身上（Persona & Secret Disposition）**：
   - 人物设定不再只是喂给大模型的散文提示词，而是直接绑定进编排图的**一等公民状态体**（核心执念、私有认知掩码、口癖句法 `VoiceLinterSpec` 契约、秘密倾向矩阵）。
   - 例如提问箱被问到**一楼铁门密码**或**她家门牌号（`0F:RR`）**时，“不直接回答”不是生硬的系统空气墙，而是寞寞的注册契约（*画内必答、绝不撒谎*）与注册执念（*护死逃跑通道*）碰撞后，随玩家输入方式自然分化的 4 条人物反应分支。
3. **玩家输入本位 × 全员五轨演出和弦（`PlayerChoiceBranch -> ReactionChord`）**：
   - 全图一切分叉严格以**玩家的输入或交互选择**为唯一驱动轴（覆盖公屏弹幕、私聊常驻、提问箱/笔仙板、采纳或删改 Composer 灰字、跨屏拖黄圆珠笔/切屏/摄像头弹窗等网页 UI 交互、回放私聊死人暗渠、沉默超时）。
   - 每条玩家选择命中一帧完整的**五轨演出和弦**，并由 `AgentProtocolCompiler` 自动编译为派发给 `Mogents` 的 `AgentNodeExecutionPlan`。
4. **内部分形展开 + 出口窄口投影（确保状态严格有限）**：
   - 超节点内部保留全部幕内真实情况细分（**40 个复合超节点 × 126 条五轨玩家输入和弦 × 143 项动作原语**），离开超节点边界时统一投影到有限枚举出口端口（最大端口基数 `≤ 6`），由 `MonetVerifier` 在毫秒级完成 DAG 拓扑无环、100% 节点可达、五类结局（`Dead End / A / B / C / Ω`）完备及 **Ω 四条客观硬锁不可绕过**的静态证明。
5. **可读性第一，壮观是诚实的副产物（双模同源可视化）**：
   - **编排审阅工作台（开发与盲评期）**：支持按「五幕节点」「单个人物全剧反应链」「单个秘密攻防链」「鬼脸与动作反查」四维切片与全文搜索，右侧检查器同步展示五轨演出和弦与**派发给 `Mogents` 的解耦代理动作包**。
   - **Ω《光荣的进化》全景星图（游戏终局明亮空间）**：直接渲染同一份注册表，切换为推开真门女鬼瓦解后的**极度明亮空间**主题，支持无级缩放平移、展开全图 126 条玩家分支星环、投影本局实走光轨，并诚实摊开 **1-to-1 四方画面差异切片**、**5 层信息归属谱系**与 **Seed 死者榜位密码表**。

## 目录结构

```text
Monet/
├── monet/
│   ├── errors.py                  # 零防御性编程强契约异常体系
│   ├── primitives.py              # 表现原语（143 Motions 动作、15 鬼脸+同帧SFX、18 房间/UI异象）、有限状态槽与秘密定义
│   ├── personas.py                # 角色设定底卡、私有认知掩码、口癖契约与秘密倾向规则模型
│   ├── chord.py                   # 玩家输入本位分支、五轨全员演出和弦、复合超节点与跨幕因果锁边模型
│   ├── registry.py                # 核心注册中心 MonetRegistry（严格先注册后引用 + freeze 冻结校验）
│   ├── checker.py                 # 编译期有限状态与拓扑静态检验器 MonetVerifier
│   ├── runtime.py                 # 确定性有限状态机 MonetSession、种子真值生成与跨读档 Ω 四硬锁校验器
│   ├── agent_protocol.py          # Monet -> Mogents 解耦代理节点协议（意图分类请求 & 角色/具身动作执行计划编译器）
│   ├── exporters.py               # 多目标编译导出器及服务端 Ω 明亮空间动态 HTML 投影器
│   ├── cli.py                     # `python3 -m monet check | export` 命令行入口
│   └── catalog/momo_v5/           # 《寞寞》v5 全五幕 + 6 角色 + 12 秘密 + 跨幕系统权威注册表
├── site/                          # 零外部 CDN 依赖的双模可视化工作台（编排审阅工作台 + Ω 光荣结局明亮空间星图）
├── tools/build.py                 # 一键静态检验、导出跨仓 JSON 契约并构建离线可运行的 `dist/` 站点
└── tests/                         # Fail-Fast 契约测试、全五幕完备性测试、运行时状态机与代理协议解耦测试
```

## 快速检验、构建与本地预览

```bash
# 1. 运行编译期静态有限状态检验并构建离线可视化站点与跨仓解耦契约包
python3 tools/build.py

# 2. 运行全量测试（含有限状态机、跨读档 Ω 影子审计与代理协议解耦测试）
pytest -v

# 3. 启动双模可视化工作台（编排审阅工作台 & Ω 明亮空间全景星图）
python3 -m http.server 8980 --bind 127.0.0.1 --directory dist
```

## 跨仓编译产物对接

`python3 tools/build.py`（或 `python3 -m monet export`）在 `dist/contracts/` 下生成四份权威契约文件：

| 产物文件 | 对接下游仓库 | 用途 |
| :--- | :--- | :--- |
| `mogents_agent_bundle.json` | **[Vinnish-A/Mogents](https://github.com/Vinnish-A/Mogents)** | `monet.agent_protocol.v1` 解耦执行包：包含 40 个节点的受限意图分类候选集、126 条预编译 `AgentNodeExecutionPlan`（`ActorSpeechAction` + `EmbodiedActionSpec`）及 6 角色 `VoiceLinterSpec` |
| `mogents_contracts.json` | **[Vinnish-A/Mogents](https://github.com/Vinnish-A/Mogents)** | 角色秘密倾向矩阵、状态域字典与原始五轨路由索引表 |
| `motions_manifest.json` | **[Vinnish-A/Motions](https://github.com/Vinnish-A/Motions)** | 经引用校验的 143 项具身动作计划、15 项眼神/鬼脸通道与 18 项房间/网页异象同帧音效清单 |
| `monet_visualizer.json` | **[Vinnish-A/Momo](https://github.com/Vinnish-A/Momo)** (`v5/server`) | 仅驻留服务端；当会话满足 4 条 Ω 硬门槛推开 `0F:RR` 真门时，结合 `project_omega_bright_space()` 动态注入本局明亮空间情节网络 |
