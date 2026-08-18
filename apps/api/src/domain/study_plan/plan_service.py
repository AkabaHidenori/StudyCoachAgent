# 学習計画作成サービス

import logging
from src.domain.study_plan.plan_models import *
from src.domain.study_plan.repository_interface  import IStudyPlanRepository,ISearchKnowledgeRepository
from src.domain.study_plan.llm_driver_interface import ILlmDriver
from src.domain.study_plan.learningMaterialCollector import LearningMaterialCollector
from src.domain.study_plan.weakSkillAnalyzer import WeakSkillAnalyzer
from src.domain.study_plan.learningMaterialCollector import LearningMaterialCollector
from src.domain.study_plan.skillAdvisorAgent import SkillAdvisorAgent,BasicSkillAdvisorAgent
from src.domain.study_plan.learningPlannerAgent import LearningPlannerAgent
from src.domain.study_plan.studyCoachPlannerAgent import StudyCoachPlannerAgent
from src.domain.study_plan.agentRegistry import *
from src.domain.study_plan.materialSearchReviewAgent import *

# from src.domain.study_plan.agentExecutor import *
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
        execution_plan = planner.execution_plan(context["topic"],context["test_results"],context["search_histories"])
        # self.logger.info(f"Agent実行順:{execution_plan}")

        # 弱点分析の上位件数（固定値：5件）
        context["top"] = 5

        # Agent の登録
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

        # # 学習スキル用教材収集結果評価(学習教材収集状態で判断するため不要となる)
        # registry.register("material_review",
        #                   AgentDefinition(
        #                      MaterialSearchReviewAgent(self.logger),"review"))

        # 学習スキル別学習計画提案
        registry.register("learning_plan",
                          AgentDefinition(
                             LearningPlannerAgent(self.llm_driver,self.logger),"create_plan"))

        # 学習計画作成オーケストレータ―での実行計画に従いAgent実行
        index = 0
        context["workflow_state"] = {
            "retry_count": 0,       # Agent実行計画のリトライ回数
            "material_count": 0     # 学習教材の収集件数
        }
        while index < len(execution_plan.items):
            item = execution_plan.items[index]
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
                for result in context[item.output]:
                    total_count += len(result.hits)
                context["workflow_state"]["material_count"] = total_count
                # 学習教材収集後に、Agent実行計画を再計画する
                if context["workflow_state"]["retry_count"] == 0 :
                    additional_plan =planner.replan(context)
                    execution_plan.items.extend(additional_plan.items)
                context["workflow_state"]["retry_count"] += 1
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

        # オーケストレーションしてみる--------->
        # for item in execution_plan.items:
          # # 上位５件の弱点スキルをルールベースで判断
          # if item.steps == "weak_skill_analysis":
          #   weak_analyzer = WeakSkillAnalyzer()
          #   context["weak_skill"] = (weak_analyzer.analyze(context["test_result"],context["search_history"],5))
          #   self.logger.info(f"弱点スキル:{context["weak_skill"]}")

          # # 学習スキル判定(LLM分析)
          # if item.steps == "skill_advice":
          #   skillAdvisor = SkillAdvisorAgent(self.llm_driver,self.logger)
          #   context["priority_skills"] = (skillAdvisor.advise(context["topic"],context["weak_skills"]))
          #   self.logger.info(f"学習優先スキル:{context["priority_skills"]}")

          # # 初回学習者向け学習スキルの設定
          # if item.steps == "basic_skill":
          #   basicSkillAdvisor = BasicSkillAdvisorAgent(self.logger)
          #   context["priority_skills"] = (basicSkillAdvisor.advise(context["topic"]))
          #   self.logger.info(f"学習優先スキル:{context["priority_skills"]}")

          # # 学習スキル教材のRAG検索
          # if item.steps == "material_collect":
          #   learningMaterialCollector = LearningMaterialCollector(
          #     self.search_repository,
          #     self.logger)
          #   context["knowledge_results"] = (learningMaterialCollector.collect(context["topic"],context["priority_skills"]))

          # # 学習計画のLLM提案
          # if item.steps == "learning_plan":
          #   learningPlanner = LearningPlannerAgent(self.llm_driver,self.logger)
          #   learning_plan = learningPlanner.create_plan(
          #     context["topic"],
          #     context["test_results"],
          #     context["search_histories"],
          #     context["priority_skills"],
          #     context["knowledge_results"] )

        # # 学習計画の返却
        # return {
        #     "status": "success",
        #     "data": {
        #         "topic": topic,
        #         "items": [
        #            item.model_dump() 
        #            for item in learning_plan.items]
        #     }
        # }
        # <--------------------  オーケストレーションしてみる

        # # 上位５件の弱点スキルをルールベースで判断
        # weak_analyzer = WeakSkillAnalyzer()
        # weak_skills_list = weak_analyzer.analyze(test_results,skill_search_histories,5)
        
        # # 学習スキル判定(LLM分析)
        # skillAdvisor = SkillAdvisorAgent(self.llm_driver,self.logger)
        # priority_skills = skillAdvisor.advise(topic,weak_skills_list)

        # # 学習スキル教材のRAG検索
        # learningMaterialCollector = LearningMaterialCollector(
        #    self.search_repository,
        #    self.logger)
        # knowledge_result = learningMaterialCollector.collect(topic,priority_skills)

        # # 学習計画のLLM提案
        # learningPlanner = LearningPlannerAgent(self.llm_driver,self.logger)
        # learning_plan = learningPlanner.create_plan(
        #    topic,
        #    test_results,
        #    skill_search_histories,
        #    priority_skills,
        #    knowledge_result)

        # # 学習計画の返却
        # return {
        #     "status": "success",
        #     "data": {
        #         "topic": topic,
        #         "items": [
        #            item.model_dump() 
        #            for item in learning_plan.items]
        #     }
        # }

        # ***************LearningMaterialCollectorに切り出し---------->
        # # 上位３件の弱点を分析
        # weak_list = self.weak_analyzer.analyze(test_results,3)
        # logger.info("Weak="+ str(weak_list))

        # # テスト結果（複数）からの上位３件での弱点で学習計画を立てる場合
        # # RAG（弱点に関連する情報を取得）
        # try:
        #   search_results = []
        #   for skill in weak_list:
        #     logger.info(skill)
        #     request = SearchKnowledgeInput(
        #         skill_code=skill,
        #         topic_code=topic,
        #         top=3
        #     )
        #     logger.info(request)
        #     search_results.append(self.search_repository.search(request))

        # # テスト結果（複数）からの全ての弱点で学習計画を立てる場合
        # # # RAG（弱点に関連する情報を取得）
        # # try:
        # #   search_results = []
        # #   for skill in weak_list:
        # #     logger.info(skill)
        # #     request = SearchKnowledgeInput(
        # #         query=skill,
        # #         topic_code=topic,
        # #         top=3
        # #     )
        # #     logger.info(request)
        # #     search_results.append(self.search_repository.search(request))
          
        # # # テスト結果（複数）から最も弱い弱点で学習計画を立てる場合
        # # weakest_skill = min(
        # #     weak_list,
        # #     key=lambda weak_list_item: weak_list_item["correct_rate"]
        # # )
        # # # RAG（弱点に関連する情報を取得）
        # # try:
        # #   search_results = []
        # #   logger.info(weakest_skill)
        # #   request = SearchKnowledgeInput(
        # #       query=weakest_skill["skill"],
        # #       topic_code=topic,
        # #       top=3
        # #   )
        # #   logger.info(request)
        # #   search_results.append(self.search_repository.search(request))

        #   # # RAGへの検索条件モデル
        #   # input_json = {
        #   #   "query":"pythonのif文を学習する",
        #   #   "topic_code":"python",
        #   #   "top":3
        #   # }
        #   # rag_input = SearchKnowledgeInput.model_validate(input_json)

        #   # # RAGからの根拠情報モデル
        #   # citation_json = {
        #   #     "title": "Python入門.pdf",
        #   #     "header_1": "条件分岐",
        #   #     "header_2": "if文",
        #   #     "source_path": "/python/if.md"
        #   # }
        #   # citation = SearchCitation.model_validate(citation_json)

        #   # # RAGからの検索結果（１件）モデル
        #   # search_hit_json = {
        #   #     "content":
        #   #         "if文は条件によって処理を分岐する構文です。",
        #   #     "citation": {
        #   #         "title": "Python入門.pdf",
        #   #         "header_1": "条件分岐",
        #   #         "header_2": "if文",
        #   #         "source_path": "/python/if.md"
        #   #     },
        #   #     "score": 3.5
        #   # }
        #   # citation = SearchHit.model_validate(search_hit_json)

        #   # # RAG検索結果
        #   # search_result_json = {
        #   #     "query": "if文",
        #   #     "topic_code": "python",
        #   #     "hits": [
        #   #         {
        #   #             "content": "if文は条件によって処理を分岐する構文です。",
        #   #             "citation": {
        #   #                 "title": "Python入門.pdf",
        #   #                 "header_1": "条件分岐",
        #   #                 "header_2": "if文",
        #   #                 "source_path": "/python/if.md"
        #   #             },
        #   #             "score": 3.5
        #   #         }
        #   #     ]
        #   # }
        #   # search_result = SearchKnowledgeResult.model_validate(search_result_json)

        # except Exception as ex:
        #   # RAG検索エラー
        #   logger.exception(ex)
        #   return {
        #     "status": "error",
        #     "error": {
        #       "code": "RAG_SEARCH_RESPONSE",
        #       "message": "RAG検索項目チェックエラー"
        #     }
        #   }
        # <---------------------LearningMaterialCollectorに切り出し


        # *********  LearningPlan にてモデル化   --------->
        # 仮にLLMレスポンスを自前でチェックしたら・・・・↓↓すごい大変！   
        # # LLM レスポンスに items　が存在することをチェック
        # if "items" not in plan_json:
        #   return {
        #     "status": "error",
        #     "error": {
        #       "code": "INVALID_AI_RESPONSE",
        #       "message": "items が存在しません"
        #     }
        #   }
        # # LLM レスポンス：items　がListであることをチェック
        # items = plan_json["items"]
        # logger.info(type(items))
        # if not isinstance(items, list):
        #   return {
        #     "status": "error",
        #     "error": {
        #       "code": "INVALID_AI_RESPONSE",
        #       "message": "items は list 型である必要があります"
        #     }
        #   }
        # # LLM レスポンス：itemsのList要素が dict型であることをチェック
        # first_item = items[0]
        # if not isinstance(first_item, dict):
        #   return {
        #     "status": "error",
        #     "error": {
        #       "code": "INVALID_AI_RESPONSE",
        #       "message": "items の要素は dict 型である必要があります"
        #     }
        # }
        # # LLM レスポンス：itemsのList要素のdict型に各項目が存在することをチェック
        # required_keys = [
        #   "skill",
        #   "priority",
        #   "reason"
        # ]
        # for key in required_keys:
        #   if key not in first_item:
        #     return {
        #       "status": "error",
        #       "error": {
        #         "code": "INVALID_AI_RESPONSE",
        #         "message": f"{key} が存在しません"
        #       }
        #   }
        #   # priorityの設定値が int型であること
        #   if not isinstance(first_item["priority"], int):
        #     return {
        #       "status": "error",
        #       "error": {
        #         "code": "INVALID_AI_RESPONSE",
        #         "message": "priority は int 型である必要があります"
        #       }
        #     }
        # <----------------  LearningPlan にてモデル化 
