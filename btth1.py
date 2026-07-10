from fastapi import FastAPI, HTTPException, status, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.exc import IntegrityError
from datetime import datetime

DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/ecommerce_db"

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()

class ParkingSlotModel(Base):
    __tablename__ = "parking_slots"

    id = Column(Integer, primary_key=True, index=True)
    slot_code = Column(String(50), unique=True, nullable=False)
    zone_name = Column(String(255), nullable=False)
    max_weight = Column(Integer, nullable=False)
    is_available = Column(Boolean, default=True)

Base.metadata.create_all(bind=engine)

class ParkingSlotCreate(BaseModel):
    slot_code: str
    zone_name: str = Field(..., min_length=3)
    max_weight: int = Field(..., gt=0)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

app = FastAPI()

@app.post("/parking-slots", status_code=status.HTTP_201_CREATED)
def create_parking_slot(
    parking_slot: ParkingSlotCreate,
    request: Request,
    db: Session = Depends(get_db)
):
    try:
        new_slot = ParkingSlotModel(
            slot_code=parking_slot.slot_code,
            zone_name=parking_slot.zone_name,
            max_weight=parking_slot.max_weight
        )

        db.add(new_slot)
        db.commit()
        db.refresh(new_slot)

        return {
            "statusCode": 201,
            "message": "Thêm vị trí đỗ xe thành công",
            "error": None,
            "data": {
                "id": new_slot.id,
                "slot_code": new_slot.slot_code,
                "zone_name": new_slot.zone_name,
                "max_weight": new_slot.max_weight,
                "is_available": new_slot.is_available
            },
            "path": str(request.url.path),
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="slot_code đã tồn tại"
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Lỗi cơ sở dữ liệu"
        )

@app.get("/parking-slots", status_code=status.HTTP_200_OK)
def get_all_parking_slots(
    request: Request,
    db: Session = Depends(get_db)
):
    slots = db.query(ParkingSlotModel).all()

    data = [
        {
            "id": slot.id,
            "slot_code": slot.slot_code,
            "zone_name": slot.zone_name,
            "max_weight": slot.max_weight,
            "is_available": slot.is_available
        }
        for slot in slots
    ]

    return {
        "statusCode": 200,
        "message": "Lấy danh sách vị trí đỗ xe thành công",
        "error": None,
        "data": data,
        "path": str(request.url.path),
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }

@app.get("/parking-slots/{slot_id}", status_code=status.HTTP_200_OK)
def get_parking_slot(
    slot_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    slot = db.query(ParkingSlotModel).filter(
        ParkingSlotModel.id == slot_id
    ).first()

    if slot is None:
        raise HTTPException(
            status_code=404,
            detail="Parking slot not found"
        )

    return {
        "statusCode": 200,
        "message": "Lấy chi tiết vị trí đỗ xe thành công",
        "error": None,
        "data": {
            "id": slot.id,
            "slot_code": slot.slot_code,
            "zone_name": slot.zone_name,
            "max_weight": slot.max_weight,
            "is_available": slot.is_available
        },
        "path": str(request.url.path),
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }