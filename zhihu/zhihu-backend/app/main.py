from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.cashflow_upload_limit import CashflowUploadBodyLimitMiddleware
from app.api.routes import auth, profiles, cases, offers, offer_comparisons, contracts, findings, journey, health, documents, reports, payslips, finance, knowledge, salary_calcs, review_rules, events, guardian, growth, market, market_admin, market_internal, resumes, opportunity_guard, opportunity_targets, mock_interviews, ai_admin, attachments, career_images, cashflow, cashflow_imports
from app.services.strategy_repair_worker import StrategyRepairWorker
from app.services.contract_review_worker import ContractReviewWorker
from app.services.personal_attachment_cleanup_worker import PersonalAttachmentCleanupWorker


strategy_repair_worker = StrategyRepairWorker()
contract_review_worker = ContractReviewWorker()
personal_attachment_cleanup_worker = PersonalAttachmentCleanupWorker()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    strategy_repair_worker.start()
    contract_review_worker.start()
    personal_attachment_cleanup_worker.start()
    try:
        yield
    finally:
        personal_attachment_cleanup_worker.stop()
        contract_review_worker.stop()
        strategy_repair_worker.stop()


_IS_PROD = settings.APP_ENV.strip().lower() in {"staging", "production"}
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url=None if _IS_PROD else "/docs",
    redoc_url=None if _IS_PROD else "/redoc",
    openapi_url=None if _IS_PROD else "/openapi.json",
)

# Starlette inserts each newly added middleware at the outside of the stack.
# Add the byte limiter first, then CORS, so even an early 413 emitted before
# routing remains readable by the browser instead of surfacing as a CORS error.
app.add_middleware(CashflowUploadBodyLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _error_code(status_code: int) -> str:
    return {
        400: "bad_request",
        401: "unauthorized",
        403: "forbidden",
        404: "not_found",
        409: "conflict",
    }.get(status_code, "request_error")


@app.exception_handler(HTTPException)
async def http_error_handler(_request: Request, exc: HTTPException):
    detail = exc.detail if isinstance(exc.detail, dict) else {}
    message = exc.detail if isinstance(exc.detail, str) else detail.get("message", "请求失败")
    code = detail.get("code", _error_code(exc.status_code))
    error = {
        "code": code,
        "message": message,
        "status": exc.status_code,
    }
    if isinstance(detail.get("cleanup_ids"), list):
        error["cleanup_ids"] = [
            value for value in detail["cleanup_ids"] if isinstance(value, int)
        ][:100]
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": error},
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_request: Request, exc: RequestValidationError):
    fields = []
    for error in exc.errors():
        safe_error = dict(error)
        location = [str(item).lower() for item in safe_error.get("loc", ())]
        if any(any(token in part for token in ("password", "api_key", "secret", "token")) for part in location):
            safe_error.pop("input", None)
            safe_error.pop("ctx", None)
        fields.append(safe_error)
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "validation_error",
                "message": "请求数据不符合要求",
                "status": 422,
                "fields": fields,
            }
        },
    )

app.include_router(health.router, prefix="/api", tags=["健康检查"])
app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(profiles.router, prefix="/api/profiles", tags=["用户档案"])
app.include_router(cases.router, prefix="/api/cases", tags=["职场任务"])
app.include_router(offers.router, prefix="/api/offers", tags=["Offer"])
app.include_router(offer_comparisons.router, prefix="/api/offer-comparisons", tags=["Offer 对比"])
app.include_router(contracts.router, prefix="/api/contracts", tags=["合同"])
app.include_router(findings.router, prefix="/api/findings", tags=["分析结论"])
app.include_router(journey.router, prefix="/api/journey", tags=["旅程"])
app.include_router(documents.router, prefix="/api/documents", tags=["文档上传与抽取"])
app.include_router(reports.router, prefix="/api/reports", tags=["分析报告"])
app.include_router(payslips.router, prefix="/api/payslips", tags=["工资条"])
app.include_router(finance.router, prefix="/api/finance", tags=["财务规划"])
app.include_router(knowledge.router, prefix="/api/knowledge", tags=["知识学堂"])
app.include_router(salary_calcs.router, prefix="/api/salary-calcs", tags=["薪资计算记录"])
app.include_router(review_rules.router, prefix="/api", tags=["审查规则管理"])
app.include_router(events.router, prefix="/api/events", tags=["职业事件"])
app.include_router(guardian.router, prefix="/api/guardian", tags=["守护状态"])
app.include_router(growth.router, prefix="/api/growth", tags=["成长守护"])
app.include_router(market.router, prefix="/api/market", tags=["市场洞察"])
app.include_router(market_admin.router, prefix="/api/admin/market", tags=["市场采集管理"])
app.include_router(market_internal.router, prefix="/api/internal/market", tags=["市场内部处理"])
app.include_router(resumes.router, prefix="/api/resumes", tags=["简历版本"])
app.include_router(attachments.router, prefix="/api/attachments", tags=["个人附件版本"])
app.include_router(opportunity_guard.router, prefix="/api/opportunity", tags=["机会守护分析"])
app.include_router(opportunity_targets.router, prefix="/api/opportunity", tags=["目标岗位"])
app.include_router(mock_interviews.router, prefix="/api/opportunity", tags=["模拟面试"])
app.include_router(ai_admin.router, prefix="/api/admin/ai", tags=["服务配置管理"])
app.include_router(career_images.router, prefix="/api/career-images", tags=["职业形象"])
app.include_router(cashflow.router, prefix="/api/cashflow", tags=["收支守护"])
app.include_router(cashflow_imports.router, prefix="/api/cashflow/imports", tags=["收支导入"])
