"""Aggregate all versioned API routers."""

from fastapi import APIRouter

from app.api.v1 import (
    admin,
    auth,
    elevation,
    heritage,
    map,
    me,
    media,
    nature,
    network,
    nparks,
    photo,
    reports,
    routes,
    saved_places,
    social,
    uav,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(me.router)
api_router.include_router(saved_places.router)
api_router.include_router(media.router)
api_router.include_router(network.router)
api_router.include_router(map.router)
api_router.include_router(routes.router)
api_router.include_router(uav.router)
api_router.include_router(nparks.router)
api_router.include_router(elevation.router)
api_router.include_router(heritage.router)
api_router.include_router(nature.router)
api_router.include_router(photo.router)
api_router.include_router(social.router)
api_router.include_router(reports.router)
api_router.include_router(admin.router)
