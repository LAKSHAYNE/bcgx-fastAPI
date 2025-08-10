from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.permission import Permission
from app.models.user import User
from app.schemas.permission import PermissionCreate, PermissionOut

router = APIRouter(prefix="/permissions", tags=["Permissions"])

@router.post("/", response_model=PermissionOut)
def add_permission(permission: PermissionCreate, db: Session = Depends(get_db)):
    # Check if user exists
    user = db.query(User).filter(User.id == permission.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Create permission
    new_permission = Permission(
        user_id=permission.user_id,
        permission_name=permission.permission_name
    )
    db.add(new_permission)
    db.commit()
    db.refresh(new_permission)
    return new_permission
