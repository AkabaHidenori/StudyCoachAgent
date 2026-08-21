import json
import logging
from src.domain.study_plan.plan_models import TestResult,SearchHistory,PrioritySkill,SearchKnowledgeResult,LearningPlan
from src.domain.study_plan.plan_prompt_builder import PromptBuilder
from src.domain.study_plan.llm_driver import ILlmDriver

# LLM：学習計画の提案
# 学習スキル・RAG検索結果からLLM側で学習計画の提案を生成する
class LearningPlannerAgent:

    def __init__(self,llm_driver: ILlmDriver,logger: logging.Logger):
        self.logger = logger
        self.llm_driver = llm_driver

    def create_plan(
        self,
        topic:str,
        test_results: list[TestResult],
        search_histories: list[SearchHistory],
        learning_skills: list[PrioritySkill],
        knowledgeResult: list[SearchKnowledgeResult]
    ) -> LearningPlan:
        self.logger.info("LearningPlannerAgent::create_plan Call!!!!  ")

        # LLMプロンプト作成
        prompt = PromptBuilder.build_learning_plan_prompt(
            topic,
            test_results,
            search_histories,
            learning_skills,
            knowledgeResult
        ) 
        # self.logger.info(f"LearningPlannerAgent Prompt:{prompt}")
      
        # LLM呼び出し
        response_text = self.llm_driver.generate(prompt)
        # self.logger.info(f"LearningPlannerAgent Response output: {response_text}")
            
        # LLMレスポンスの入力チェック
        try:
          # JOSN形式に展開
          plan_json = json.loads(response_text)
          # 項目の構造／型／業務ルールのチェック
          plan = LearningPlan.model_validate(plan_json)
        except json.JSONDecodeError as ex:
          # JSON形式不正
          self.logger.error(ex)
          self.logger.exception(response_text)
          raise ValueError("LearningPlannerAgent response json format error") from ex
        except Exception as ex:
          # レスポンス項目チェック不正
          self.logger.exception(ex)
          self.logger.exception(response_text)
          raise ValueError("LearningPlannerAgent response validation error") from ex

        return plan

       