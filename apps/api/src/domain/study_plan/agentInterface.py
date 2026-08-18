from typing import Protocol
from src.domain.study_plan.plan_models import *

class IAgent(Protocol):

    def execute(
        self,
        context: dict,
        step: ExecutionPlan
    ):
        ...
