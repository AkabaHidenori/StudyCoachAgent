import json
import logging
from src.domain.study_plan.plan_models import WeakSkill,PrioritySkill,PrioritySkillList
from src.domain.study_plan.plan_prompt_builder import PromptBuilder
from src.domain.study_plan.llm_driver import ILlmDriver

# LLM：学習スキル判定
# ルールベースで選定した弱点スキルから、テスト結果・検索履歴等からLLM側で
# 学習スキルの判断を行う
class SkillAdvisorAgent:
    # コンストラクタ
    def __init__(self,llm_driver: ILlmDriver,logger: logging.Logger):
        self.logger = logger
        self.llm_driver = llm_driver

    # LLM：学習スキル判定
    def advise(
        self,
        topic:str,
        weak_skills: list[WeakSkill]
    ) -> list[PrioritySkill]:
      self.logger.info("SkillAdvisorAgent::advise Call!!!!  ")

      # LLMプロンプト作成
      prompt = PromptBuilder.build_skill_analysis_prompt(
          topic,
          weak_skills
      ) 
      # self.logger.info(f"SkillAdvisorAgent Prompt:{prompt}")
      
      # LLM呼び出し
      response_text = self.llm_driver.generate(prompt)
      # self.logger.info(f"SkillAdvisorAgent Response output: {response_text}")

      # LLMレスポンスの入力チェック
      try:
        # JOSN形式に展開
        priority_skill_json = json.loads(response_text)
        # 項目の構造／型／業務ルールのチェック
        priority_skill_list = PrioritySkillList.model_validate(priority_skill_json)
      except json.JSONDecodeError as ex:
        # JSON形式不正
        self.logger.error(ex)
        self.logger.exception(response_text)
        raise ValueError("SkillAdvisorAgent response json format error") from ex
      except Exception as ex:
        # レスポンス項目チェック不正
        self.logger.exception(ex)
        self.logger.exception(response_text)
        raise ValueError("SkillAdvisorAgent response validation error") from ex

      # 学習計画の返却
      return priority_skill_list.items


# 初心者が学ぶべき学習スキル判定
class BasicSkillAdvisorAgent:
    def __init__(self,logger: logging.Logger):
        self.logger = logger

    def advise(self,topic:str) -> list[PrioritySkill]:
      self.logger.info("BasicSkillAdvisorAgent::advise Call!!!!  ")

      if topic=="python":
        response_text = """
{
"items":[
{
"skill_code":"classes,objects",
"priority":1,
"reason":"python初心者が学ぶべき必須スキル（その１）"
},
{
"skill_code":"test",
"priority":2,
"reason":"python初心者が学ぶべき必須スキル（その２）"
}
]
}
"""
      else:
        response_text = """
{
"items":[
{
"skill_code":"change,commit",
"priority":1,
"reason":"git初心者が学ぶべき必須スキル（その１）"
}
]
}
"""
      # LLMレスポンスの入力チェック
      try:
        # JOSN形式に展開
        priority_skill_json = json.loads(response_text)
        # 項目の構造／型／業務ルールのチェック
        priority_skill_list = PrioritySkillList.model_validate(priority_skill_json)
      except json.JSONDecodeError as ex:
        # JSON形式不正
        self.logger.error(ex)
        raise ValueError("SkillAdvisorAgent response json format error") from ex
      except Exception as ex:
        # レスポンス項目チェック不正
        self.logger.exception(ex)
        raise ValueError("SkillAdvisorAgent response validation error") from ex

      # 学習計画の返却
      return priority_skill_list.items

      

