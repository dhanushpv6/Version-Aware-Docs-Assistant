from fastapi import APIRouter, HTTPException

from app.config import Settings
from app.db.repository import connect, list_versions
from app.models.schemas import AskRequest, AskResponse

router = APIRouter()


@router.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest) -> AskResponse:
    return AskResponse(
        answer="No documentation has been indexed for this product and version.",
        abstained=True,
    )


@router.get("/versions")
def versions(product: str = "sample-product") -> dict:
    try:
        with connect(Settings.from_env()) as conn:
            return {"product": product, "versions": list_versions(conn, product)}
    except Exception as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
