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
from src.domain.study_plan.toolRegistry import ToolRegistry,ToolDefinition


# WF実行状態更新（学習教材収集結果）
class StateUpdater:

    # ＷＦ実行計画の見直し要否を判断する
    def update(self,workflow_state: WorkflowState,output_name: str,result: object) -> WorkflowEvent:

        # knowledge_results実行時は、学習教材収集件数の更新（学習教材収集件数を設定）
        if output_name == "knowledge_results":
            total_count = 0
            for knowledge_result in result:
                total_count += len(knowledge_result.hits)
            workflow_state.material_count = total_count
            workflow_state.retry_count += 1
            return WorkflowEvent(event_type="material_collected",reason="教材検索結果が更新された")
        return None
    
# Agent/Toolの実行クラス
class ExecutionEngine:
    # コンストラクタ
    def __init__(
        self,
        agent_registry: AgentRegistry,
        tool_registry: ToolRegistry,
        planner: StudyCoachPlannerAgent
    ):
        self.agent_registry = agent_registry
        self.tool_registry = tool_registry
        self.planner = planner
        self.updater = StateUpdater()

    # Agent/Tool実行
    def execute(self,plan_list:ExecutionPlanList,context:dict,) ->dict:

        #ワークフローステータス（学習教材件数、ワークフローの再計画回数）
        workflow_state = WorkflowState(material_count=0,retry_count=0)

        # 学習計画作成オーケストレータ―での実行計画に従いAgent実行
        index = 0
        while index < len(plan_list.items):
            item = plan_list.items[index]
            # 実行Agentのパラメータ設定
            params = [
                context[key]
                for key in item.input
            ]
            # Agent実行
            if item.type == "agent":
                definition = self.agent_registry.get(item.steps)
                # 実行Agentの呼び出し
                result = getattr(definition.instance,definition.method_name)(*params)
            # Tool実行
            else:
                definition = self.tool_registry.get(item.steps)
                # 実行Toolの呼び出し
                result = getattr(definition.instance,definition.method_name)(*params)

            # 実行Agent／Toolの戻り値格納
            context[item.output] = result

            # 学習教材収集件数の更新時には、ＷＦ実行計画を再実行
            event =self.updater.update(workflow_state,item.output,result)
            if event is not None:
                additional_plan =self.planner.replan(context["topic"],workflow_state)
                plan_list.items.extend(additional_plan.items)                

            # # 学習教材収集件数の更新
            # if item.output == "knowledge_results":
            #     total_count = 0
            #     for knowledge_result in context[item.output]:
            #         total_count += len(knowledge_result.hits)
            #     workflow_state.material_count = total_count
            #     # 学習教材収集後に、Agent実行計画を再計画する
            #     workflow_state.retry_count += 1

            #     additional_plan =self.planner.replan(context["topic"],workflow_state)
            #     plan_list.items.extend(additional_plan.items)

            index += 1
        return context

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

    # Tool の登録
    def _create_tool_registry(self) -> ToolRegistry:
        registry = ToolRegistry()
        # 学習スキル用教材収集
        registry.register("material_collect",
                          ToolDefinition(
                             LearningMaterialCollector(self.search_repository,self.logger),"collect"))
        return registry
    
    # Agent の登録
    def _create_agent_registry(self) -> AgentRegistry:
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
        
        # 学習スキル用教材収集(Agent と Toolを区別)
        # registry.register("material_collect",
        #                   AgentDefinition(
        #                      LearningMaterialCollector(self.search_repository,self.logger),"collect"))

        # 学習スキル別学習計画提案
        registry.register("learning_plan",
                          AgentDefinition(
                             LearningPlannerAgent(self.llm_driver,self.logger),"create_plan"))

        return registry

    # 学習計画作成
    def create_plan(self, topic: str, user_id:str) -> dict:

        # オーケストレーション化
        context = {}
        context["topic"]=topic          #トピック
        context["user_id"]=user_id      #SQLServer接続ユーザ
        context["top"]=5                #弱点分析の上位件数（固定値：5件）

        # テスト結果の取得
        context["test_results"] = (self.repository.get_latest_test_results(user_id,topic))
        self.logger.info(f"テスト結果:{context["test_results"]}")
                          
        # 検索履歴の取得
        context["search_histories"] = (self.repository.get_search_history(user_id,topic))
        self.logger.info(f"検索履歴:{context["search_histories"]}")
           
        # 学習計画作成オーケストレータ―での実行計画（LLM判断）
        planner = StudyCoachPlannerAgent(self.llm_driver,self.logger)
        plan_list = planner.plan(context["topic"],context["test_results"],context["search_histories"])
        # self.logger.info(f"Agent実行順:{plan_list}")

        # Agent/tool の登録
        agent_registry = self._create_agent_registry()
        tool_registry = self._create_tool_registry()
        engine = ExecutionEngine(agent_registry,tool_registry,planner)

        # 学習計画作成オーケストレータ―での実行計画に従いAgent実行
        context = engine.execute(plan_list,context)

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
