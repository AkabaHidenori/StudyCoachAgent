import logging
from src.domain.study_plan.plan_models import TestResult,SearchHistory,WeakSkill

# テスト結果・検索履歴からルールベースでの弱点スキルを選定する
# ・弱点スコアは、テスト結果（100-点数）＋検索回数×5　でスコア化する
# ・弱点スキルの判断（ルール）は以下のとおりとして、弱点スコアの上位件数（引数指定）のスキルを返却
#   ・弱点スコアが80以上
#   ・テスト結果が赤点（30以下）
#   ・テスト結果が50以下なのに、検索していない（学習が進んでいない）
#   ・検索回数が5回以上（理解がものになっていない）

class WeakSkillAnalyzer:
    # 弱点スキルの定義
    WEAK_SKILL_CONDITIONS = [
      lambda result: result.weakness_score >= 80,
      lambda result: result.correct_rate <= 30,
      lambda result: result.correct_rate <= 50 and result.search_count == 0,
      lambda result: result.search_count >= 5
    ]

    def __init__(self,logger: logging.Logger):
        self.logger = logger

    # 弱点Skillを分析して返す
    def analyze(
        self,
        test_results: list[TestResult],
        skill_search_histories: list[SearchHistory],
        top:int
    ) -> list[WeakSkill]:

      self.logger.info("WeakSkillAnalyzer::analyze Call!!!!  ")

      # テスト結果と検索履歴リストをマップ化
      test_result_map = {
          tr.skill_code: tr
          for tr in test_results
      }
      search_history_map = {
          sh.skill_code: sh
          for sh in skill_search_histories
      }
      all_skill_codes = (
          set(test_result_map.keys())
          | set(search_history_map.keys())
      )

      # テスト結果と検索履歴リストを　Skill_code でマージして、WeakSkillへ展開
      weak_skills: list[WeakSkill] = []
      for skill_code in all_skill_codes:
          tr = test_result_map.get(skill_code)
          sh = search_history_map.get(skill_code)

          correct_rate = tr.correct_rate if tr else 100
          search_count = sh.search_count if sh else 0

          weak_skills.append(
              WeakSkill(
                  skill_code=skill_code,
                  correct_rate=correct_rate,
                  search_count=search_count,
                  # 弱点スコアは、テスト結果（100-点数）＋検索回数×5　でスコア化
                  weakness_score=(100 - correct_rate)+ search_count * 5
              )
          )
    # 弱点スキルの条件を満たすもので、弱点スコアの上位件数（top)で絞り込む
      sort_weak_skills = sorted(
        weak_skills,
        key=lambda result: result.weakness_score,
        reverse=True
      )
      weak_list = [
          result
          for result in sort_weak_skills
          if any(condition(result) for condition in self.WEAK_SKILL_CONDITIONS)
      ][:top]

      return weak_list