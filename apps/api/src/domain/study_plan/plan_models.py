from typing import Literal
from pydantic import (
  BaseModel,
  Field,
  model_validator,
  field_validator
  )

# LLMからのレスポンス（JSON形式での各レコード）
class PlanItem(BaseModel):
    skill_code: str = Field(min_length=1)    #単一項目の型チェック・範囲チェックはここで実装可能
    priority: int = Field(ge=1,le=5)
    reason: str = Field(min_length=1)
    materials: str = Field(min_length=1)
    plan: str = Field(min_length=1)


    # skillの項目チェック
    @field_validator("skill_code")
    @classmethod
    def validate_skill_code(cls, value):
        # # Skillのチェックを実装するなら・・・
        # skill_list = ["conditionals","loops","if"]
        # if value not in skill_list :
        #     print(f"skill={value}")
        #     raise ValueError(
        #         "skillが不適切です"
        #     )           
        return value

# LLMからのレスポンス（JSON形式のリスト）
class LearningPlan(BaseModel):
    items: list[PlanItem]= Field(min_length=0,max_length=5)

    # レコードを跨る業務ルールもチェックできる( model_validatorはモデル全体、mode="after"　は項目チェック後 )
    # @model_validator()　なら　LearningPlan.model_validate()呼び出しで自動で呼び出される
    @model_validator(mode="after")
    def validate_priority(self):
        # リスト内包表記で展開
        priorities = [item.priority for item in self.items]
        # set（List）で重複除外して件数を比較⇒重複有無を検証
        if len(priorities) != len(set(priorities)):
            raise ValueError(
                "priorityは重複できません"
            )

        return self

# RAG検索条件
class SearchKnowledgeInput(BaseModel):
    query: str | None = Field(
        default=None,
        min_length=0,
        max_length=500
    ) 
    topic_code: Literal[
        "python",
        "git"
    ]
    top: int = Field(
        default=5,
        ge=1,
        le=10
    )
    skill_code: str | None = None

# RAG根拠情報
class SearchCitation(BaseModel):
    title: str
    header_1: str
    header_2: str | None = None
    header_3: str | None = None
    source_path: str

# RAG検索結果（１件）
class SearchHit(BaseModel):
    content: str = Field(
        description="Azure AI Searchのchunk"
    )
    citation: SearchCitation
    score: float | None = None

# RAG検索結果
class SearchKnowledgeResult(BaseModel):
    skill_code: str | None = None
    topic_code: str
    hits: list[SearchHit]

# 学習計画向けのテスト結果の検索結果
class TestResult(BaseModel):
    skill_code: str
    correct_rate: int

# 学習計画向けの用語検索履歴の検索結果
class SearchHistory(BaseModel):
    skill_code: str
    search_count: int

# 弱点スキル（ルールベースの判定結果）
class WeakSkill(BaseModel):
    skill_code: str
    weakness_score: int
    correct_rate: int
    search_count: int

# LLM学習スキル（AI判断結果）
class PrioritySkill(BaseModel):
    skill_code: str = Field(min_length=1)
    priority: int = Field(ge=1,le=5)
    reason: str = Field(min_length=1)

# LLM学習スキルからのレスポンス（JSON形式のリスト）
class PrioritySkillList(BaseModel):
    items: list[PrioritySkill]

# エージェント実行step設定（AI判断結果）
class ExecutionPlan(BaseModel):
    steps: str
    reason: str 
    output: str
    input : list[str] = []

    # stepsの項目チェック
    @field_validator("steps")
    @classmethod
    def validate_steps(cls, value):
        # 実行可能なstepsは4つのみ
        step_list = ["weak_skill_analysis","skill_advice","material_collect","learning_plan","basic_skill","material_review"]
        if value not in step_list :
            print(f"steps={value}")
            raise ValueError(
                "steps が不適切です"
            )          
        return value
    
# エージェント実行step設定のレスポンス（JSON形式のリスト）
class ExecutionPlanList(BaseModel):
    items: list[ExecutionPlan]

# エージェント実行step設定へのINPUT
class WorkflowState(BaseModel):
    material_count :int  = Field(ge=0)
    retry_count :int  = Field(ge=0)

# 学習教材収集状態で判断するため不要となる
# # 学習教材評価結果
# class ReviewResult(BaseModel):
#     next_action :Literal[
#         "basic_skill",
#         "learning_plan"
#     ]
#     reason :str
