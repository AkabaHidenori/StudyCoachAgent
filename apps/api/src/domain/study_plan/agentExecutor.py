
# AgentDefinitionの採用にてアダプターは全て不要となった
# from src.domain.study_plan.weakSkillAnalyzer import *
# from src.domain.study_plan.skillAdvisorAgent import *
# from src.domain.study_plan.learningMaterialCollector import *
# from src.domain.study_plan.learningPlannerAgent import *

# # LearningPlannerAgentのアダプター
# class LearningPlannerAgentExecutor:

#     def __init__(
#         self,
#         planner: LearningPlannerAgent
#     ):
#         self.planner = planner

#     def execute(
#         self,
#         context: dict,
#         step: ExecutionPlan
#     ):

#         inputs = {
#             key: context[key]
#             for key in step.input
#         }

#         return self.planner.create_plan(
#             inputs["topic"],
#             inputs["test_results"],
#             inputs["search_histories"],
#             inputs["priority_skills"],
#             inputs["knowledge_results"]
#         )
    
# # LearningMaterialCollectorのアダプター
# class LearningMaterialCollectorExecutor:

#     def __init__(
#         self,
#         collector: LearningMaterialCollector
#     ):
#         self.collector = collector

#     def execute(
#         self,
#         context: dict,
#         step: ExecutionPlan
#     ):

#         inputs = {
#             key: context[key]
#             for key in step.input
#         }

#         return self.collector.collect(
#             inputs["topic"],
#             inputs["priority_skills"]
#         )


# # BasicSkillAdvisorAgentのアダプター
# class BasicSkillAdvisorAgentExecutor:

#     def __init__(
#         self,
#         advisor: BasicSkillAdvisorAgent
#     ):
#         self.advisor = advisor

#     def execute(
#         self,
#         context: dict,
#         step: ExecutionPlan
#     ):

#         inputs = {
#             key: context[key]
#             for key in step.input
#         }

#         return self.advisor.advise(
#             inputs["topic"]
#         )

# # SkillAdvisorAgentのアダプター
# class SkillAdvisorAgentExecutor:

#     def __init__(
#         self,
#         advisor: SkillAdvisorAgent
#     ):
#         self.advisor = advisor

#     def execute(
#         self,
#         context: dict,
#         step: ExecutionPlan
#     ):

#         inputs = {
#             key: context[key]
#             for key in step.input
#         }

#         return self.advisor.advise(
#             inputs["topic"],
#             inputs["weak_skills"]
#         )

# # WeakSkillAnalyzerのアダプター
# class WeakSkillAnalyzerExecutor:

#     def __init__(
#         self,
#         analyzer: WeakSkillAnalyzer
#     ):
#         self.analyzer = analyzer

#     def execute(
#         self,
#         context: dict,
#         step: ExecutionPlan
#     ):

#         inputs = {
#             key: context[key]
#             for key in step.input
#         }

#         return self.analyzer.analyze(
#             inputs["test_results"],
#             inputs["search_histories"],
#             5
#         )