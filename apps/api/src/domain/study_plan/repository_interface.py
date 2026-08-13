from typing import Protocol
from src.domain.study_plan.plan_models import *

class IStudyPlanRepository(Protocol):
    def get_latest_test_results(
        self,
        user_id: str,
        topic :str
    ) -> list:
        ...
    def get_search_history(
        self,
        user_id: str,
        topic :str
    ) -> list:
        ...

class ISearchKnowledgeRepository(Protocol):
    def search(
        self,
        request: SearchKnowledgeInput
    ) -> SearchKnowledgeResult:
        ...