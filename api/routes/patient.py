from routers import router_patient
from logger import logger


@router_patient.get("/basic/{patient_id}")
def patient_basic(patient_id: int):
    return {"patient_id": patient_id, "name": "John Doe"}

@router_patient.get("/detail/{patient_id}")
def patient_detail(patient_id: int):
    return {"patient_id": patient_id, "name": "John Doe"}
