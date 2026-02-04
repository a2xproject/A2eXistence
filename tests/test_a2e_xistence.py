"""
Test Suite for A2eXistence Protocol Extension
"""

import pytest
from a2e_xistence_protocol import (
    ExistenceManager,
    AgentLifecycleManager,
    AgentReplicationConfig,
    AgentLifecycleConfig,
    AgentState,
    ReplicationStatus,
    ReplicationDecision,
    A2eXistenceMiddleware,
    ReplicationRequest,
    ReclamationRequest,
    EXISTENCE_EXTENSION_URI,
    A2A_EXTENSIONS_HEADER,
    supports_xistence,
    get_xistence_extensions_header
)


class TestAgentReplicationConfig:
    """Test cases for AgentReplicationConfig"""

    def test_to_metadata_dict(self):
        """Test converting to A2A metadata format"""
        config = AgentReplicationConfig(
            replication_threshold_kwh=80.0,
            min_replication_interval_seconds=3600,
            max_children=5,
            replication_cost_kwh=20.0
        )

        metadata = config.to_metadata_dict()

        assert EXISTENCE_EXTENSION_URI in metadata
        assert metadata[EXISTENCE_EXTENSION_URI]["type"] == "AgentReplicationConfig"
        assert metadata[EXISTENCE_EXTENSION_URI]["replication_threshold_kwh"] == 80.0
        assert metadata[EXISTENCE_EXTENSION_URI]["max_children"] == 5


class TestAgentLifecycleConfig:
    """Test cases for AgentLifecycleConfig"""

    def test_to_metadata_dict(self):
        """Test converting to A2A metadata format"""
        config = AgentLifecycleConfig(
            low_energy_threshold_kwh=30.0,
            critical_energy_threshold_kwh=10.0,
            auto_reclaim_enabled=True,
            reclamation_delay_seconds=300,
            max_idle_time_seconds=7200
        )

        metadata = config.to_metadata_dict()

        assert EXISTENCE_EXTENSION_URI in metadata
        assert metadata[EXISTENCE_EXTENSION_URI]["type"] == "AgentLifecycleConfig"
        assert metadata[EXISTENCE_EXTENSION_URI]["auto_reclaim_enabled"] is True


class TestAgentLifecycleManager:
    """Test cases for AgentLifecycleManager"""

    def setup_method(self):
        """Setup test fixtures"""
        self.replication_config = AgentReplicationConfig(
            replication_threshold_kwh=80.0,
            min_replication_interval_seconds=3600,
            max_children=5,
            replication_cost_kwh=20.0
        )

        self.lifecycle_config = AgentLifecycleConfig(
            low_energy_threshold_kwh=30.0,
            critical_energy_threshold_kwh=10.0,
            auto_reclaim_enabled=True,
            reclamation_delay_seconds=300,
            max_idle_time_seconds=7200
        )

        self.manager = ExistenceManager()
        self.agent = self.manager.create_agent(
            agent_id="test-agent",
            initial_energy_kwh=100.0,
            replication_config=self.replication_config,
            lifecycle_config=self.lifecycle_config
        )

    def test_initial_state(self):
        """Test agent initial state"""
        assert self.agent.energy_level == 100.0
        assert self.agent.state == AgentState.CREATED
        assert self.agent.replication_count == 0
        assert len(self.agent.child_agents) == 0

    def test_update_energy(self):
        """Test energy updates"""
        self.agent.update_energy(10.0, "task_reward")
        assert self.agent.energy_level == 110.0

        self.agent.update_energy(-5.0, "task_execution")
        assert self.agent.energy_level == 105.0

    def test_energy_thresholds(self):
        """Test energy threshold transitions"""
        # Initial state is CREATED, should transition to ACTIVE
        assert self.agent.state == AgentState.CREATED

        # Set to active manually for testing
        self.agent.state = AgentState.ACTIVE

        # Deplete to low energy
        self.agent.update_energy(-80.0, "task_execution")
        assert self.agent.state == AgentState.LOW_ENERGY

        # Deplete to critical
        self.agent.update_energy(-15.0, "task_execution")
        assert self.agent.state == AgentState.RECLAIMING

    def test_can_replicate_insufficient_energy(self):
        """Test replication eligibility with insufficient energy"""
        self.agent.state = AgentState.ACTIVE

        # 100 < 80 is false, but we need to check the logic
        # Actually, 100 >= 80, so it should be able to replicate
        # Let's deplete energy
        self.agent.update_energy(-30.0, "task_execution")
        assert self.agent.energy_level == 70.0

        can_replicate, reason = self.agent.can_replicate()
        assert can_replicate is False
        assert "Insufficient energy" in reason

    def test_can_replicate_success(self):
        """Test successful replication eligibility"""
        self.agent.state = AgentState.ACTIVE

        # Energy is 100.0, threshold is 80.0, cost is 20.0
        # Should be able to replicate
        can_replicate, _ = self.agent.can_replicate()
        assert can_replicate is True

    def test_can_replicate_max_children(self):
        """Test replication with max children reached"""
        self.agent.state = AgentState.ACTIVE

        # Add max children
        for i in range(5):
            self.agent.child_agents.append(f"child-{i}")

        can_replicate, reason = self.agent.can_replicate()
        assert can_replicate is False
        assert "Maximum children reached" in reason

    def test_replicate_success(self):
        """Test successful replication"""
        self.agent.state = AgentState.ACTIVE

        result = self.agent.replicate()

        assert result.success is True
        assert result.child_agent_id == "test-agent-child-1"
        assert result.energy_consumed_kwh == 20.0
        assert self.agent.energy_level == 80.0  # 100 - 20
        assert len(self.agent.child_agents) == 1
        assert self.agent.replication_count == 1

    def test_replicate_multiple_children(self):
        """Test replicating multiple children"""
        self.agent.state = AgentState.ACTIVE

        # First replication
        result1 = self.agent.replicate()
        assert result1.success is True
        assert result1.child_agent_id == "test-agent-child-1"

        # Second replication
        result2 = self.agent.replicate()
        assert result2.success is True
        assert result2.child_agent_id == "test-agent-child-2"

        # Third replication
        result3 = self.agent.replicate()
        assert result3.success is True
        assert result3.child_agent_id == "test-agent-child-3"

        assert len(self.agent.child_agents) == 3
        assert self.agent.replication_count == 3

    def test_replicate_insufficient_energy(self):
        """Test replication with insufficient energy"""
        self.agent.state = AgentState.ACTIVE

        # Deplete energy below replication cost
        self.agent.update_energy(-85.0, "task_execution")

        result = self.agent.replicate()
        assert result.success is False
        assert "Insufficient energy for replication cost" in result.error_message

    def test_get_state(self):
        """Test getting lifecycle state"""
        self.agent.state = AgentState.ACTIVE

        state = self.agent.get_state()

        assert state.state == AgentState.ACTIVE
        assert state.energy_level_kwh == 100.0
        assert state.replication_count == 0
        assert state.child_agent_ids == []

    def test_should_be_reclaimed_high_energy(self):
        """Test reclamation check with high energy"""
        self.agent.state = AgentState.ACTIVE

        should_reclaim, _ = self.agent.should_be_reclaimed()
        assert should_reclaim is False

    def test_should_be_reclaimed_critical_energy(self):
        """Test reclamation check with critical energy"""
        self.agent.state = AgentState.ACTIVE
        self.agent.update_energy(-95.0, "task_execution")

        should_reclaim, _ = self.agent.should_be_reclaimed()
        assert should_reclaim is True

    def test_reclaim_success(self):
        """Test successful reclamation"""
        self.agent.state = AgentState.ACTIVE
        self.agent.update_energy(-95.0, "task_execution")

        result = self.agent.reclaim(force=True)

        assert result.success is True
        assert result.reclaimed_agent_id == "test-agent"
        assert result.energy_recovered_kwh > 0
        assert self.agent.state == AgentState.RECLAIMED

    def test_reclaim_with_active_tasks(self):
        """Test reclamation protection with active tasks"""
        self.agent.state = AgentState.ACTIVE
        self.agent.active_tasks = 1  # Has active task

        # Should not be able to reclaim without force
        should_reclaim, reason = self.agent.should_be_reclaimed()
        assert should_reclaim is False

        # But can force reclaim
        result = self.agent.reclaim(force=True)
        assert result.success is True

    def test_replication_history(self):
        """Test replication history recording"""
        self.agent.state = AgentState.ACTIVE

        self.agent.replicate()
        self.agent.replicate()

        history = self.agent.identity.replication_history

        assert len(history) == 2
        assert history[0]["child_agent_id"] == "test-agent-child-1"
        assert history[1]["child_agent_id"] == "test-agent-child-2"


class TestExistenceManager:
    """Test cases for ExistenceManager"""

    def setup_method(self):
        """Setup test fixtures"""
        self.replication_config = AgentReplicationConfig(
            replication_threshold_kwh=80.0,
            min_replication_interval_seconds=3600,
            max_children=5,
            replication_cost_kwh=20.0
        )

        self.lifecycle_config = AgentLifecycleConfig(
            low_energy_threshold_kwh=30.0,
            critical_energy_threshold_kwh=10.0,
            auto_reclaim_enabled=True,
            reclamation_delay_seconds=300,
            max_idle_time_seconds=7200
        )

        self.manager = ExistenceManager()

    def test_create_agent(self):
        """Test agent creation"""
        agent = self.manager.create_agent(
            initial_energy_kwh=100.0,
            replication_config=self.replication_config,
            lifecycle_config=self.lifecycle_config
        )

        assert agent.agent_id == "agent-0"
        assert agent.energy_level == 100.0

    def test_get_agent(self):
        """Test getting agent by ID"""
        agent = self.manager.create_agent(
            initial_energy_kwh=100.0,
            replication_config=self.replication_config,
            lifecycle_config=self.lifecycle_config
        )

        retrieved = self.manager.get_agent(agent.agent_id)
        assert retrieved is agent

    def test_get_nonexistent_agent(self):
        """Test getting agent that doesn't exist"""
        agent = self.manager.get_agent("nonexistent")
        assert agent is None

    def test_register_agent(self):
        """Test registering agent manually"""
        agent = AgentLifecycleManager(
            agent_id="manual-agent",
            initial_energy_kwh=50.0,
            replication_config=self.replication_config,
            lifecycle_config=self.lifecycle_config
        )

        self.manager.register_agent(agent)

        retrieved = self.manager.get_agent("manual-agent")
        assert retrieved is agent

    def test_unregister_agent(self):
        """Test unregistering agent"""
        agent = self.manager.create_agent(
            initial_energy_kwh=100.0,
            replication_config=self.replication_config,
            lifecycle_config=self.lifecycle_config
        )

        removed = self.manager.unregister_agent(agent.agent_id)
        assert removed is agent

        # Should no longer exist
        retrieved = self.manager.get_agent(agent.agent_id)
        assert retrieved is None

    def test_get_all_agents(self):
        """Test getting all agents"""
        self.manager.create_agent(
            initial_energy_kwh=100.0,
            replication_config=self.replication_config,
            lifecycle_config=self.lifecycle_config
        )
        self.manager.create_agent(
            initial_energy_kwh=100.0,
            replication_config=self.replication_config,
            lifecycle_config=self.lifecycle_config
        )

        agents = self.manager.get_all_agents()
        assert len(agents) == 2

    def test_get_agents_by_state(self):
        """Test filtering agents by state"""
        agent1 = self.manager.create_agent(
            initial_energy_kwh=100.0,
            replication_config=self.replication_config,
            lifecycle_config=self.lifecycle_config
        )
        agent1.state = AgentState.ACTIVE

        agent2 = self.manager.create_agent(
            initial_energy_kwh=100.0,
            replication_config=self.replication_config,
            lifecycle_config=self.lifecycle_config
        )
        agent2.state = AgentState.LOW_ENERGY

        active_agents = self.manager.get_agents_by_state(AgentState.ACTIVE)
        low_energy_agents = self.manager.get_agents_by_state(AgentState.LOW_ENERGY)

        assert len(active_agents) == 1
        assert len(low_energy_agents) == 1
        assert active_agents[0].agent_id == agent1.agent_id
        assert low_energy_agents[0].agent_id == agent2.agent_id

    def test_get_replication_candidates(self):
        """Test getting replication candidates"""
        agent1 = self.manager.create_agent(
            initial_energy_kwh=100.0,
            replication_config=self.replication_config,
            lifecycle_config=self.lifecycle_config
        )
        agent1.state = AgentState.ACTIVE

        agent2 = self.manager.create_agent(
            initial_energy_kwh=50.0,  # Below threshold
            replication_config=self.replication_config,
            lifecycle_config=self.lifecycle_config
        )
        agent2.state = AgentState.ACTIVE

        candidates = self.manager.get_replication_candidates()
        assert len(candidates) == 1
        assert candidates[0].agent_id == agent1.agent_id

    def test_get_reclamation_candidates(self):
        """Test getting reclamation candidates"""
        agent1 = self.manager.create_agent(
            initial_energy_kwh=100.0,
            replication_config=self.replication_config,
            lifecycle_config=self.lifecycle_config
        )
        agent1.state = AgentState.ACTIVE

        agent2 = self.manager.create_agent(
            initial_energy_kwh=5.0,  # Critical level
            replication_config=self.replication_config,
            lifecycle_config=self.lifecycle_config
        )
        agent2.state = AgentState.RECLAIMING

        candidates = self.manager.get_reclamation_candidates()
        assert len(candidates) == 1
        assert candidates[0].agent_id == agent2.agent_id


class TestA2eXistenceMiddleware:
    """Test cases for A2eXistenceMiddleware"""

    def setup_method(self):
        """Setup test fixtures"""
        self.replication_config = AgentReplicationConfig(
            replication_threshold_kwh=80.0,
            min_replication_interval_seconds=3600,
            max_children=5,
            replication_cost_kwh=20.0
        )

        self.lifecycle_config = AgentLifecycleConfig(
            low_energy_threshold_kwh=30.0,
            critical_energy_threshold_kwh=10.0,
            auto_reclaim_enabled=True,
            reclamation_delay_seconds=300,
            max_idle_time_seconds=7200
        )

        self.manager = ExistenceManager()
        self.middleware = A2eXistenceMiddleware(self.manager)

        self.parent = self.manager.create_agent(
            initial_energy_kwh=100.0,
            replication_config=self.replication_config,
            lifecycle_config=self.lifecycle_config
        )
        self.parent.state = AgentState.ACTIVE

    def test_handle_replication_request_not_supported(self):
        """Test replication request without extension support"""
        request = ReplicationRequest(
            parent_agent_id=self.parent.agent_id,
            child_agent_id="child-1",
            requested_timestamp_ms=1234567890000,
            energy_reservation_kwh=20.0,
            configuration={}
        )

        headers = {"Content-Type": "application/a2a+json"}  # No Xistence header

        result = self.middleware.handle_replication_request(request, headers)

        assert result.decision == ReplicationDecision.REJECTED
        assert "not supported" in result.reason.lower()

    def test_handle_replication_request_parent_not_found(self):
        """Test replication request with non-existent parent"""
        request = ReplicationRequest(
            parent_agent_id="nonexistent",
            child_agent_id="child-1",
            requested_timestamp_ms=1234567890000,
            energy_reservation_kwh=20.0,
            configuration={}
        )

        headers = {A2A_EXTENSIONS_HEADER: EXISTENCE_EXTENSION_URI}

        result = self.middleware.handle_replication_request(request, headers)

        assert result.decision == ReplicationDecision.REJECTED
        assert "not found" in result.reason.lower()

    def test_handle_replication_request_approved(self):
        """Test successful replication request"""
        request = ReplicationRequest(
            parent_agent_id=self.parent.agent_id,
            child_agent_id="child-1",
            requested_timestamp_ms=1234567890000,
            energy_reservation_kwh=20.0,
            configuration={}
        )

        headers = {A2A_EXTENSIONS_HEADER: EXISTENCE_EXTENSION_URI}

        result = self.middleware.handle_replication_request(request, headers)

        assert result.decision == ReplicationDecision.APPROVED

    def test_handle_reclamation_request_not_supported(self):
        """Test reclamation request without extension support"""
        request = ReclamationRequest(
            agent_id=self.parent.agent_id,
            reason="low_energy",
            force=False,
            reclamation_timestamp_ms=1234567890000
        )

        headers = {"Content-Type": "application/a2a+json"}  # No Xistence header

        result = self.middleware.handle_reclamation_request(request, headers)

        assert result.success is False
        assert "not supported" in result.error_message.lower()

    def test_handle_reclamation_request_agent_not_found(self):
        """Test reclamation request with non-existent agent"""
        request = ReclamationRequest(
            agent_id="nonexistent",
            reason="low_energy",
            force=False,
            reclamation_timestamp_ms=1234567890000
        )

        headers = {A2A_EXTENSIONS_HEADER: EXISTENCE_EXTENSION_URI}

        result = self.middleware.handle_reclamation_request(request, headers)

        assert result.success is False
        assert "not found" in result.error_message.lower()

    def test_handle_reclamation_request_success(self):
        """Test successful reclamation request"""
        # Deplete energy to critical level
        self.parent.update_energy(-95.0, "task_execution")

        request = ReclamationRequest(
            agent_id=self.parent.agent_id,
            reason="low_energy",
            force=True,
            reclamation_timestamp_ms=1234567890000
        )

        headers = {A2A_EXTENSIONS_HEADER: EXISTENCE_EXTENSION_URI}

        result = self.middleware.handle_reclamation_request(request, headers)

        assert result.success is True


class TestHelperFunctions:
    """Test cases for helper functions"""

    def test_get_xistence_extensions_header(self):
        """Test generating A2A-Extensions header"""
        header = get_xistence_extensions_header()
        assert header == EXISTENCE_EXTENSION_URI

    def test_supports_xistence_with_header(self):
        """Test checking Xistence support with header present"""
        headers = {A2A_EXTENSIONS_HEADER: EXISTENCE_EXTENSION_URI}
        assert supports_xistence(headers) is True

    def test_supports_xistence_without_header(self):
        """Test checking Xistence support without header"""
        headers = {"Content-Type": "application/a2a+json"}
        assert supports_xistence(headers) is False

    def test_supports_xistence_with_multiple_extensions(self):
        """Test checking Xistence support with multiple extensions"""
        headers = {
            A2A_EXTENSIONS_HEADER: "extension1, " + EXISTENCE_EXTENSION_URI + ", extension2"
        }
        assert supports_xistence(headers) is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
