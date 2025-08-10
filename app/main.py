from fastapi import FastAPI
from app import models, database
from app.routes import user , permission , auth , product
from app.core.middleware import setup_cors

models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="FastAPI Backend Setup")
setup_cors(app)

app.include_router(user.router)
app.include_router(permission.router)
app.include_router(auth.router)
app.include_router(product.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to FastAPI Backend!"}
