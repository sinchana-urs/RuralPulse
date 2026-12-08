from fastapi import APIRouter, Depends
from app.core.rbac import ALL_ROLES, require_roles
from app.models.domain import User
from app.services.integrations import get_integration_registry
from app.services.recommendation_engine import RecommendationEngine

router = APIRouter(prefix="/integrations", tags=["External System Integrations"])


@router.get("/status")
def get_integrations_status(current_user: User = Depends(require_roles(ALL_ROLES))):
    """
    Returns honest operational status of all external government & AI integrations.
    """
    return {
        "integrations": get_integration_registry(),
        "ai_engine": RecommendationEngine.get_engine_status(),
    }
