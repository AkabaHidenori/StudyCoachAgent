from typing import Protocol
from src.domain.study_plan.plan_models import ExecutionPlan

class IAgent(Protocol):

    def execute(
        self,
        context: dict,
        step: ExecutionPlan
    ):
        ...

# Agent/Toolのインタフェース
class ExecutableDefinition(Protocol):
    name: str
    description: str
    input_schema: list[str]
    output_schema: str
    instance: object
    method_name: str

# Agentの実行定義
class AgentDefinition:

    def __init__(
        self,
        name: str,
        instance: object,
        method_name: str,
        description: str,
        input_schema: list[str],
        output_schema: str
    ):
        self.instance = instance
        self.method_name = method_name
        self.name = name
        self.description = description
        self.input_schema = input_schema
        self.output_schema = output_schema

class AgentRegistry:

    def __init__(self):
        self._agents = {}

    def register(
        self,
        name: str,
        agent: AgentDefinition | IAgent
    ):
        self._agents[name] = agent

    def get(
        self,
        name: str
    ) -> IAgent:

        return self._agents[name]


# Toolの実行定義
class ToolDefinition:

    def __init__(
        self,
        name: str,
        instance: object,
        method_name: str,
        description: str,
        input_schema: list[str],
        output_schema: str
    ):
        self.instance = instance
        self.method_name = method_name
        self.name = name
        self.description = description
        self.input_schema = input_schema
        self.output_schema = output_schema


class ToolRegistry:

    def __init__(self):
        self._tools = {}

    def register(
        self,
        name: str,
        tool: ToolDefinition
    ):
        self._tools[name] = tool

    def get(
        self,
        name: str
    ) -> ToolDefinition:
        return self._tools[name]

