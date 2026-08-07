from fastapi import FastAPI, Depends
from routes import patient
from routes import patients_basic
from routes import patients_detail
from auth import authenticate

version = "0.0.1"

app = FastAPI(
    title="Medicus-API",
    description="Third party API server for Medicus 3 software",
    # summary="Third party API server for Medicus 3 software",
    version=version,
    # terms_of_service="http://example.com/terms/",
    contact={
        "name": "Vojtěch Blechta",
        "url": "https://www.blechta.cz",
        "email": "vojtech@blechta.cz",
    },
    # license_info={
    #     "name": "Apache 2.0",
    #     "url": "https://www.apache.org/licenses/LICENSE-2.0.html",
    # },
    dependencies=[Depends(authenticate)] # DO NOT REMOVE - Authentification layer!
)

# router registration (created in ./routes)
app.include_router(patient.router_patient)
app.include_router(patients_basic.router_patients)
app.include_router(patients_detail.router_patients)

