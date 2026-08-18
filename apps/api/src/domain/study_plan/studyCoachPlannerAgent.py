import json
import logging
from src.domain.study_plan.plan_models import *
from src.domain.study_plan.plan_prompt_builder import *
from src.domain.study_plan.llm_driver_interface import *

# 学習計画作成オーケストレータ―
class StudyCoachPlannerAgent:
    def __init__(self,llm_driver: ILlmDriver,logger: logging.Logger):
        self.logger = logger
        self.llm_driver = llm_driver

    def execution_plan(self, 
                    topic: str,
                    test_results: list[TestResult],
                    skill_search_histories: list[SearchHistory]
                    ) ->ExecutionPlanList:
        self.logger.info("StudyCoachPlannerAgent::execution_plan Call!!!!  ")

        # LLMプロンプト作成
        prompt = PromptBuilder.build_execution_plan_prompt(
            topic,
            test_results,
            skill_search_histories
        ) 
        # self.logger.info(f"StudyCoachPlannerAgent Prompt:{prompt}")
      
        # LLM呼び出し
        response_text = self.llm_driver.generate(prompt)
        # self.logger.info(f"StudyCoachPlannerAgent Response output: {response_text}")
            
        # LLMレスポンスの入力チェック
        try:
          # JOSN形式に展開
          execution_json = json.loads(response_text)
          # 項目の構造／型／業務ルールのチェック
          execution = ExecutionPlanList.model_validate(execution_json)
        except json.JSONDecodeError as ex:
          # JSON形式不正
          self.logger.error(ex)
          self.logger.exception(response_text)
          raise ValueError("StudyCoachPlannerAgent response json format error") from ex
        except Exception as ex:
          # レスポンス項目チェック不正
          self.logger.exception(ex)
          self.logger.exception(response_text)
          raise ValueError("StudyCoachPlannerAgent response validation error") from ex

        return execution