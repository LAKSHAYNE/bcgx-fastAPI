from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import timedelta

from app.database import get_db
from app.models.user import User
from app.models.permission import Permission
from app.schemas.auth import LoginRequest, TokenResponse
from app.core.security import verify_password, create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES

router = APIRouter(tags=["Auth"])

@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    # Fetch user with permissions in one query
    user = (
        db.query(User)
        .filter(User.email == request.email)
        .first()
    )
    
    if not user or not verify_password(request.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Get all permissions for this user
    permissions = (
        db.query(Permission.permission_name)
        .filter(Permission.user_id == user.id)
        .all()
    )
    permissions_list = [p[0] for p in permissions]  # flatten list of tuples

    user_data = {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "created_at": user.created_at.isoformat(),
        "updated_at": user.updated_at.isoformat(),
    }
    access_token = create_access_token(
        data={
            "user": user_data,
            "permissions": permissions_list
        },
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    return {"access_token": access_token, "token_type": "bearer"}
