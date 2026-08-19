# 学習計画作成サービス

import logging
from src.domain.study_plan.plan_models import *
from src.domain.study_plan.repository_interface  import IStudyPlanRepository,ISearchKnowledgeRepository
from src.domain.study_plan.llm_driver_interface import ILlmDriver
from src.domain.study_plan.learningMaterialCollector import LearningMaterialCollector
from src.domain.study_plan.weakSkillAnalyzer import WeakSkillAnalyzer
from src.domain.study_plan.skillAdvisorAgent import SkillAdvisorAgent,BasicSkillAdvisorAgent
from src.domain.study_plan.learningPlannerAgent import LearningPlannerAgent
from src.domain.study_plan.studyCoachPlannerAgent import StudyCoachPlannerAgent
from src.domain.study_plan.agentRegistry import AgentRegistry,AgentDefinition

class PlanService:

    # コンストラクタ
    def __init__(
      self,
      repository: IStudyPlanRepository,
      search_repository:ISearchKnowledgeRepository,
      llm_driver: ILlmDriver,
      logger: logging.Logger
    ):
      self.repository = repository
      self.search_repository= search_repository
      self.llm_driver = llm_driver
      self.logger = logger

    # Agent の登録
    def _create_registry(self) -> AgentRegistry:

        registry = AgentRegistry()
        # 弱点スキル選定
        registry.register("weak_skill_analysis",
                          AgentDefinition(
                             WeakSkillAnalyzer(self.logger),"analyze"))
        # 学習スキル判定（テスト結果・検索履歴から判断）
        registry.register("skill_advice",
                          AgentDefinition(
                             SkillAdvisorAgent(self.llm_driver,self.logger),"advise"))
        # 学習スキル判定（初回学習者向け）
        registry.register("basic_skill",
                          AgentDefinition(
                             BasicSkillAdvisorAgent(self.logger),"advise"))
        # 学習スキル用教材収集
        registry.register("material_collect",
                          AgentDefinition(
                             LearningMaterialCollector(self.search_repository,self.logger),"collect"))

        # 学習スキル別学習計画提案
        registry.register("learning_plan",
                          AgentDefinition(
                             LearningPlannerAgent(self.llm_driver,self.logger),"create_plan"))

        return registry

    # 学習計画作成
    def create_plan(self, topic: str, user_id:str) -> dict:

        context = {}
        context["topic"] = topic
        context["user_id"] = user_id

        # 検索履歴の取得
        context["search_histories"] = (self.repository.get_search_history(context["user_id"],context["topic"]))
        self.logger.info(f"検索履歴:{context["search_histories"]}")
           
        # テスト結果の取得
        context["test_results"] = (self.repository.get_latest_test_results(context["user_id"],context["topic"]))
        self.logger.info(f"テスト結果:{context["test_results"]}")

        # オーケストレーションしてみる--------->
        # 学習計画作成オーケストレータ―での実行計画（LLM判断）
        planner = StudyCoachPlannerAgent(self.llm_driver,self.logger)
        plan = planner.plan(context["topic"],context["test_results"],context["search_histories"])
        # self.logger.info(f"Agent実行順:{plan}")

        # Agent の登録
        registry = self._create_registry()

        # 弱点分析の上位件数（固定値：5件）
        context["top"] = 5

        # 学習計画作成オーケストレータ―での実行計画に従いAgent実行
        index = 0
        # WF実行状況（学習教材収集件数、Agent実行計画の再計画回数
        workflow_state = WorkflowState(material_count=0,retry_count=0)

        while index < len(plan.items):
            item = plan.items[index]
            # 実行Agent定義
            agent = registry.get(item.steps)
            # 実行Agentのパラメータ設定
            params = [
                context[key]
                for key in item.input
            ]
            # 実行Agentの呼び出し
            result = getattr(
                agent.instance,
                agent.method_name
            )(*params)
            # 実行Agentの戻り値格納
            context[item.output] = result
            # 学習教材収集件数の更新
            if item.output == "knowledge_results":
                total_count = 0
                for knowledge_result in context[item.output]:
                    total_count += len(knowledge_result.hits)
                workflow_state.material_count = total_count
                # 学習教材収集後に、Agent実行計画を再計画する
                workflow_state.retry_count += 1
                additional_plan =planner.replan(context["topic"],workflow_state)
                plan.items.extend(additional_plan.items)
            index += 1

        # 学習スキル別学習計画提案の返却
        return {
            "status": "success",
            "data": {
                "topic": topic,
                "items": [
                   item.model_dump() 
                   for item in context["learning_plans"].items]
            }
        }
