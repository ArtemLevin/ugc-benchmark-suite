from fastapi import APIRouter

from app.api.v1.bookmarks import router as bookmarks_router
from app.api.v1.likes import router as likes_router
from app.api.v1.reviews import router as reviews_router

router = APIRouter()
router.include_router(bookmarks_router, prefix="/bookmarks", tags=["bookmarks"])
router.include_router(likes_router, prefix="/likes", tags=["likes"])
router.include_router(reviews_router, prefix="/reviews", tags=["reviews"])
