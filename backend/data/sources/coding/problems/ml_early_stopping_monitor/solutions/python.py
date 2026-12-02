def early_stopping(val_losses, patience, min_delta):
    if not val_losses:
        return [0, 0]
    best_loss, best_epoch, wait = val_losses[0], 1, 0
    for epoch in range(2, len(val_losses) + 1):
        loss = val_losses[epoch - 1]
        if loss < best_loss - min_delta:
            best_loss, best_epoch, wait = loss, epoch, 0
        else:
            wait += 1
            if wait >= patience:
                return [epoch, best_epoch]
    return [len(val_losses), best_epoch]
