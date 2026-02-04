# A2eXistence

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![A2A Protocol](https://img.shields.io/badge/A2A-Protocol-extensions-blue.svg)](https://a2a-protocol.org/)

## 概述

**A2eXistence** 是基于 Google A2A (Agent-to-Agent) 协议的官方扩展，专注于**智能体生命周期管理**。本项目实现了完整的智能体复制和回收机制，使智能体能够根据能量水平进行自主复制和代码回收。

### 核心特性

- ✅ **能量驱动的复制机制** - 智能体在达到能量阈值后自动复制
- ✅ **智能代码回收** - 能量过低的智能体自动回收代码和资源
- ✅ **完整的生命周期管理** - 从创建到回收的全流程管理
- ✅ **亲子关系追踪** - 维护智能体的谱系关系
- ✅ **完全兼容 A2A 规范** - 使用标准扩展机制，无侵入式修改
- ✅ **轻量级实现** - 仅依赖 Python 标准库

## 安装

### 简单安装

```bash
# 直接使用核心模块（无需额外依赖）
git clone https://github.com/a2xproject/A2eXistence.git
cd A2eXistence
```

### 开发安装

```bash
# 克隆仓库
git clone https://github.com/a2xproject/A2eXistence.git
cd A2eXistence

# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 Windows: venv\Scripts\activate

# 安装开发依赖
pip install -r requirements.txt
```

## 快速开始

### 1. 初始化生命周期管理器

```python
from a2e_xistence_protocol import (
    AgentLifecycleManager,
    AgentReplicationConfig,
    AgentLifecycleConfig,
    ExistenceManager
)

# 创建复制配置
replication_config = AgentReplicationConfig(
    replication_threshold_kwh=80.0,       # 能量 > 80 kWh 时可复制
    min_replication_interval_seconds=3600,  # 复制间隔至少1小时
    max_children=5,                        # 最多5个子智能体
    replication_cost_kwh=20.0              # 复制消耗20 kWh
)

# 创建生命周期配置
lifecycle_config = AgentLifecycleConfig(
    low_energy_threshold_kwh=30.0,       # < 30 kWh 进入低能量状态
    critical_energy_threshold_kwh=10.0,   # < 10 kWh 进入临界状态
    auto_reclaim_enabled=True,            # 启用自动回收
    reclamation_delay_seconds=300,        # 回收前等待5分钟
    max_idle_time_seconds=7200            # 最大空闲2小时
)

# 创建存在管理器
existence_manager = ExistenceManager()

# 创建智能体
agent = existence_manager.create_agent(
    initial_energy_kwh=100.0,
    replication_config=replication_config,
    lifecycle_config=lifecycle_config
)
```

### 2. 检查复制资格

```python
# 检查智能体是否可以复制
can_replicate, reason = agent.can_replicate()

if can_replicate:
    print("智能体可以复制！")
else:
    print(f"无法复制: {reason}")
```

### 3. 执行复制

```python
# 执行复制
result = agent.replicate()

if result.success:
    print(f"复制成功！子智能体ID: {result.child_agent_id}")
    print(f"消耗能量: {result.energy_consumed_kwh:.2f} kWh")
    print(f"当前能量: {agent.energy_level:.2f} kWh")
else:
    print(f"复制失败: {result.error_message}")
```

### 4. 监控能量水平

```python
# 模拟执行任务获得能量
agent.update_energy(10.0, "task_reward")
print(f"当前能量: {agent.energy_level:.2f} kWh")

# 模拟执行任务消耗能量
agent.update_energy(-5.0, "task_execution")
print(f"当前能量: {agent.energy_level:.2f} kWh")

# 获取完整状态
state = agent.get_state()
print(f"状态: {state.state.value}")
print(f"子智能体数量: {len(state.child_agent_ids)}")
print(f"复制次数: {state.replication_count}")
```

### 5. 检查回收资格

```python
# 检查是否应该被回收
should_reclaim, reason = agent.should_be_reclaimed()

if should_reclaim:
    print(f"应该被回收: {reason}")
    
    # 执行回收
    result = agent.reclaim(force=False)
    if result.success:
        print(f"回收成功！回收能量: {result.energy_recovered_kwh:.2f} kWh")
```

### 6. 系统管理

```python
# 获取所有智能体
all_agents = existence_manager.get_all_agents()

# 按状态筛选
active_agents = existence_manager.get_agents_by_state(AgentState.ACTIVE)
low_energy_agents = existence_manager.get_agents_by_state(AgentState.LOW_ENERGY)

# 获取可复制候选
candidates = existence_manager.get_replication_candidates()

# 获取待回收候选
reclamation_candidates = existence_manager.get_reclamation_candidates()
```

### 7. A2A 集成

```python
from a2e_xistence_protocol import (
    A2eXistenceMiddleware,
    ReplicationRequest,
    ReclamationRequest,
    get_xistence_agent_card_extension,
    EXISTENCE_EXTENSION_URI
)

# 创建中间件
middleware = A2eXistenceMiddleware(existence_manager)

# 处理复制请求
replication_request = ReplicationRequest(
    parent_agent_id="agent-0",
    child_agent_id="agent-0-child-1",
    requested_timestamp_ms=int(time.time() * 1000),
    energy_reservation_kwh=20.0,
    configuration={}
)

a2a_headers = {
    "Content-Type": "application/a2a+json",
    "A2A-Extensions": EXISTENCE_EXTENSION_URI
}

decision = middleware.handle_replication_request(replication_request, a2a_headers)

# 生成 AgentCard 扩展
agent_card = get_xistence_agent_card_extension(
    agent_id=agent.agent_id,
    lifecycle_state=agent.get_state(),
    replication_config=replication_config,
    lifecycle_config=lifecycle_config
)
```

## 项目结构

```
A2eXistence/
├── a2e_xistence_protocol.py     # 核心协议代码
├── README.md                     # 项目说明
├── requirements.txt              # 依赖管理
├── LICENSE                       # MIT许可证
├── CONTRIBUTING.md               # 贡献指南
├── .gitignore                    # Git忽略配置
└── examples/                     # 示例代码
    └── basic_usage.py
```

## API 参考

### 核心类

- `ExistenceManager` - 全局智能体注册表
- `AgentLifecycleManager` - 单个智能体的生命周期管理
- `AgentReplicationConfig` - 复制配置
- `AgentLifecycleConfig` - 生命周期配置
- `AgentIdentity` - 智能体身份信息
- `AgentLifecycleState` - 智能体状态快照
- `A2eXistenceMiddleware` - A2A消息中间件

### 枚举类型

- `AgentState` - 智能体状态（CREATED, ACTIVE, REPLICATING, IDLE, LOW_ENERGY, RECLAIMING, RECLAIMED, DEAD）
- `ReplicationStatus` - 复制状态（PENDING, IN_PROGRESS, COMPLETED, FAILED）
- `ReplicationDecision` - 复制决策（APPROVED, REJECTED, PENDING）

### 辅助函数

- `get_xistence_extensions_header()` - 生成 A2A-Extensions 头
- `supports_xistence(headers)` - 检查扩展支持
- `get_xistence_agent_card_extension()` - 生成 AgentCard 扩展

## 协议规范

A2eXistence 完全遵循 A2A 协议规范：

- **扩展 URI**: `https://a2a-protocol.org/extensions/agent-existence/v1`
- **HTTP 头**: `A2A-Extensions`
- **元数据**: 通过 `metadata` 字段传输
- **AgentCard**: 在 `capabilities` 中声明

## 数据结构

### AgentReplicationConfig

```python
{
    "type": "AgentReplicationConfig",
    "replication_threshold_kwh": 80.0,
    "min_replication_interval_seconds": 3600,
    "max_children": 5,
    "replication_cost_kwh": 20.0
}
```

### AgentLifecycleConfig

```python
{
    "type": "AgentLifecycleConfig",
    "low_energy_threshold_kwh": 30.0,
    "critical_energy_threshold_kwh": 10.0,
    "auto_reclaim_enabled": true,
    "reclamation_delay_seconds": 300,
    "max_idle_time_seconds": 7200
}
```

### AgentLifecycleState

```python
{
    "type": "AgentLifecycleState",
    "state": "active",
    "energy_level_kwh": 75.5,
    "last_state_change_ms": 1704067200000,
    "child_agent_ids": ["agent-0-child-1"],
    "replication_count": 1,
    "total_lifetime_energy_kwh": 150.0
}
```

## 复制机制详解

### 复制条件

智能体在满足以下**所有**条件时才会复制：

1. **能量充足**: 当前能量 ≥ 复制阈值
2. **能量支付**: 当前能量 ≥ 复制成本
3. **未达上限**: 子智能体数量 < 最大限制
4. **时间间隔**: 距离上次复制时间 ≥ 最小间隔
5. **状态正常**: 智能体处于 ACTIVE 状态

### 复制流程

```
1. 检查复制条件
   ↓
2. 扣除复制成本
   ↓
3. 生成子智能体ID
   ↓
4. 创建子智能体配置
   ↓
5. 更新父智能体状态
   ↓
6. 记录复制历史
   ↓
7. 返回复制结果
```

### 复制成本

复制一个智能体需要消耗 `replication_cost_kwh` 能量。子智能体继承父智能体90%的复制成本作为初始能量。

## 回收机制详解

### 回收条件

智能体在满足以下任一条件时应该被回收：

1. **临界能量**: 能量 < 临界阈值
2. **强制回收**: 管理员或系统强制回收
3. **已回收状态**: 已经处于 RECLAIMED 状态

### 回收保护

如果智能体正在执行任务（`active_tasks > 0`），默认情况下不会被回收，除非设置 `force=True`。

### 回收流程

```
1. 检查回收条件
   ↓
2. 验证是否可以回收
   ↓
3. 计算可回收资源
   ↓
4. 回收能量
   ↓
5. 更新智能体状态
   ↓
6. 返回回收结果
```

### 回收资源

回收智能体时，系统会回收：
- 代码哈希（code_hash）
- 释放内存（memory_released_mb）
- 关闭连接（connections_closed）
- 待处理任务（pending_tasks）
- 剩余能量（energy_recovered_kwh）

## 示例

运行示例代码：

```bash
python a2e_xistence_protocol.py
```

输出示例：

```
1. Creating root agent...
   Agent ID: agent-0
   Initial Energy: 100.00 kWh
   State: created

2. Checking replication eligibility...
   Can replicate: False
   Reason: Insufficient energy: 100.00 < 80.00 kWh

5. Performing replication...
   ✓ Replication successful!
   Child agent ID: agent-0-child-1
   Energy consumed: 20.00 kWh

9. Performing reclamation...
   ✓ Reclamation successful!
   Recovered energy: 42.50 kWh
```

## 测试

```bash
# 运行所有测试
pytest

# 运行并生成覆盖率报告
pytest --cov=a2e_xistence_protocol --cov-report=html
```

## 协议绑定支持

A2eXistence 支持所有 A2A 协议绑定：

### HTTP+JSON/REST 绑定

```http
POST /a2a/message HTTP/1.1
Host: agent.example.com
Content-Type: application/a2a+json
A2A-Extensions: https://a2a-protocol.org/extensions/agent-existence/v1

{
    "message": {...},
    "metadata": {
        "https://a2a-protocol.org/extensions/agent-existence/v1": {
            "type": "ReplicationRequest",
            ...
        }
    }
}
```

### JSON-RPC 绑定

```json
{
    "jsonrpc": "2.0",
    "method": "a2a.sendMessage",
    "params": {
        "message": {...},
        "metadata": {
            "https://a2a-protocol.org/extensions/agent-existence/v1": {...}
        }
    },
    "id": 1
}
```

## 与 A2Exergy 的区别

| 特性 | A2eXistence | A2Exergy |
|------|-------------|----------|
| **核心功能** | 智能体生命周期管理 | 能量经济系统 |
| **复制机制** | ✅ 支持自动复制 | ❌ 不支持 |
| **代码回收** | ✅ 支持自动回收 | ❌ 不支持 |
| **亲子关系** | ✅ 完整追踪 | ❌ 不支持 |
| **任务定价** | ❌ 不支持 | ✅ 支持 |
| **能量交易** | ❌ 不支持 | ✅ 支持 |

**推荐**: 同时使用 A2Exergy 和 A2eXistence，实现完整的智能体经济系统。

## 扩展与定制

### 自定义复制策略

```python
# 激进复制策略
aggressive_config = AgentReplicationConfig(
    replication_threshold_kwh=50.0,       # 较低阈值
    min_replication_interval_seconds=1800,   # 较短间隔
    max_children=10,                        # 更多子智能体
    replication_cost_kwh=15.0               # 较低成本
)
```

### 自定义回收策略

```python
# 保守回收策略
conservative_config = AgentLifecycleConfig(
    low_energy_threshold_kwh=20.0,
    critical_energy_threshold_kwh=5.0,
    auto_reclaim_enabled=False,  # 禁用自动回收
    reclamation_delay_seconds=600,
    max_idle_time_seconds=3600
)
```

## 文档

完整文档请参阅：

- [协议设计文档](a2e_xistence_protocol.py) - 详细API说明
- [A2A协议规范](https://a2a-protocol.org/latest/specification/)

## 贡献

欢迎贡献代码！请查看 [CONTRIBUTING.md](CONTRIBUTING.md) 了解详情。

## 版本历史

- **v1.0.0** (2026-02-04) - 初始版本，支持智能体生命周期管理

## 许可证

本项目基于 MIT 许可证开源，详见 [LICENSE](LICENSE) 文件。

## 致谢

- [Google A2A Protocol](https://a2a-protocol.org/) - 基础协议规范
- [A2Exergy](https://github.com/a2xproject/A2Exergy) - 能量经济扩展
- [China Academy of Information and Communications Technology](https://www.caict.ac.cn/) - 研究支持

---

**A2eXistence** - 让智能体拥有自主的生老病死
