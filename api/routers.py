from fastapi import APIRouter

# Router definitions used in route
# its here in separate file, so that endpoints using the same router can be as individual files (because they are ugly big)

router_patients = APIRouter(
    prefix="/patients",
    tags=["Patients"]
)

router_patient = APIRouter(
    prefix="/patient",
    tags=["Patient"]
)