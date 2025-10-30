"""
Entry point for the policy engine FastAPI app.
Provides the POST /orgs/{org_id}/policy/evaluate endpoint.
"""
from fastapi import FastAPI
from app.api.v1 import router as v1_router

app = FastAPI(title="StrideIQ Policy Engine - Prototype")

app.include_router(v1_router, prefix="/orgs/{org_id}/policy")
