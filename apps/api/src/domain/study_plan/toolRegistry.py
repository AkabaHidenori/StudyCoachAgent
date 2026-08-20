
# Toolの実行定義
class ToolDefinition:

    def __init__(
        self,
        instance: object,
        method_name: str
    ):
        self.instance = instance
        self.method_name = method_name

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
    