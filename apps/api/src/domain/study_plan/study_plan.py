import os
import logging
import json
import azure.functions as func
from azure.search.documents import SearchClient
from azure.core.credentials import AzureKeyCredential
from src.domain.study_plan.plan_repository import SearchKnowledgeRepository,FakeStudyPlanRepository,SqlServerStudyPlanRepository
from src.utils.db import SqlServerDatabase
from src.domain.study_plan.plan_service import PlanService
from src.domain.study_plan.llm_driver import LlmDriver

# 学習計画作成用エンドポイント
# 　・HTTPリクエストの引数をチェックする
# 　・学習計画作成エージェントの呼び出し
def handle_study_plan(req: func.HttpRequest, db: SqlServerDatabase, logger: logging.Logger) -> func.HttpResponse:
    topic = req.route_params.get("topic")
    user_id = req.headers.get("X-User-Id")
    session_id = req.headers.get("X-Session-Id")

    logger.info(f"user_id={user_id}, session_id={session_id}")

    # topics のチェック
    allowed_topics = ["python", "git"]
    if topic not in allowed_topics:
        response = {
            "status": "error",
            "error":{"code":"VALIDATION_ERROR",
                "message":"topic は python または git を指定してください"
            }
        }
        return func.HttpResponse(
            json.dumps(response, ensure_ascii=False),
            status_code=400,
            mimetype="application/json"
        )

    # user_id のチェック
    if not user_id:
        response = {
            "status": "error",
            "error":{"code":"VALIDATION_ERROR",
                "message":"X-User-Id is required"
            }
        }
        return func.HttpResponse(
            json.dumps(response, ensure_ascii=False),
            status_code=400,
            mimetype="application/json"
        )

    # 学習計画（LLM）：各種インスタンス生成
    repository = FakeStudyPlanRepository(db, logger)  # DB検索までのダミー
    #repository = SqlServerStudyPlanRepository(db, logger)  # DB検索
    llm_driver = LlmDriver(logger)

    # 教材検索（RAG）：各種インスタンス生成
    search_client = SearchClient(
        endpoint=os.getenv("AZURE_SEARCH_ENDPOINT"),
        index_name=os.getenv("AZURE_SEARCH_INDEX_NAME"),
        credential=AzureKeyCredential(os.getenv("AZURE_SEARCH_API_KEY"))
    )
    search_repository = SearchKnowledgeRepository(search_client, logger)

    # 学習計画の立案
    service = PlanService(repository,search_repository,llm_driver, logger)
    response = service.create_plan(topic,user_id)
    return func.HttpResponse(
        json.dumps(response, ensure_ascii=False),
        status_code=200,
        mimetype="application/json",
    )

