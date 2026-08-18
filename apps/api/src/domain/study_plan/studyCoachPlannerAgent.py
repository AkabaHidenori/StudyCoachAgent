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

    # 初期Agent実行計画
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

        # LLM実行順の判定結果確認
        for item in execution.items:
            self.logger.info(
                f"""実行順の判定結果（初回計画）
                step={item.steps}
                reason={item.reason}
                input={item.input}
                output={item.output}
                """
            )

        return execution

    # Agent実行計画の再計画
    def replan(self,context:dict) -> ExecutionPlanList:
      self.logger.info("StudyCoachPlannerAgent::replan Call!!!!  ")

      # LLMプロンプト作成
      topic=context["topic"]
      workflow_state = context["workflow_state"]
      prompt = PromptBuilder.build_execution_replan_prompt(
          topic,
          workflow_state
      ) 
      # self.logger.info(f"StudyCoachPlannerAgent replan Prompt:{prompt}")
    
      # LLM呼び出し
      response_text = self.llm_driver.generate(prompt)
      # self.logger.info(f"StudyCoachPlannerAgent replan Response output: {response_text}")
          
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
        raise ValueError("StudyCoachPlannerAgent replan response json format error") from ex
      except Exception as ex:
        # レスポンス項目チェック不正
        self.logger.exception(ex)
        self.logger.exception(response_text)
        raise ValueError("StudyCoachPlannerAgent replan response validation error") from ex

      # LLM実行順の判定結果確認
      for item in execution.items:
          self.logger.info(
              f"""実行順の判定結果（再計画）
              step={item.steps}
              reason={item.reason}
              input={item.input}
              output={item.output}
              """
          )

      return execution
    
      # # Agent実行計画の再計画もLLMにて判断させる
      # review_result = context["review_result"]
      # plan_list = ExecutionPlanList (items=[])
      # # 学習教材が存在しない
      # if review_result.next_action == "basic_skill":
      #   plan_list.items.append(
      #     ExecutionPlan(steps="basic_skill",
      #                   reason="学習教材が存在しない為、初回学習向けの学習スキルを設定",
      #                   output="priority_skills",
      #                   input=["topic"]
      #                   )
      #                 )
      #   plan_list.items.append(
      #     ExecutionPlan(steps="material_collect",
      #                   reason="学習教材が存在しない為、初回学習向けの学習教材を収集",
      #                   output="knowledge_results",
      #                   input=["topic","priority_skills"]
      #                   )
      #                 )
      #   plan_list.items.append(
      #     ExecutionPlan(steps="learning_plan",
      #                   reason="学習教材が存在しない為、初回学習向けの学習教材で学習計画を提案",
      #                   output="learning_plans",
      #                   input=["topic","test_results","search_histories","priority_skills","knowledge_results"]
      #                   )
      #                 )

      # # 学習教材が整備済（学習計画提案Agentを実行）
      # else:
      #   plan_list.items.append(
      #     ExecutionPlan(steps="learning_plan",
      #                   reason="収集した学習教材で学習計画を提案",
      #                   output="learning_plans",
      #                   input=["topic","test_results","search_histories","priority_skills","knowledge_results"]
      #                   )
      #                 )

      # return plan_list