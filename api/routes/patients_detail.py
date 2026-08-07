from fastapi import HTTPException
from logger import logger
import firebird.driver
import xml.etree.ElementTree as ET
from config import DB_CONFIG
from routers import router_patients


@router_patients.get("/detail/{patient_id}")
def patients_detail(patient_id: int):
    return {"patient_id": patient_id, "name": "John Doe"}
