# 学習計画作成サービス

import logging
from src.domain.study_plan.plan_models import *
from src.domain.study_plan.repository_interface  import IStudyPlanRepository,ISearchKnowledgeRepository
from src.domain.study_plan.llm_driver_interface import ILlmDriver
from src.domain.study_plan.learningMaterialCollector import LearningMaterialCollector
from src.domain.study_plan.weakSkillAnalyzer import WeakSkillAnalyzer
from src.domain.study_plan.learningMaterialCollector import LearningMaterialCollector
from src.domain.study_plan.skillAdvisorAgent import SkillAdvisorAgent
from src.domain.study_plan.learningPlannerAgent import LearningPlannerAgent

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

        # 検索履歴の取得
        skill_search_histories = self.repository.get_search_history(user_id,topic)
        
        # テスト結果の取得
        test_results = self.repository.get_latest_test_results(user_id,topic)

        # 上位５件の弱点スキルをルールベースで判断
        weak_analyzer = WeakSkillAnalyzer()
        weak_skills_list = weak_analyzer.analyze(test_results,skill_search_histories,5)
        
        # 学習スキル判定(LLM分析)
        skillAdvisor = SkillAdvisorAgent(self.llm_driver,self.logger)
        priority_skills = skillAdvisor.advise(topic,weak_skills_list)

        # 学習スキル教材のRAG検索
        learningMaterialCollector = LearningMaterialCollector(
           self.search_repository,
           self.logger)
        knowledge_result = learningMaterialCollector.collect(topic,priority_skills)

        # 学習計画の提案（LLM生成）
        learningPlanner = LearningPlannerAgent(self.llm_driver,self.logger)
        learning_plan = learningPlanner.create_plan(
           topic,
           test_results,
           skill_search_histories,
           priority_skills,
           knowledge_result)

        # 学習計画の返却
        return {
            "status": "success",
            "data": {
                "topic": topic,
                "items": [
                   item.model_dump() 
                   for item in learning_plan.items]
            }
        }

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
