
import logging
from src.domain.study_plan.plan_models import PrioritySkill,SearchKnowledgeResult,SearchKnowledgeInput
from src.domain.study_plan.plan_repository  import ISearchKnowledgeRepository

# テスト結果から弱点を分析し、学習教材を収集（RAG検索）する
class LearningMaterialCollector:

    # コンストラクタ
    def __init__(
      self,
      search_repository: ISearchKnowledgeRepository,
      logger: logging.Logger
    ):
      self.search_repository = search_repository
      self.logger = logger

    # テスト結果（複数）からの上位３件の弱点スキルに関連する教材をRAG検索
    def collect(self, topic: str,priority_skills: list[PrioritySkill]) -> list[SearchKnowledgeResult]:
        self.logger.info("LearningMaterialCollector::collect Call!!!!  ")

        try:
          search_results = []
          for skill in priority_skills:
            self.logger.info(f"RAG Search Skill: {skill.skill_code}")
            request = SearchKnowledgeInput(
                query ="*",   # 現時点はskill_codeフィルタ検索で対処
                skill_code=skill.skill_code,
                topic_code=topic,
                top=8
            )
            # 弱点スキルに関連する教材をRAG検索
            search_results.append(self.search_repository.search(request))
        except Exception as ex:
          # RAG検索エラー
          self.logger.exception(ex)
          raise ValueError(ex)

        return search_results

         

