"""
A2eXistence Protocol Extension
==============================

A2A Protocol Extension for Agent Lifecycle Management

Extension URI: https://a2a-protocol.org/extensions/agent-existence/v1

This module provides A2A extension that enables agent replication
and code reclamation based on energy levels.

Key Features:
- Energy-based agent replication
- Automatic code reclamation for low-energy agents
- Lifecycle state management
- Parent-child agent relationships
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Set
from enum import Enum
import json
import time
import uuid
from abc import ABC, abstractmethod


# ============================================================================
# A2A Extension Declaration - Section 4.6.1
# ============================================================================

EXISTENCE_EXTENSION_URI = "https://a2a-protocol.org/extensions/agent-existence/v1"
A2A_EXTENSIONS_HEADER = "A2A-Extensions"


def get_xistence_extensions_header() -> str:
    """Returns the A2A-Extensions header value for A2eXistence support."""
    return EXISTENCE_EXTENSION_URI


def parse_extensions_header(header_value: str) -> List[str]:
    """Parses A2A-Extensions header into a list of extension URIs."""
    if not header_value:
        return []
    return [uri.strip() for uri in header_value.split(",") if uri.strip()]


def supports_xistence(headers: Dict[str, str]) -> bool:
    """Checks if A2eXistence extension is supported based on A2A-Extensions header."""
    extensions_header = headers.get(A2A_EXTENSIONS_HEADER, "")
    extensions = parse_extensions_header(extensions_header)
    return EXISTENCE_EXTENSION_URI in extensions


# ============================================================================
# Lifecycle States - Section 3.2.5 (Metadata)
# ============================================================================

class AgentState(Enum):
    """Agent lifecycle states."""
    CREATED = "created"
    ACTIVE = "active"
    REPLICATING = "replicating"
    IDLE = "idle"
    LOW_ENERGY = "low_energy"
    RECLAIMING = "reclaiming"
    RECLAIMED = "reclaimed"
    DEAD = "dead"


class ReplicationStatus(Enum):
    """Status of agent replication process."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


# ============================================================================
# Core Data Structures
# ============================================================================

@dataclass
class AgentReplicationConfig:
    """Configuration for agent replication behavior."""
    replication_threshold_kwh: float  # Energy threshold to trigger replication
    min_replication_interval_seconds: int  # Minimum time between replications
    max_children: int  # Maximum number of child agents
    replication_cost_kwh: float  # Energy cost to create a child agent

    def to_metadata_dict(self) -> Dict[str, Any]:
        """Convert to A2A metadata dictionary structure."""
        return {
            EXISTENCE_EXTENSION_URI: {
                "type": "AgentReplicationConfig",
                "replication_threshold_kwh": self.replication_threshold_kwh,
                "min_replication_interval_seconds": self.min_replication_interval_seconds,
                "max_children": self.max_children,
                "replication_cost_kwh": self.replication_cost_kwh
            }
        }


@dataclass
class AgentLifecycleConfig:
    """Configuration for agent lifecycle management."""
    low_energy_threshold_kwh: float  # Threshold for low energy state
    critical_energy_threshold_kwh: float  # Threshold for critical state
    auto_reclaim_enabled: bool  # Whether to auto-reclaim low-energy agents
    reclamation_delay_seconds: int  # Delay before code reclamation
    max_idle_time_seconds: int  # Maximum idle time before recycling

    def to_metadata_dict(self) -> Dict[str, Any]:
        """Convert to A2A metadata dictionary structure."""
        return {
            EXISTENCE_EXTENSION_URI: {
                "type": "AgentLifecycleConfig",
                "low_energy_threshold_kwh": self.low_energy_threshold_kwh,
                "critical_energy_threshold_kwh": self.critical_energy_threshold_kwh,
                "auto_reclaim_enabled": self.auto_reclaim_enabled,
                "reclamation_delay_seconds": self.reclamation_delay_seconds,
                "max_idle_time_seconds": self.max_idle_time_seconds
            }
        }


@dataclass
class AgentIdentity:
    """Agent identity and lineage information."""
    agent_id: str  # Unique agent identifier
    parent_agent_id: Optional[str]  # Parent agent ID (None for root agents)
    generation: int  # Generation number (0 for root)
    creation_timestamp_ms: int  # Creation time
    replication_history: List[Dict[str, Any]]  # History of replications

    def to_metadata_dict(self) -> Dict[str, Any]:
        """Convert to A2A metadata dictionary structure."""
        return {
            EXISTENCE_EXTENSION_URI: {
                "type": "AgentIdentity",
                "agent_id": self.agent_id,
                "parent_agent_id": self.parent_agent_id,
                "generation": self.generation,
                "creation_timestamp_ms": self.creation_timestamp_ms,
                "replication_history": self.replication_history
            }
        }


@dataclass
class AgentLifecycleState:
    """Current state of agent lifecycle."""
    state: AgentState
    energy_level_kwh: float
    last_state_change_ms: int
    child_agent_ids: List[str]
    replication_count: int
    total_lifetime_energy_kwh: float

    def to_metadata_dict(self) -> Dict[str, Any]:
        """Convert to A2A metadata dictionary structure."""
        return {
            EXISTENCE_EXTENSION_URI: {
                "type": "AgentLifecycleState",
                "state": self.state.value,
                "energy_level_kwh": self.energy_level_kwh,
                "last_state_change_ms": self.last_state_change_ms,
                "child_agent_ids": self.child_agent_ids,
                "replication_count": self.replication_count,
                "total_lifetime_energy_kwh": self.total_lifetime_energy_kwh
            }
        }


@dataclass
class ReplicationRequest:
    """Request to replicate an agent."""
    parent_agent_id: str
    child_agent_id: str
    requested_timestamp_ms: int
    energy_reservation_kwh: float
    configuration: Dict[str, Any]

    def to_metadata_dict(self) -> Dict[str, Any]:
        """Convert to A2A metadata dictionary structure."""
        return {
            EXISTENCE_EXTENSION_URI: {
                "type": "ReplicationRequest",
                "parent_agent_id": self.parent_agent_id,
                "child_agent_id": self.child_agent_id,
                "requested_timestamp_ms": self.requested_timestamp_ms,
                "energy_reservation_kwh": self.energy_reservation_kwh,
                "configuration": self.configuration
            }
        }


@dataclass
class ReplicationResult:
    """Result of an agent replication attempt."""
    success: bool
    child_agent_id: Optional[str]
    energy_consumed_kwh: float
    error_message: Optional[str]
    child_configuration: Optional[Dict[str, Any]]

    def to_metadata_dict(self) -> Dict[str, Any]:
        """Convert to A2A metadata dictionary structure."""
        return {
            EXISTENCE_EXTENSION_URI: {
                "type": "ReplicationResult",
                "success": self.success,
                "child_agent_id": self.child_agent_id,
                "energy_consumed_kwh": self.energy_consumed_kwh,
                "error_message": self.error_message,
                "child_configuration": self.child_configuration
            }
        }


@dataclass
class ReclamationRequest:
    """Request to reclaim an agent's code/resources."""
    agent_id: str
    reason: str  # e.g., "low_energy", "timeout", "manual"
    force: bool  # Force reclamation even if agent is active
    reclamation_timestamp_ms: int

    def to_metadata_dict(self) -> Dict[str, Any]:
        """Convert to A2A metadata dictionary structure."""
        return {
            EXISTENCE_EXTENSION_URI: {
                "type": "ReclamationRequest",
                "agent_id": self.agent_id,
                "reason": self.reason,
                "force": self.force,
                "reclamation_timestamp_ms": self.reclamation_timestamp_ms
            }
        }


@dataclass
class ReclamationResult:
    """Result of an agent reclamation attempt."""
    success: bool
    reclaimed_agent_id: str
    reclaimed_resources: Dict[str, Any]
    energy_recovered_kwh: float
    error_message: Optional[str]

    def to_metadata_dict(self) -> Dict[str, Any]:
        """Convert to A2A metadata dictionary structure."""
        return {
            EXISTENCE_EXTENSION_URI: {
                "type": "ReclamationResult",
                "success": self.success,
                "reclaimed_agent_id": self.reclaimed_agent_id,
                "reclaimed_resources": self.reclaimed_resources,
                "energy_recovered_kwh": self.energy_recovered_kwh,
                "error_message": self.error_message
            }
        }


# ============================================================================
# A2A Extension Capability Declaration - Section 4.4.3
# ============================================================================

@dataclass
class ExistenceCapability:
    """A2A Extension Capability Declaration for A2eXistence."""
    uri: str = EXISTENCE_EXTENSION_URI
    version: str = "v1"
    name: str = "agent-existence"
    description: str = "Agent lifecycle management with replication and reclamation"
    supported_features: List[str] = field(default_factory=lambda: [
        "agent-replication",
        "lifecycle-management",
        "code-reclamation",
        "parent-child-relationships",
        "energy-thresholds"
    ])

    def to_capability_dict(self) -> Dict[str, Any]:
        """Convert to A2A AgentCapabilities format."""
        return {
            "extension": {
                "uri": self.uri,
                "version": self.version,
                "name": self.name,
                "description": self.description,
                "supported_features": self.supported_features
            }
        }


# ============================================================================
# Agent Lifecycle Manager
# ============================================================================

class AgentLifecycleManager:
    """
    Manages agent lifecycle including replication and reclamation.

    Implements energy-based lifecycle management for A2A agents:
    - Monitors energy levels
    - Triggers replication when thresholds are met
    - Handles code reclamation for low-energy agents
    - Maintains parent-child relationships
    """

    def __init__(self, agent_id: str,
                 initial_energy_kwh: float,
                 replication_config: AgentReplicationConfig,
                 lifecycle_config: AgentLifecycleConfig):
        self.agent_id = agent_id
        self.energy_level = initial_energy_kwh

        # Configuration
        self.replication_config = replication_config
        self.lifecycle_config = lifecycle_config

        # Identity
        self.identity = AgentIdentity(
            agent_id=agent_id,
            parent_agent_id=None,
            generation=0,
            creation_timestamp_ms=int(time.time() * 1000),
            replication_history=[]
        )

        # State
        self.state = AgentState.CREATED
        self.last_state_change = int(time.time() * 1000)
        self.child_agents: List[str] = []
        self.replication_count = 0
        self.total_lifetime_energy = 0.0
        self.last_replication_time = 0

        # Resource tracking
        self.active_tasks = 0
        self.idle_time_seconds = 0

    def get_state(self) -> AgentLifecycleState:
        """Get current lifecycle state."""
        return AgentLifecycleState(
            state=self.state,
            energy_level_kwh=self.energy_level,
            last_state_change_ms=self.last_state_change,
            child_agent_ids=self.child_agents.copy(),
            replication_count=self.replication_count,
            total_lifetime_energy_kwh=self.total_lifetime_energy
        )

    def update_energy(self, delta_kwh: float, reason: str = "task_execution") -> None:
        """Update agent energy level."""
        self.energy_level += delta_kwh
        self.total_lifetime_energy += max(0, delta_kwh)
        self._check_energy_thresholds()

    def _check_energy_thresholds(self) -> None:
        """Check and update state based on energy thresholds."""
        previous_state = self.state

        if self.energy_level >= self.lifecycle_config.low_energy_threshold_kwh:
            if self.state in [AgentState.LOW_ENERGY, AgentState.RECLAIMING]:
                self.state = AgentState.ACTIVE
        elif self.energy_level >= self.lifecycle_config.critical_energy_threshold_kwh:
            if self.state == AgentState.ACTIVE:
                self.state = AgentState.LOW_ENERGY
        else:
            if self.lifecycle_config.auto_reclaim_enabled:
                self.state = AgentState.RECLAIMING
            else:
                self.state = AgentState.LOW_ENERGY

        if self.state != previous_state:
            self.last_state_change = int(time.time() * 1000)

    def can_replicate(self) -> tuple[bool, Optional[str]]:
        """
        Check if agent can replicate.

        Returns:
            (can_replicate, reason_if_not)
        """
        # Check energy threshold
        if self.energy_level < self.replication_config.replication_threshold_kwh:
            return False, f"Insufficient energy: {self.energy_level:.2f} < {self.replication_config.replication_threshold_kwh:.2f} kWh"

        # Check replication cost
        if self.energy_level < self.replication_config.replication_cost_kwh:
            return False, f"Insufficient energy for replication cost: {self.energy_level:.2f} < {self.replication_config.replication_cost_kwh:.2f} kWh"

        # Check child limit
        if len(self.child_agents) >= self.replication_config.max_children:
            return False, f"Maximum children reached: {self.replication_config.max_children}"

        # Check time interval
        current_time = int(time.time())
        if current_time - self.last_replication_time < self.replication_config.min_replication_interval_seconds:
            return False, "Minimum replication interval not met"

        # Check state
        if self.state != AgentState.ACTIVE:
            return False, f"Agent not in ACTIVE state: {self.state.value}"

        return True, None

    def replicate(self) -> ReplicationResult:
        """
        Attempt to replicate the agent.

        Returns:
            ReplicationResult indicating success or failure
        """
        can_replicate, reason = self.can_replicate()

        if not can_replicate:
            return ReplicationResult(
                success=False,
                child_agent_id=None,
                energy_consumed_kwh=0.0,
                error_message=reason,
                child_configuration=None
            )

        # Deduct replication cost
        self.energy_level -= self.replication_config.replication_cost_kwh
        self.last_replication_time = int(time.time())

        # Generate child agent ID
        child_agent_id = f"{self.agent_id}-child-{len(self.child_agents) + 1}"

        # Create child configuration
        child_config = {
            "parent_agent_id": self.agent_id,
            "generation": self.identity.generation + 1,
            "initial_energy_kwh": self.replication_config.replication_cost_kwh * 0.9,  # Child gets 90% of cost
            "replication_config": self.replication_config.to_metadata_dict(),
            "lifecycle_config": self.lifecycle_config.to_metadata_dict()
        }

        # Update parent state
        self.state = AgentState.REPLICATING
        self.last_state_change = int(time.time() * 1000)
        self.child_agents.append(child_agent_id)
        self.replication_count += 1

        # Record in history
        self.identity.replication_history.append({
            "child_agent_id": child_agent_id,
            "timestamp_ms": int(time.time() * 1000),
            "energy_invested_kwh": self.replication_config.replication_cost_kwh
        })

        # Return to active state
        self.state = AgentState.ACTIVE
        self.last_state_change = int(time.time() * 1000)

        return ReplicationResult(
            success=True,
            child_agent_id=child_agent_id,
            energy_consumed_kwh=self.replication_config.replication_cost_kwh,
            error_message=None,
            child_configuration=child_config
        )

    def should_be_reclaimed(self) -> tuple[bool, Optional[str]]:
        """
        Check if agent should be reclaimed.

        Returns:
            (should_reclaim, reason)
        """
        if self.state == AgentState.RECLAIMED:
            return True, "Already reclaimed"

        if self.state == AgentState.DEAD:
            return True, "Agent is dead"

        if self.energy_level < self.lifecycle_config.critical_energy_threshold_kwh:
            return True, f"Critical energy level: {self.energy_level:.2f} < {self.lifecycle_config.critical_energy_threshold_kwh:.2f} kWh"

        if self.active_tasks > 0:
            return False, "Agent has active tasks"

        return False, None

    def reclaim(self, force: bool = False) -> ReclamationResult:
        """
        Reclaim the agent's code and resources.

        Args:
            force: Force reclamation even if agent is active

        Returns:
            ReclamationResult with details
        """
        should_reclaim, reason = self.should_be_reclaimed()

        if not force and not should_reclaim:
            return ReclamationResult(
                success=False,
                reclaimed_agent_id=self.agent_id,
                reclaimed_resources={},
                energy_recovered_kwh=0.0,
                error_message=f"Agent cannot be reclaimed: {reason}"
            )

        # Calculate resources to reclaim
        reclaimed_resources = {
            "code_hash": hash(self.agent_id),
            "memory_released_mb": 256,  # Example value
            "connections_closed": len(self.child_agents),
            "pending_tasks": self.active_tasks
        }

        # Recover energy from unspent allocations
        energy_recovered = self.energy_level

        # Update state
        previous_state = self.state
        self.state = AgentState.RECLAIMED
        self.last_state_change = int(time.time() * 1000)

        return ReclamationResult(
            success=True,
            reclaimed_agent_id=self.agent_id,
            reclaimed_resources=reclaimed_resources,
            energy_recovered_kwh=energy_recovered,
            error_message=None
        )


# ============================================================================
# Existence Manager - Registry of All Agents
# ============================================================================

class ExistenceManager:
    """
    Global manager for all agents in the system.

    Maintains a registry of all agents and handles:
    - Agent registration
    - Global replication coordination
    - Global reclamation coordination
    - Energy distribution
    """

    def __init__(self):
        self.agents: Dict[str, AgentLifecycleManager] = {}
        self.agent_counter = 0

    def create_agent(self,
                    initial_energy_kwh: float,
                    replication_config: AgentReplicationConfig,
                    lifecycle_config: AgentLifecycleConfig) -> AgentLifecycleManager:
        """Create a new root agent."""
        agent_id = f"agent-{self.agent_counter}"
        self.agent_counter += 1

        agent = AgentLifecycleManager(
            agent_id=agent_id,
            initial_energy_kwh=initial_energy_kwh,
            replication_config=replication_config,
            lifecycle_config=lifecycle_config
        )

        self.agents[agent_id] = agent
        return agent

    def get_agent(self, agent_id: str) -> Optional[AgentLifecycleManager]:
        """Get an agent by ID."""
        return self.agents.get(agent_id)

    def register_agent(self, agent: AgentLifecycleManager) -> None:
        """Register an existing agent."""
        self.agents[agent.agent_id] = agent

    def unregister_agent(self, agent_id: str) -> Optional[AgentLifecycleManager]:
        """Unregister an agent."""
        return self.agents.pop(agent_id, None)

    def get_all_agents(self) -> List[AgentLifecycleManager]:
        """Get all registered agents."""
        return list(self.agents.values())

    def get_agents_by_state(self, state: AgentState) -> List[AgentLifecycleManager]:
        """Get all agents in a specific state."""
        return [agent for agent in self.agents.values() if agent.state == state]

    def get_replication_candidates(self) -> List[AgentLifecycleManager]:
        """Get all agents eligible for replication."""
        candidates = []
        for agent in self.agents.values():
            can_rep, _ = agent.can_replicate()
            if can_rep:
                candidates.append(agent)
        return candidates

    def get_reclamation_candidates(self) -> List[AgentLifecycleManager]:
        """Get all agents eligible for reclamation."""
        candidates = []
        for agent in self.agents.values():
            should_recl, _ = agent.should_be_reclaimed()
            if should_recl:
                candidates.append(agent)
        return candidates


# ============================================================================
# A2A Message Handlers
# ============================================================================

class ReplicationDecision(Enum):
    """Result of replication decision."""
    APPROVED = "approved"
    REJECTED = "rejected"
    PENDING = "pending"


@dataclass
class ReplicationDecisionResult:
    """Result of replication request evaluation."""
    decision: ReplicationDecision
    reason: Optional[str]
    metadata: Optional[Dict[str, Any]]


class A2eXistenceMiddleware:
    """
    Middleware for handling A2A messages with A2eXistence extension.

    Processes replication and reclamation requests,
    coordinates agent lifecycle events.
    """

    def __init__(self, existence_manager: ExistenceManager):
        self.existence_manager = existence_manager

    def handle_replication_request(self,
                                   request: ReplicationRequest,
                                   a2a_headers: Dict[str, str]) -> ReplicationDecisionResult:
        """
        Handle an agent replication request.

        Evaluates whether the replication should be approved
        based on system state and policies.
        """
        # Check if extension is supported
        if not supports_xistence(a2a_headers):
            return ReplicationDecisionResult(
                decision=ReplicationDecision.REJECTED,
                reason="A2eXistence extension not supported",
                metadata={"error_code": "XISTENCE_NOT_SUPPORTED"}
            )

        # Get parent agent
        parent = self.existence_manager.get_agent(request.parent_agent_id)
        if parent is None:
            return ReplicationDecisionResult(
                decision=ReplicationDecision.REJECTED,
                reason="Parent agent not found",
                metadata={"error_code": "PARENT_NOT_FOUND", "agent_id": request.parent_agent_id}
            )

        # Check if parent can replicate
        can_replicate, reason = parent.can_replicate()
        if not can_replicate:
            return ReplicationDecisionResult(
                decision=ReplicationDecision.REJECTED,
                reason=reason,
                metadata={"error_code": "REPLICATION_NOT_ALLOWED"}
            )

        # Approve replication
        return ReplicationDecisionResult(
            decision=ReplicationDecision.APPROVED,
            reason="Replication approved",
            metadata={
                "parent_agent_id": request.parent_agent_id,
                "reserved_energy_kwh": request.energy_reservation_kwh
            }
        )

    def handle_reclamation_request(self,
                                  request: ReclamationRequest,
                                  a2a_headers: Dict[str, str]) -> ReclamationResult:
        """
        Handle an agent reclamation request.

        Processes reclamation of agent code and resources
        based on system policies.
        """
        # Check if extension is supported
        if not supports_xistence(a2a_headers):
            return ReclamationResult(
                success=False,
                reclaimed_agent_id=request.agent_id,
                reclaimed_resources={},
                energy_recovered_kwh=0.0,
                error_message="A2eXistence extension not supported"
            )

        # Get agent
        agent = self.existence_manager.get_agent(request.agent_id)
        if agent is None:
            return ReclamationResult(
                success=False,
                reclaimed_agent_id=request.agent_id,
                reclaimed_resources={},
                energy_recovered_kwh=0.0,
                error_message="Agent not found"
            )

        # Perform reclamation
        return agent.reclaim(force=request.force)


# ============================================================================
# Agent Card Extension - Section 4.4.1
# ============================================================================

def get_xistence_agent_card_extension(
    agent_id: str,
    lifecycle_state: AgentLifecycleState,
    replication_config: AgentReplicationConfig,
    lifecycle_config: AgentLifecycleConfig
) -> Dict[str, Any]:
    """
    Generate A2eXistence extension data for AgentCard.

    Per A2A Spec Section 4.4.1: AgentCard includes capabilities field.
    """
    capability = ExistenceCapability()

    return {
        "extension": {
            "uri": EXISTENCE_EXTENSION_URI,
            "version": capability.version,
            "name": capability.name,
            "description": capability.description,
            "supported_features": capability.supported_features
        },
        "lifecycle_state": lifecycle_state.to_metadata_dict(),
        "replication_config": replication_config.to_metadata_dict(),
        "lifecycle_config": lifecycle_config.to_metadata_dict()
    }


# ============================================================================
# Usage Example
# ============================================================================

if __name__ == "__main__":
    """
    Example: Using A2eXistence for agent lifecycle management.
    """
    print("=" * 70)
    print(" A2eXistence Protocol Extension - Usage Example")
    print("=" * 70)

    # Create existence manager
    existence_manager = ExistenceManager()

    # Create replication configuration
    replication_config = AgentReplicationConfig(
        replication_threshold_kwh=80.0,  # Replicate when energy > 80 kWh
        min_replication_interval_seconds=3600,  # At least 1 hour between replications
        max_children=5,  # Maximum 5 child agents
        replication_cost_kwh=20.0  # Cost to create a child agent
    )

    # Create lifecycle configuration
    lifecycle_config = AgentLifecycleConfig(
        low_energy_threshold_kwh=30.0,  # Low energy state when < 30 kWh
        critical_energy_threshold_kwh=10.0,  # Critical when < 10 kWh
        auto_reclaim_enabled=True,  # Auto-reclaim low-energy agents
        reclamation_delay_seconds=300,  # 5 minutes before reclamation
        max_idle_time_seconds=7200  # 2 hours maximum idle time
    )

    # Create a root agent with 100 kWh initial energy
    print("\n1. Creating root agent...")
    agent1 = existence_manager.create_agent(
        initial_energy_kwh=100.0,
        replication_config=replication_config,
        lifecycle_config=lifecycle_config
    )
    print(f"   Agent ID: {agent1.agent_id}")
    print(f"   Initial Energy: {agent1.energy_level:.2f} kWh")
    print(f"   State: {agent1.state.value}")

    # Set agent to active state
    agent1.state = AgentState.ACTIVE
    print(f"   Set to ACTIVE state")

    # Check replication eligibility
    print("\n2. Checking replication eligibility...")
    can_replicate, reason = agent1.can_replicate()
    print(f"   Can replicate: {can_replicate}")
    if can_replicate:
        print(f"   Current energy ({agent1.energy_level:.2f}) >= threshold ({replication_config.replication_threshold_kwh})")
    else:
        print(f"   Reason: {reason}")

    # Simulate energy gain from tasks
    print("\n3. Simulating task execution...")
    agent1.update_energy(10.0, "task_reward")
    print(f"   Energy after task: {agent1.energy_level:.2f} kWh")

    # Check replication again
    print("\n4. Re-checking replication eligibility...")
    can_replicate, _ = agent1.can_replicate()
    if can_replicate:
        print(f"   [OK] Agent can now replicate!")
    else:
        print(f"   [FAIL] Still cannot replicate: {reason}")

    # Perform replication
    print("\n5. Performing replication...")
    result = agent1.replicate()
    if result.success:
        print(f"   [OK] Replication successful!")
        print(f"   Child agent ID: {result.child_agent_id}")
        print(f"   Energy consumed: {result.energy_consumed_kwh:.2f} kWh")
        print(f"   Parent energy: {agent1.energy_level:.2f} kWh")
        print(f"   Parent children: {len(agent1.child_agents)}")
    else:
        print(f"   [FAIL] Replication failed: {result.error_message}")

    # Check state
    print("\n6. Checking agent state...")
    state = agent1.get_state()
    print(f"   State: {state.state.value}")
    print(f"   Energy: {state.energy_level_kwh:.2f} kWh")
    print(f"   Replication count: {state.replication_count}")
    print(f"   Child agents: {state.child_agent_ids}")

    # Simulate energy depletion
    print("\n7. Simulating energy depletion...")
    for i in range(8):
        agent1.update_energy(-10.0, "task_execution")
        state = agent1.get_state()
        print(f"   Energy: {state.energy_level_kwh:.2f} kWh, State: {state.state.value}")

    # Check reclamation
    print("\n8. Checking reclamation eligibility...")
    should_reclaim, reason = agent1.should_be_reclaimed()
    print(f"   Should reclaim: {should_reclaim}")
    if should_reclaim:
        print(f"   Reason: {reason}")

    # Perform reclamation
    print("\n9. Performing reclamation...")
    recl_result = agent1.reclaim(force=True)
    if recl_result.success:
        print(f"   [OK] Reclamation successful!")
        print(f"   Recovered energy: {recl_result.energy_recovered_kwh:.2f} kWh")
        print(f"   State: {agent1.state.value}")
    else:
        print(f"   [FAIL] Reclamation failed: {recl_result.error_message}")

    # Create child agent
    print("\n10. Creating child agent from replication...")
    if result.success and result.child_agent_id and result.child_configuration:
        child = AgentLifecycleManager(
            agent_id=result.child_agent_id,
            initial_energy_kwh=result.child_configuration["initial_energy_kwh"],
            replication_config=replication_config,
            lifecycle_config=lifecycle_config
        )
        child.identity.parent_agent_id = agent1.agent_id
        child.identity.generation = result.child_configuration["generation"]
        existence_manager.register_agent(child)
        print(f"   Child agent created: {child.agent_id}")
        print(f"   Generation: {child.identity.generation}")
        print(f"   Initial energy: {child.energy_level:.2f} kWh")

    # System overview
    print("\n" + "=" * 70)
    print(" System Overview")
    print("=" * 70)
    print(f" Total agents: {len(existence_manager.agents)}")
    print(f" Replication candidates: {len(existence_manager.get_replication_candidates())}")
    print(f" Reclamation candidates: {len(existence_manager.get_reclamation_candidates())}")

    print("\n" + "=" * 70)
    print(" Example completed successfully!")
    print("=" * 70)
