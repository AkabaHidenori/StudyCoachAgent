import json
import logging
from src.domain.study_plan.plan_models import *
from src.domain.study_plan.plan_prompt_builder import PromptBuilder
from src.domain.study_plan.llm_driver_interface import ILlmDriver

# 学習計画作成オーケストレータ―
class StudyCoachPlannerAgent:
    def __init__(self,llm_driver: ILlmDriver,logger: logging.Logger):
        self.logger = logger
        self.llm_driver = llm_driver

    def _execute_plan_prompt(self,prompt: str,plan_type: str) -> ExecutionPlanList:
        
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

        # LLM実行順の判定結果確認
        for item in execution.items:
            self.logger.info(
                f"""実行順の判定結果（{plan_type}）
                type={item.type}
                step={item.steps}
                reason={item.reason}
                input={item.input}
                output={item.output}
                """
            )
        return execution
    
    # 初期Agent実行計画
    def plan(self, 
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

        return self._execute_plan_prompt(prompt,"初回計画")

    # Agent実行計画の再計画
    def replan(self,topic: str,
               workflow_state: WorkflowState,
               event: WorkflowEvent
               ) -> ExecutionPlanList:
      self.logger.info("StudyCoachPlannerAgent::replan Call!!!!  ")
      self.logger.info(f"StudyCoachPlannerAgent::replan 発生イベント：{event.event_type}")
      self.logger.info(f"StudyCoachPlannerAgent::replan 　　教材件数：{workflow_state.material_count}")
      self.logger.info(f"StudyCoachPlannerAgent::replan 　再計画回数：{workflow_state.retry_count}")

      # LLMプロンプト作成
      prompt = PromptBuilder.build_execution_replan_prompt(
          topic,
          workflow_state,
          event
      ) 
      # self.logger.info(f"StudyCoachPlannerAgent replan Prompt:{prompt}")
    
      return self._execute_plan_prompt(prompt,"再計画")
    