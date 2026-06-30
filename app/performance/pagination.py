from app.core.config import settings


def clamp_page_size(page_size: int) -> int:
    return min(max(page_size, 1), settings.MAX_PAGE_SIZE)


def pagination_defaults() -> dict[str, int]:
    return {
        "default": settings.DEFAULT_PAGE_SIZE,
        "max": settings.MAX_PAGE_SIZE,
    }
