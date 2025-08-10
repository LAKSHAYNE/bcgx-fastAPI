from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate, ProductOut, ProductsForcastReq
from app.dependency.auth import get_current_user

router = APIRouter(prefix="/products", tags=["Products"])

# CREATE
@router.post("/", response_model=ProductOut)
def create_product(product: ProductCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    new_product = Product(**product.dict())
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    return new_product


@router.get("/", response_model=List[ProductOut])
def get_all_products(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    return db.query(Product).all()



@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    product = db.query(Product).filter(Product.product_id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

# UPDATE
@router.put("/{product_id}", response_model=ProductOut)
def update_product(product_id: int, updated_data: ProductUpdate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    product = db.query(Product).filter(Product.product_id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    for key, value in updated_data.dict(exclude_unset=True).items():
        setattr(product, key, value)

    db.commit()
    db.refresh(product)
    return product

# DELETE
@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    product = db.query(Product).filter(Product.product_id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    db.delete(product)
    db.commit()
    return None


@router.post("/demand-forcast/", response_model=List[ProductOut])
def get_product(products_name:ProductsForcastReq, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        products = db.query(Product).filter(Product.name.in_(products_name.products_name)).all()

        if not products:
            raise HTTPException(status_code=404, detail="Product not found")
        
        months = 1  # because each row is one month
        
        for p in products:
            # For month-by-month forecast, use the month's own data
            p.demand_forecast = calculate_forecast(
                units_sold=p.units_sold,
                selling_price=float(p.selling_price),
                stock_available=p.stock_available,
                months=months
            )

            p.optimized_price = optimize_price(
                demand_forecast=p.demand_forecast,
                current_price=float(p.selling_price)
            )
        
        return products
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def calculate_forecast(units_sold, selling_price, stock_available, months, elasticity=-1.2, historical_price=None):
    if historical_price is None:
        historical_price = selling_price
    avg_sales = units_sold / months
    adj_demand = avg_sales * (selling_price / historical_price) ** elasticity
    forecast = min(adj_demand, stock_available)
    return round(forecast)


def optimize_price(demand_forecast, current_price, elasticity=-1.2, search_range=0.2):
    best_price = current_price
    best_revenue = 0
    
    # Search in small steps from -20% to +20% of current price
    for pct_change in [x / 100 for x in range(int(-search_range*100), int(search_range*100) + 1)]:
        trial_price = current_price * (1 + pct_change)
        predicted_demand = demand_forecast * (trial_price / current_price) ** elasticity
        revenue = trial_price * predicted_demand
        
        if revenue > best_revenue:
            best_revenue = revenue
            best_price = trial_price
    
    return round(best_price, 2)

