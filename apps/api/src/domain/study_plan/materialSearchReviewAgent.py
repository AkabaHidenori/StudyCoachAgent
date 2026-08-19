
# 学習教材収集状態で判断するため不要となる
# import logging
# from src.domain.study_plan.plan_models import *

# # 学習教材検索結果評価
# # 学習教材取得結果件数に応じて次起動Agentを決定する
# class MaterialSearchReviewAgent:
#       def __init__(self,logger: logging.Logger):
#         self.logger = logger

#       def review(self,knowledge_results: list[SearchKnowledgeResult]) -> ReviewResult:
#           self.logger.info("MaterialSearchReviewAgent::review Call!!!!  ")

#           total_count = 0
#           for result in knowledge_results:
#               total_count += len(result.hits)

#           if total_count == 0 :
#             return ReviewResult(
#                 next_action="basic_skill",
#                 reason="教材が取得できないため"
#             )
#           else:
#             return ReviewResult(
#                 next_action="learning_plan",
#                 reason="教材が取得できたため"
#             )
