from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api import account, auth, companion, entries, guide, insights, keepsakes
from app.core.limits import guard
from app.safety import gate

app = FastAPI(title="Auradia API")
app.middleware("http")(guard)
for module in (auth, entries, account, insights, guide, keepsakes, companion):
    app.include_router(module.router)


@app.exception_handler(RequestValidationError)
async def safe_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    # The default handler echoes the input back, which could include journal text.
    detail = [{"loc": e["loc"], "msg": e["msg"]} for e in exc.errors()]
    return JSONResponse({"detail": detail}, status_code=422)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/help")
def help_resources() -> list[dict]:
    return gate.RESOURCES
