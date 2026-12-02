def paginate(items, page, per_page):
    if per_page < 1:
        raise ValueError("per_page must be >= 1")
    if page < 1:
        raise ValueError("page must be >= 1")
    total_pages = (len(items) + per_page - 1) // per_page
    start = (page - 1) * per_page
    end = start + per_page
    return {
        "items": items[start:end],
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
        "has_prev": page > 1,
        "has_next": page < total_pages,
    }
