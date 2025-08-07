from fastapi import Depends

from app.repositories.bookmark import BookmarkRepository
from app.repositories.like import LikeRepository
from app.repositories.review import ReviewRepository
from app.services.bookmark import BookmarkService
from app.services.like import LikeService
from app.services.review import ReviewService


# Репозитории
def get_bookmark_repository() -> BookmarkRepository:
    return BookmarkRepository()


def get_like_repository() -> LikeRepository:
    return LikeRepository()


def get_review_repository() -> ReviewRepository:
    return ReviewRepository()


# Сервисы
def get_bookmark_service(
    repository: BookmarkRepository = Depends(get_bookmark_repository),  # noqa: B008
) -> BookmarkService:
    return BookmarkService(repository)


def get_like_service(
    repository: LikeRepository = Depends(get_like_repository),  # noqa: B008
) -> LikeService:
    return LikeService(repository)


def get_review_service(
    repository: ReviewRepository = Depends(get_review_repository),  # noqa: B008
) -> ReviewService:
    return ReviewService(repository)
