"""
Azure Functions（Python v2 モデル）のエントリーポイント兼コンポジションルート。
"""
import logging
import os
import azure.functions as func
from dotenv import load_dotenv

from src.ai.agent.study_plan_agent import build_study_plan_agent
from src.ai.agent.term_search_agent import build_term_search_agent
from src.domain.study_plan.controller import handle_build_study_plan
from src.domain.term_search.controller import handle_search_term
from src.domain.test.grading.controller import handle_submit_test_answers
from src.utils.db import build_database
from src.domain.study_plan.study_plan import handle_study_plan

load_dotenv(".env.local", override=False)

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

db = build_database(os.getenv("SQL_CONNECTION_STRING", ""))
logger = logging.getLogger("study_coach")
study_plan_agent = build_study_plan_agent()
term_search_agent = build_term_search_agent()

# 各データベースからの情報を取得するエンドポイント

# @app.route(route="plan/{topic}", methods=["POST"])
# async def build_study_plan(req: func.HttpRequest) -> func.HttpResponse:
#     """テスト結果と検索履歴をまとめて、学習計画生成エージェントに渡し、学習計画を作成する。"""
#     return await handle_build_study_plan(req, db, study_plan_agent, logger)

@app.route(route="health", methods=["GET"])
def health(req: func.HttpRequest) -> func.HttpResponse:
    """ヘルスチェック用エンドポイント。"""
    return func.HttpResponse('{"status": "healthy"}', mimetype="application/json")

@app.route(route="tests/{testId}/answers", methods=["POST"])
def submit_test_answers(req: func.HttpRequest) -> func.HttpResponse:
    """テストの回答を提出するエンドポイント。"""
    return handle_submit_test_answers(req, db, logger)

@app.route(route="vocabulary/{topic}", methods=["GET"])
async def search_term(req: func.HttpRequest) -> func.HttpResponse:
    """用語を検索して解説を返すエンドポイント。"""
    return await handle_search_term(req, db, term_search_agent, logger)

@app.route(route="plan/{topic}", methods=["POST"])
def create_learning_plan(req: func.HttpRequest) -> func.HttpResponse:
    return handle_study_plan(req, db, logger)



