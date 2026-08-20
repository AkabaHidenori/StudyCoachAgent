from src.domain.study_plan.agentInterface import IAgent

# Agentの実行定義
class AgentDefinition:

    def __init__(
        self,
        instance: object,
        method_name: str
    ):
        self.instance = instance
        self.method_name = method_name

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


