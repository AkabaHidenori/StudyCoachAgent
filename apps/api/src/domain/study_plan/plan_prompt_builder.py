# 学習計画作成プロンプト
from src.domain.study_plan.plan_models import *
from src.domain.study_plan.plan_repository import *

class PromptBuilder:

    # テスト結果の展開
    @staticmethod
    def build_test_result(test_results: list[TestResult]) -> str:
      test_context =[]
      test_context.append("【テスト結果】")
      for test_item in test_results:
        test_context.append(f"""    スキル名（{test_item.skill_code}）:{test_item.correct_rate}点""")
      return "\n".join(test_context)

    # 検索結果の展開    
    @staticmethod
    def build_search_history(search_histories: list[SearchHistory]) -> str:
      history_context =[]
      history_context.append("【検索回数】")
      for history_item in search_histories:
        history_context.append(f"""    スキル名（{history_item.skill_code}）:{history_item.search_count}回""")
      return "\n".join(history_context)

    # 弱点スキルの展開    
    @staticmethod
    def build_weak_skill(weak_skills: list[WeakSkill]) -> str:
      weak_skill_context =[]
      weak_skill_context.append("【弱点スキル】")
      for skill_item in weak_skills:
        weak_skill_context.append(f"""
　スキル名（{skill_item.skill_code}）:　
　正答率：{skill_item.correct_rate}％
　検索回数：{skill_item.search_count}回
　弱点スコア：{skill_item.weakness_score}点""")
      return "\n".join(weak_skill_context)

    # 学習スキルの展開
    @staticmethod
    def build_learning_skill(learning_skills: list[PrioritySkill]) -> str:
      learning_skill_context =[]
      learning_skill_context.append("【学習スキル】")
      for skill_item in learning_skills:
        learning_skill_context.append(f"""
　スキル名（{skill_item.skill_code}）:
　優先順位：{skill_item.priority}
　理由：{skill_item.reason}""")
      return "\n".join(learning_skill_context)

    # RAG検索結果（参考資料）の展開
    @staticmethod
    def build_rag_context(search_results: list[SearchKnowledgeResult]) -> str:
      rag_context_item = []
      rag_context_item.append("【学習教材】")
      for search_result in search_results:
        rag_context_item.append(f"""------------------------------------------------
　スキル名（{search_result.skill_code}）:　""")
        if len(search_result.hits) == 0:
          rag_context_item.append(f"""
  【参考資料なし】"""
          )
        for hit in search_result.hits:
          rag_context_item.append(f"""
  【資料名】
   {hit.citation.title}
  【ヘッダ１】
   {hit.citation.header_1}
  【ヘッダ２】
   {hit.citation.header_2}
  【ヘッダ３】
   {hit.citation.header_3}
  【ソースパス】
   {hit.citation.source_path}
  【スコア】
   {hit.score}
  【教材本文】
   {hit.content}
          """
          )
      return "\n".join(rag_context_item)

    # 学習スキル判定(LLM分析)用プロンプト作成
    @staticmethod
    def build_skill_analysis_prompt(
        topic: str,
        weak_skills: list[WeakSkill]
    ) -> str:

      weak_skill = PromptBuilder.build_weak_skill(weak_skills)
      return f"""
役割：
  あなたは教育経験10年以上のStudy Coachです。

目的：
  学習者のテスト結果、検索回数、弱点スキル、学習を分析し、学習対象スキルの優先順位を決定してください

現在の学習状況：
【学習対象】{topic}
{weak_skill}

ルール:
- 一般的な学習順序を考慮した上で、学習対象スキル「スキル名:skill_code」に対して、優先順位:priorityを決定してその理由:reasonを回答する
- 「回数」は「理解できずに調べた回数」を表す
- 「回数」が多い場合、そのスキルに対する疑問や課題が多い可能性がある
- 但し、「回数」が 0 の場合は、「正答率」とあわせて評価する
    例）「正答率」が低いのに「回数=0」は学習不足であると判断する
- 以下指標は参考値として、優先順位を決定する
-   ・「弱点スコア」が高いほど、理解度が低いことを示す
-   ・「正答率」が低いほど、学習が進んでいないことを示す
-   ・「回数」が多い場合は、当該スキルに対する関心・疑問・課題が多いと判断する
- 「スキル名」に提案されたスキルについてのみ回答する
- 「スキル名」は、学習優先度が高い３件に絞り込み回答する
- [skill_code]には、[スキル名]を設定する
- [priority]には、選定[skill_code]に対する学習優先度を設定する
- [priority]は1が最高とする
- [priority]は重複禁止とする
- [priority]は1から順に昇順に設定すること
- [reason]には、選定[skill_code]の理由を設定する
- 必ず、JSON形式で回答する

回答例：
{{
  "items":[
    {{
      "skill_code":"conditionals",
      "priority":1,
      "reason":"一般的に、基礎理解に最重要なスキルであり、早期に習得が必要"
    }},
    {{
      "skill_code":"loops",
      "priority":2,
      "reason":"検索回数も多いにも関わらず、正答率も低く、苦手分野である"
    }},
    {{
      "skill_code":"pydantic,json",
      "priority":3,
      "reason":"正答率も低いにも関わらず関心が低い為、動機付けが必要"
    }}
  ]
}}

出力形式：
以下のJSON形式のみで回答してください。
{{
"items":[
{{
"skill_code":"スキル名",
"priority":1,
"reason":"理由"
}}
]
}}
"""

    # 学習計画の提案（LLM生成）用プロンプト作成
    @staticmethod
    def build_learning_plan_prompt(
        topic: str,
        test_results: list[TestResult],
        search_histories: list[WeakSkill],
        learning_skills: list[PrioritySkill],
        search_results: list[SearchKnowledgeResult]
    ) -> str:

      # テスト結果の展開
      test_result = PromptBuilder.build_test_result(test_results)
      # 検索履歴の展開
      search_history = PromptBuilder.build_search_history(search_histories)
      # 弱点スキルの展開
      learning_skill = PromptBuilder.build_learning_skill(learning_skills)
      # RAG検索結果（教材資料）の展開
      rag_context = PromptBuilder.build_rag_context(search_results)

      return f"""
役割：
  あなたは教育経験10年以上のStudy Coachです。

目的：
  学習スキルに対して、学習教材を参照して学習計画を作成してください

前提情報：
【学習対象】{topic}
{learning_skill}

学習教材:
{rag_context}
------------------------------------------------

ルール:
- 学習スキルに記載されたスキルに対して、学習計画を提案する
- 学習教材に記載された内容のみで、学習計画を提案すること
- [skill_code]には、学習スキルの[スキル名]を設定する
- [priority]には、学習スキルの[優先度]を設定する
- [reason]には、学習スキルの[理由]を設定する
- [material]には、学習計画提案時に参照した学習教材の[資料名]を設定する
- [plan]には、学習計画の提案内容を設定する

回答例：
{{
  "items":[
    {{
      "skill_code":"file-io",
      "priority":1,
      "reason":"正答率が20%と低く、基礎理解に最重要スキルであるため"
      "materials":"file-io.md"
      "plan":"open()で利用される主なモードから学習すると良い"
    }},
    {{
      "skill_code":"json-and-settings",
      "priority":2,
      "reason":"正答率が30%と低く、基礎理解に最重要スキルであるため"
      "materials":"json-and-settings.md"
      "plan":"利用するケースを把握し、実装イメージを学習すると良い"
    }},
    {{
      "skill_code":"classes-and-objects",
      "priority":3,
      "reason":"正答率が70%であるが、クラス設計の前提となるため"
      "materials":"オブジェクト指向.pdf"
      "plan":"クラスを学ぶ前に、オブジェクト指向プログラミング（OOP）で使われる基本用語を整理すると良い"
    }}
  ]
}}

出力形式：
以下のJSON形式のみで回答してください。
{{
"items":[
{{
"skill_code":"スキル名",
"priority":1,
"reason":"理由",
"materials":"学習教材の資料名",
"plan":"提案内容"
}}
]
}}
"""

    # 学習計画作成オーケストレータ―（LLM生成）用プロンプト作成
    @staticmethod
    def build_execution_plan_prompt(
        topic: str,
        test_results: list[TestResult],
        search_histories: list[WeakSkill]
                ) -> str:

      # テスト結果の展開
      test_result = PromptBuilder.build_test_result(test_results)
      # 検索履歴の展開
      search_history = PromptBuilder.build_search_history(search_histories)

      return f"""
あなたは学習支援エージェントの司令塔です。
適切な学習計画作成にあたり、利用者の「テスト結果・検索回数」の内容から、
利用可能なAgentの実行順を決定します。

利用可能なAgent：
Agent名：weak_skill_analysis
   テスト結果と検索回数から、弱点スキルを抽出するエージェントです。
   実行条件：
   　テスト結果または検索回数の何れかが存在する
   入力：
   　テスト結果：test_results
   　検索回数：search_histories
   　上位件数：top
   出力：
   　弱点スキル：weak_skills

Agent名：skill_advice
   学習するべきスキルを決定するエージェントです。
   実行条件：
   　弱点スキルが存在する
   入力：
   　学習トピック：topic
   　弱点スキル：weak_skills
   出力：
   　学習優先スキル：priority_skills

Agent名：basic_skill
   初回学習者が学習するべきスキルを決定するエージェントです。
   実行条件：
   　テスト結果または検索回数が存在しない
   入力：
   　学習トピック：topic
   出力：
   　学習優先スキル：priority_skills

Agent名：material_collect
   学習スキルに対する学習教材の収集を行うエージェントです。
   実行条件：
   　学習対象スキルが決定している
   入力：
   　学習トピック：topic
   　学習優先スキル：priority_skills
   出力：
   　学習教材：knowledge_results

{test_result}

{search_history}

ルール:
- 利用可能なAgentに記載の「Agent名」のみで実行順に回答する
- Agentは必要と判断した場合のみ実行すること
- 不要なAgentは実行しなくてよい
- [steps]には「Agent名」を設定する
- [steps]は重複しないこと
- [reason]には実行順を決定した理由を設定する
- [input]には、実行「Agent名」に記載された入力をリスト形式で設定する
- [output]には、実行「Agent名」に記載された出力を設定する

出力形式：
以下のJSON形式のみで回答してください。
{{
"items":[
{{
  "steps":"Agent名",
  "reason":"理由",
  "input":"入力",
  "output":"出力"
}}
]
}}

回答例：
{{
"items":[
{{
  "steps":"basic_skill",
  "reason":"テスト結果・検索回数が存在せず、初回学習向けの学習対象スキルを決定する",
  "input":["topic"],
  "output":"priority_skills"
}},
{{
  "steps":"material_collect",
  "reason":"学習対象スキルを決定した後で、学習対象スキルに対する教材を収集する",
  "input":["topic","priority_skills"],
  "output":"knowledge_results"
}}
]
}}
"""

# 学習教材の取得件数（状態）にて再評価を実施する場合
    # 学習計画作成オーケストレータ―（LLM生成）再計画用プロンプト作成
    @staticmethod
    def build_execution_replan_prompt(
        topic: str,
        workflow_state: dict
      ) -> str:

      return f"""
あなたは学習支援エージェントの司令塔です。
学習教材件数から、利用可能なAgentにて、次に実行するAgent実行順を決定します。

学習教材件数：{workflow_state["material_count"]}
再計画回数　：{workflow_state["retry_count"]}

利用可能なAgent：
Agent名：basic_skill
   初回学習者が学習するべきスキルを決定するエージェントです。
   実行条件：
   　実行アクションが"basic_skill"の場合実行する
   入力：
   　学習トピック：topic
   出力：
   　学習優先スキル：priority_skills

Agent名：material_collect
   初回学習者が学習するスキルに対する学習教材の収集を行うエージェントです。
   実行条件：
   　実行アクションが"basic_skill"の場合実行する
   　学習対象スキルが決定している
   入力：
   　学習トピック：topic
   　学習優先スキル：priority_skills
   出力：
   　学習教材：knowledge_results

Agent名：learning_plan
   学習教材から、学習計画を作成するエージェントです。
   実行条件：
   　最後に実行する
   入力：
   　学習トピック：topic
   　テスト結果：test_results
   　検索回数：search_histories
   　学習優先スキル：priority_skills
   　学習教材：knowledge_results
   出力：
   　学習計画：learning_plans

ルール:
- 利用可能なAgentに記載の「Agent名」のみで実行順に回答する
- Agentは必要と判断した場合のみ実行すること
- 不要なAgentは実行しなくてよい
- [steps]には「Agent名」を設定する
- [steps]は重複しないこと
- [reason]には実行順を決定した理由を設定する
- [input]には、実行「Agent名」に記載された入力をリスト形式で設定する
- [output]には、実行「Agent名」に記載された出力を設定する
- 学習教材件数が0件の場合は、初回学習者として判断する
- 学習教材件数が0件以外の場合は、初回学習者ではない
- 学習教材件数が0件以外の場合は、学習教材収集済状態と判断して、実行順を回答する
- 再計画回数が2以上の場合は、「Agent名：learning_plan」のみ実行する

出力形式：
以下のJSON形式のみで回答してください。
{{
"items":[
{{
  "steps":"Agent名",
  "reason":"理由",
  "input":"入力",
  "output":"出力"
}}
]
}}

回答例：
{{
"items":[
{{
  "steps":"basic_skill",
  "reason":"初回学習者であり、初回学習向けの学習対象スキルを決定する必要がある",
  "input":["topic"],
  "output":"priority_skills"
}},
{{
  "steps":"material_collect",
  "reason":"初回学習向けの学習対象スキルに対する教材を収集する",
  "input":["topic","priority_skills"],
  "output":"knowledge_results"
}},
{{
  "steps":"learning_plan",
  "reason":"学習教材収集後に、学習計画を提案する",
  "input":["topic","test_results","search_histories","priority_skills","knowledge_results"],
  "output":"learning_plans"
}}
]
}}
"""

# MaterialSearchReviewAgentでの再評価を実施する場合
#     # 学習計画作成オーケストレータ―（LLM生成）用プロンプト作成
#     @staticmethod
#     def build_execution_plan_prompt(
#         topic: str,
#         test_results: list[TestResult],
#         search_histories: list[WeakSkill]
#                 ) -> str:

#       # テスト結果の展開
#       test_result = PromptBuilder.build_test_result(test_results)
#       # 検索履歴の展開
#       search_history = PromptBuilder.build_search_history(search_histories)

#       return f"""
# あなたは学習支援エージェントの司令塔です。
# 適切な学習計画作成にあたり、利用者の「テスト結果・検索回数」の内容から、
# 利用可能なAgentの実行順を決定します。

# 利用可能なAgent：
# Agent名：weak_skill_analysis
#    テスト結果と検索回数から、弱点スキルを抽出するエージェントです。
#    実行条件：
#    　テスト結果または検索回数の何れかが存在する
#    入力：
#    　テスト結果：test_results
#    　検索回数：search_histories
#    　上位件数：top
#    出力：
#    　弱点スキル：weak_skills

# Agent名：skill_advice
#    学習するべきスキルを決定するエージェントです。
#    実行条件：
#    　弱点スキルが存在する
#    入力：
#    　学習トピック：topic
#    　弱点スキル：weak_skills
#    出力：
#    　学習優先スキル：priority_skills

# Agent名：basic_skill
#    初回学習者が学習するべきスキルを決定するエージェントです。
#    実行条件：
#    　テスト結果または検索回数が存在しない
#    入力：
#    　学習トピック：topic
#    出力：
#    　学習優先スキル：priority_skills

# Agent名：material_collect
#    学習スキルに対する学習教材の収集を行うエージェントです。
#    実行条件：
#    　学習対象スキルが決定している
#    入力：
#    　学習トピック：topic
#    　学習優先スキル：priority_skills
#    出力：
#    　学習教材：knowledge_results

# Agent名：material_review
#    学習教材の件数を評価するエージェントです。
#    実行条件：
#    　学習教材の収集エージェント実行後に行う。
#    入力：
#    　学習教材：knowledge_results
#    出力：
#    　学習教材評価結果：review_result

# {test_result}

# {search_history}

# ルール:
# - 利用可能なAgentに記載の「Agent名」のみで実行順に回答する
# - Agentは必要と判断した場合のみ実行すること
# - 不要なAgentは実行しなくてよい
# - [steps]には「Agent名」を設定する
# - [steps]は重複しないこと
# - [reason]には実行順を決定した理由を設定する
# - [input]には、実行「Agent名」に記載された入力をリスト形式で設定する
# - [output]には、実行「Agent名」に記載された出力を設定する

# 出力形式：
# 以下のJSON形式のみで回答してください。
# {{
# "items":[
# {{
#   "steps":"Agent名",
#   "reason":"理由",
#   "input":"入力",
#   "output":"出力"
# }}
# ]
# }}

# 回答例：
# {{
# "items":[
# {{
#   "steps":"basic_skill",
#   "reason":"テスト結果・検索回数が存在せず、初回学習向けの学習対象スキルを決定する",
#   "input":["topic"],
#   "output":"priority_skills"
# }},
# {{
#   "steps":"material_collect",
#   "reason":"学習対象スキルを決定した後で、学習対象スキルに対する教材を収集する",
#   "input":["topic","priority_skills"],
#   "output":"knowledge_results"
# }},
# {{
#   "steps":"material_review",
#   "reason":"学習教材収集後に学習教材の件数を評価する",
#   "input":["knowledge_results"],
#   "output":"review_result"
# }}
# ]
# }}
# """


#     # 学習計画作成オーケストレータ―（LLM生成）再計画用プロンプト作成
#     @staticmethod
#     def build_execution_replan_prompt(
#         topic: str,
#         review_result: ReviewResult
#       ) -> str:

#       return f"""
# あなたは学習支援エージェントの司令塔です。
# 実行アクションから、利用可能なAgentの実行順を決定します。

# 実行アクション：
# {review_result.next_action}

# 利用可能なAgent：
# Agent名：basic_skill
#    初回学習者が学習するべきスキルを決定するエージェントです。
#    実行条件：
#    　実行アクションが"basic_skill"の場合実行する
#    入力：
#    　学習トピック：topic
#    出力：
#    　学習優先スキル：priority_skills

# Agent名：material_collect
#    初回学習者が学習するスキルに対する学習教材の収集を行うエージェントです。
#    実行条件：
#    　実行アクションが"basic_skill"の場合実行する
#    　学習対象スキルが決定している
#    入力：
#    　学習トピック：topic
#    　学習優先スキル：priority_skills
#    出力：
#    　学習教材：knowledge_results

# Agent名：learning_plan
#    学習教材から、学習計画を作成するエージェントです。
#    実行条件：
#    　最後に実行する
#    入力：
#    　学習トピック：topic
#    　テスト結果：test_results
#    　検索回数：search_histories
#    　学習優先スキル：priority_skills
#    　学習教材：knowledge_results
#    出力：
#    　学習計画：learning_plans

# ルール:
# - 利用可能なAgentに記載の「Agent名」のみで実行順に回答する
# - Agentは必要と判断した場合のみ実行すること
# - 不要なAgentは実行しなくてよい
# - [steps]には「Agent名」を設定する
# - [steps]は重複しないこと
# - [reason]には実行順を決定した理由を設定する
# - [input]には、実行「Agent名」に記載された入力をリスト形式で設定する
# - [output]には、実行「Agent名」に記載された出力を設定する
# - 実行アクションが"basic_skill"の場合は、初回学習者として判断する
# - 実行アクションが"learning_plan"の場合は、初回学習者ではない
# - 実行アクションが"learning_plan"の場合は、学習教材収集済状態と判断して、実行順を回答する

# 出力形式：
# 以下のJSON形式のみで回答してください。
# {{
# "items":[
# {{
#   "steps":"Agent名",
#   "reason":"理由",
#   "input":"入力",
#   "output":"出力"
# }}
# ]
# }}

# 回答例：
# {{
# "items":[
# {{
#   "steps":"basic_skill",
#   "reason":"初回学習者であり、初回学習向けの学習対象スキルを決定する必要がある",
#   "input":["topic"],
#   "output":"priority_skills"
# }},
# {{
#   "steps":"material_collect",
#   "reason":"初回学習向けの学習対象スキルに対する教材を収集する",
#   "input":["topic","priority_skills"],
#   "output":"knowledge_results"
# }},
# {{
#   "steps":"learning_plan",
#   "reason":"学習教材収集後に、学習計画を提案する",
#   "input":["topic","test_results","search_histories","priority_skills","knowledge_results"],
#   "output":"learning_plans"
# }}
# ]
# }}
# """