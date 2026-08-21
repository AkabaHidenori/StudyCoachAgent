import logging
from typing import Protocol
from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizableTextQuery
from src.utils.db import SqlServerDatabase,execute_query
from src.domain.study_plan.plan_models import (TestResult,
                                               SearchHistory,
                                               SearchKnowledgeInput,
                                               SearchKnowledgeResult,
                                               SearchCitation,
                                               SearchHit)

class IStudyPlanRepository(Protocol):
    def get_latest_test_results(
        self,
        user_id: str,
        topic :str
    ) -> list:
        ...
    def get_search_history(
        self,
        user_id: str,
        topic :str
    ) -> list:
        ...

class ISearchKnowledgeRepository(Protocol):
    def search(
        self,
        request: SearchKnowledgeInput
    ) -> SearchKnowledgeResult:
        ...
# SQLServer版（DB接続）の学習計画用検索クラス
class SqlServerStudyPlanRepository:

    TEST_RESULT_QUERY = f"""
    SELECT
        SKILL_CODE,
        CAST(
            AVG(
                CASE
                    WHEN IS_CORRECT = 1
                    THEN 100.0
                    ELSE 0
                END
            ) AS INT
        ) AS CORRECT_RATE
    FROM TEST_RESULT
    WHERE USER_ID = "@@@" AND TOPIC_CODE = "XXX"
    GROUP BY SKILL_CODE                
    """

    TERM_SEARCH_HISTORY_QUERY = f"""
    SELECT
        SKILL_CODE,
        COUNT(SKILL_CODE) AS SEARCH_COUNT
    FROM TERM_SEARCH_HISTORY
    WHERE USER_ID = "@@@" AND TOPIC_CODE = "XXX"
    GROUP BY SKILL_CODE                
    """
    def __init__(self, db: SqlServerDatabase, logger: logging.Logger):
        self.db = db
        self.logger = logger

    # テスト結果の取得
    def get_latest_test_results(
        self,
        user_id: str,
        topic :str
    ) -> list[TestResult]:

        # テスト結果の検索
        queryStr = self.TEST_RESULT_QUERY.replace("@@@",user_id).replace("XXX",topic)
        with self.db.connection() as conn:
            search_list = execute_query(
                conn,
                queryStr,
                {"user_id": user_id, "topic": topic},
            )
        # 検索結果をTestResultにマッピング
        skill_results: list[TestResult] = [
            TestResult(
                skill_code=row["SKILL_CODE"],
                correct_rate=row["CORRECT_RATE"]
            )
            for row in search_list
        ]
        return skill_results
    
    # 検索履歴の取得
    def get_search_history(
        self,
        user_id: str,
        topic :str
    ) -> list[SearchHistory]:

        # テスト結果の検索
        queryStr = self.TERM_SEARCH_HISTORY_QUERY.replace("@@@",user_id).replace("XXX",topic)
        with self.db.connection() as conn:
            search_list = execute_query(
                conn,
                queryStr,
                {"user_id": user_id, "topic": topic},
            )
        # 検索結果をSearchHistoryにマッピング
        skill_results: list[SearchHistory] = [
            SearchHistory(
                skill_code=row["SKILL_CODE"],
                search_count=row["SEARCH_COUNT"]
            )
            for row in search_list
        ]
        return skill_results

# Fake版（固定値返却）の学習計画用検索クラス
class FakeStudyPlanRepository:

    def __init__(self, db: SqlServerDatabase, logger: logging.Logger):
        self.db = db
        self.logger = logger

    # テスト結果の取得（現時点はダミーで固定値返却）
    def get_latest_test_results(
        self,
        user_id: str,
        topic :str
    ) -> list[TestResult]:

        if user_id == "user001":
            return[]
        elif user_id == "user002":
            return [
                TestResult(skill_code="pydantic,json",correct_rate=50),
                TestResult(skill_code="test",correct_rate=80),
                TestResult(skill_code="conditionals",correct_rate=30),
                TestResult(skill_code="classes,objects",correct_rate=70),
                TestResult(skill_code="file_io",correct_rate=50),
                TestResult(skill_code="functions_advanced",correct_rate=60),
                TestResult(skill_code="classes,objects",correct_rate=10)
            ]
        else:
            return [
                TestResult(skill_code="classes",correct_rate=50),
                TestResult(skill_code="objects",correct_rate=10)
            ]

    # 検索履歴の取得（現時点はダミーで固定値返却）
    def get_search_history(
        self,
        user_id: str,
        topic :str
    ) -> list[SearchHistory]:
        
        if user_id == "user001":
            return[]
        elif user_id == "user002":
            return [
                SearchHistory(skill_code=f"file_io",search_count=10),
                SearchHistory(skill_code="conditionals",search_count=1),
                SearchHistory(skill_code=f"test",search_count=5),
                SearchHistory(skill_code=f"loop",search_count=5),
                SearchHistory(skill_code=f"functions_advanced",search_count=8),
                SearchHistory(skill_code=f"classes,objects",search_count=15)
            ]
        else:
            return []

# 検索ナレッジ（教材資材）のRAG検索クラス
class SearchKnowledgeRepository:

    # RAG検索の取得項目
    SEARCH_FIELDS = [
        "chunk",
        "title",
        "header_1",
        "header_2",
        "header_3",
        "topic_code",
        "skill_code",
        "source_path"
    ]
    SEMANTIC_CONFIGURATION = "study-content-index-bteam-semantic-configuration"
    VECTOR_FIELD = "text_vector"
    VECTOR_CANDIDATE_COUNT = 50

    # コンストラクタ
    def __init__(self, search_client:SearchClient, logger: logging.Logger):
        self.search_client = search_client
        self.logger=logger

    # RAG検索結果（学習資材）のマッピング
    def to_search_hit(self,document: dict[str, object]) -> SearchHit:
        return SearchHit(
            content=str(document["chunk"]),
            citation=SearchCitation(
                title=str(document["title"]),
                header_1=str(document["header_1"]),
                header_2=document.get("header_2") or None,
                header_3=document.get("header_3") or None,
                source_path=str(document["source_path"]),
            ),
            score=float(document["@search.score"])
            if document.get("@search.score") is not None
            else None,
        )

    # RAG検索（弱点スキルの学習資材を検索）
    def search(
        self,
        request: SearchKnowledgeInput
    ) -> SearchKnowledgeResult:
        
        # RAG検索条件設定
        filter_parts = []
        if request.topic_code:
            filter_parts.append(
                f"topic_code eq '{request.topic_code}'"
            )
            
        # skill でのフィルタを追加実装してみた
        if request.skill_code:
            filter_parts.append(
                # 完全一致での検索
                f"skill_code eq '{request.skill_code}' "

        #         # 部分一致で検索 
        #         # # 現在のメタデータ（skill_code）のインデックス定義では、
        #         # # 「種別＝String」　で、「検索可能オプション＝OFF」　なので、完全一致検索でしかフィルターできない。
        #         # #  ・「検索可能オプション＝ON」とすると、search.ismatch('classes', 'skill_code')　などで部分一致検索でのフィルターも可能となる
        #         # #  ・「種別＝Collection(Edm.String)」とすると、複数値の属性（classes とobjects）となり　[skill_code = classes]でのフィルターも可能となる
        #         # f"search.ismatch('{request.skill_code}', 'skill_code') "

            )
        if len(filter_parts) > 0:
            filter_text = " and ".join(filter_parts)
        else:
            filter_text = None

        # RAG検索
        self.logger.info("filter_text="+filter_text)
        results = self.search_client.search(
            # フルテキスト検索（文字列一致での検索）
            search_text=request.query,
# RAG検証ロジック  ----->
            # search_text="ファイルの削除",
            # search_mode="all",
# <----- RAG検証ロジック
             # ベクター検索（意味の近さで検索）
            vector_queries=[
                VectorizableTextQuery(
                    text=request.query,
# RAG検証ロジック  ----->
                    # text="API試験",
# <----- RAG検証ロジック
                    k_nearest_neighbors=self.VECTOR_CANDIDATE_COUNT,
                    fields=self.VECTOR_FIELD,
                )
            ],
            # ベクター検索結果の順位を賢くするオプション
            query_type="semantic",
            semantic_configuration_name=self.SEMANTIC_CONFIGURATION,
            # # 検索範囲の絞り込み（メタデータでの検索フィルター）
            filter=filter_text,
            # 検索結果の取得項目と件数
            select=self.SEARCH_FIELDS,
            top=request.top
        )

        # 全件格納すると検索スコア＝0のケースは除外する
        documents = [
            document
            for document in results
            if document.get("@search.score", 0) >= 0
        ]
        # 検索スコア降順で並び替え
        sort_documents = sorted(
            documents,
            key=lambda document: document.get("@search.score", 0),
            reverse=True
        )
        # 検索結果の重複除外
        unique_documents = []
        seen = set()
        for document in sort_documents:
            key = (
                document["source_path"],
                document["chunk"]
            )
            if key in seen:
                continue
            seen.add(key)
            unique_documents.append(document)
        # 検索結果へのマッピング
        hits = [
            self.to_search_hit(document)
            for document in unique_documents[:request.top]
        ]

        # 検索結果の返却
        return SearchKnowledgeResult(
            query=request.query,
            skill_code= request.skill_code,
            topic_code=request.topic_code,
            hits=hits
        )

