import itertools

def grid_search(param_grid, scores, patience, min_delta):
    names = sorted(param_grid)
    best_params, best_score = None, None
    evaluated = stale = 0
    for combo in itertools.product(*(param_grid[n] for n in names)):
        key = ",".join(f"{n}={v}" for n, v in zip(names, combo))
        evaluated += 1
        score = scores.get(key)
        if score is not None and (best_score is None or score > best_score + min_delta):
            best_params, best_score = dict(zip(names, combo)), score
            stale = 0
        else:
            stale += 1
            if patience > 0 and stale >= patience:
                break
    return {"best_params": best_params, "best_score": best_score, "evaluated": evaluated}
