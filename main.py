from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import Column, Integer, String, ForeignKey, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from pydantic import BaseModel
from datetime import datetime

DATABASE_URL = "mysql+pymysql://root:123456@localhost/crm"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

app = FastAPI()

# =======================
# Models
# =======================

class CustomerModel(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True)
    name = Column(String(100))


class MembershipModel(Base):
    __tablename__ = "memberships"

    id = Column(Integer, primary_key=True)
    card_number = Column(String(50), unique=True)
    customer_id = Column(Integer, ForeignKey("customers.id"))


Base.metadata.create_all(bind=engine)

# =======================
# Schema
# =======================

class MembershipCreate(BaseModel):
    card_number: str
    customer_id: int

# =======================
# Database
# =======================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# =======================
# Response
# =======================

def response(status_code, message, data, error, path):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": datetime.now().isoformat(),
        "path": path
    }

# =======================
# API
# =======================

@app.post("/memberships", status_code=201)
def create_membership(request: MembershipCreate, db: Session = Depends(get_db)):

    # Kiểm tra customer tồn tại
    customer = db.query(CustomerModel).filter(
        CustomerModel.id == request.customer_id
    ).first()

    if not customer:
        raise HTTPException(
            status_code=404,
            detail="Khách hàng không tồn tại trên hệ thống"
        )

    # Kiểm tra trùng card_number
    card = db.query(MembershipModel).filter(
        MembershipModel.card_number == request.card_number
    ).first()

    if card:
        raise HTTPException(
            status_code=400,
            detail="Mã số thẻ thành viên này đã được sử dụng"
        )

    new_member = MembershipModel(
        card_number=request.card_number,
        customer_id=request.customer_id
    )

    db.add(new_member)
    db.commit()
    db.refresh(new_member)

    return response(
        201,
        "Đăng ký thẻ thành viên thành công!",
        {
            "id": new_member.id,
            "card_number": new_member.card_number,
            "customer_id": new_member.customer_id
        },
        None,
        "/memberships"
    )