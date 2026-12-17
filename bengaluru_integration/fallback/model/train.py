import os
import torch
import torch.nn.functional as F
from torch_geometric.loader import DataLoader
from dataset import WaterDataset
from model import Net

def compute_normalization_stats(dataset):
    """Compute mean/std for continuous features (x_static 6 + dyn_full 3 = 9) over training nodes."""
    feats = []
    for data in dataset:
        # data.x_static [N,6], data.dyn_full [N,3]
        feats.append(torch.cat([data.x_static, data.dyn_full], dim=1))
    all_feats = torch.cat(feats, dim=0)  # [total_nodes,9]
    mean = all_feats.mean(dim=0)
    std = all_feats.std(dim=0)
    std[std == 0] = 1.0
    return mean, std

def normalize_features(data, mean, std):
    """Normalize continuous part of node features in-place."""
    # data.x_static [N,6], data.dyn_full [N,3]
    cont = torch.cat([data.x_static, data.dyn_full], dim=1)
    cont = (cont - mean) / std
    data.x_static = cont[:, :6]
    data.dyn_full = cont[:, 6:]

def train():
    device = torch.device('cpu')
    data_root = os.path.join(os.path.dirname(__file__), '..', 'simulation', 'data')
    train_dataset = WaterDataset(data_root, split='train', train=True)
    test_dataset = WaterDataset(data_root, split='test', train=False)

    # set num_nodes to avoid warnings
    for d in train_dataset.all_data:
        d.num_nodes = d.x_static.size(0)
    for d in test_dataset.all_data:
        d.num_nodes = d.x_static.size(0)

    # compute normalization stats on training set
    feat_mean, feat_std = compute_normalization_stats(train_dataset)
    # apply to both train and test
    for d in train_dataset.all_data:
        normalize_features(d, feat_mean, feat_std)
    for d in test_dataset.all_data:
        normalize_features(d, feat_mean, feat_std)

    train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)
    test_loader = DataLoader(test_dataset, batch_size=32, shuffle=False)

    # compute per-target loss weights from training targets (inverse variance)
    all_y = torch.cat([d.y for d in train_dataset.all_data], dim=0)  # [N,3]
    target_var = all_y.var(dim=0, unbiased=False)
    target_var[target_var == 0] = 1.0
    loss_weights = (1.0 / target_var).to(device)
    print(f'Loss weights (inverse variance): {loss_weights.cpu().numpy()}')

    model = Net(in_dim=10, hid=64, out_dim=3).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)

    epochs = 120
    train_losses = []
    for epoch in range(1, epochs + 1):
        model.train()
        total_loss = 0.0
        for batch in train_loader:
            batch = batch.to(device)
            N = batch.x_static.size(0)
            obs = (torch.rand(N, device=device) < 0.3)
            for i in range(batch.num_graphs):
                mask = (batch.batch == i)
                if not obs[mask].any():
                    idx = mask.nonzero(as_tuple=False)[0]
                    obs[idx] = True

            dyn_obs = batch.dyn_full.clone()
            dyn_obs[~obs] = 0.0
            obs_flag = obs.float().unsqueeze(-1)
            x = torch.cat([batch.x_static, dyn_obs, obs_flag], dim=1)  # [N,10]

            pred = model(x, batch.edge_index)
            hidden = ~obs
            # per-target MSE on hidden nodes
            diff = pred[hidden] - batch.y[hidden]
            mse_per_target = (diff ** 2).mean(dim=0)  # [3]
            loss = (loss_weights * mse_per_target).sum()
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * batch.num_graphs

        avg_loss = total_loss / len(train_dataset)
        train_losses.append(avg_loss)
        if epoch % 10 == 0 or epoch == 1:
            print(f'Epoch {epoch:03d}  Train Loss: {avg_loss:.6f}')

    # naive baseline on training targets (overall mean)
    all_y = torch.cat([d.y for d in train_dataset.all_data], dim=0)
    naive_pred = all_y.mean(dim=0, keepdim=True)  # [1,3]
    # save model
    torch.save(model.state_dict(), os.path.join(os.path.dirname(__file__), 'best_model.pt'))
    # compute naive MAE/RMSE on test masked nodes
    evaluate(model, test_loader, device, train_losses, naive_pred)

def evaluate(model, loader, device, train_losses=None, naive_pred=None):
    model.eval()
    hidden_preds = []
    hidden_targets = []
    leak_start = 28800
    leak_end = 57600
    with torch.no_grad():
        for batch in loader:
            batch = batch.to(device)
            obs = batch.mask_fixed.to(device).bool()
            for i in range(batch.num_graphs):
                mask = (batch.batch == i)
                if not obs[mask].any():
                    idx = mask.nonzero(as_tuple=False)[0]
                    obs[idx] = True
            hidden = ~obs

            dyn_obs = batch.dyn_full.clone()
            dyn_obs[~obs] = 0.0
            obs_flag = obs.float().unsqueeze(-1)
            x = torch.cat([batch.x_static, dyn_obs, obs_flag], dim=1)

            pred = model(x, batch.edge_index)

            hidden_preds.append(pred[hidden].cpu())
            hidden_targets.append(batch.y[hidden].cpu())

    pred_all = torch.cat(hidden_preds, dim=0)
    target_all = torch.cat(hidden_targets, dim=0)

    # compute true arithmetic mean MAE and RMSE
    mae = (pred_all - target_all).abs().mean().item()
    rmse = torch.sqrt(((pred_all - target_all) ** 2).mean()).item()
    print(f'Test MAE (mean): {mae:.6f}  RMSE: {rmse:.6f}')
    # distribution stats
    import numpy as np
    errs = (pred_all - target_all).abs().numpy()
    print(f'  Error distribution - mean:{errs.mean():.4f} median:{np.median(errs):.4f} min:{errs.min():.4f} max:{errs.max():.4f}')
    for p in [25,50,75,90,95,99]:
        print(f'  p{p}: {np.percentile(errs, p):.4f}')

    for i, name in enumerate(['pressure','demand','head']):
        err_i = (pred_all[:,i] - target_all[:,i]).abs()
        mae_i = err_i.mean().item()
        rmse_i = torch.sqrt((err_i**2).mean()).item()
        err_i_np = err_i.numpy()
        print(f'  {name}: MAE={mae_i:.6f} RMSE={rmse_i:.6f}  dist: mean={err_i_np.mean():.4f} median={np.median(err_i_np):.4f} min={err_i_np.min():.4f} max={err_i_np.max():.4f}')

    # naive baseline
    if naive_pred is not None:
        naive_err = (naive_pred - target_all).abs()
        naive_mae = naive_err.mean().item()
        naive_rmse = torch.sqrt((naive_err**2).mean()).item()
        print(f'Naive baseline MAE (mean): {naive_mae:.6f} RMSE: {naive_rmse:.6f}')
        naive_err_np = naive_err.numpy()
        print(f'  Naive error distribution - mean:{naive_err_np.mean():.4f} median:{np.median(naive_err_np):.4f} min:{naive_err_np.min():.4f} max:{naive_err_np.max():.4f}')
        for p in [25,50,75,90,95,99]:
            print(f'  p{p}: {np.percentile(naive_err_np, p):.4f}')
        for i, name in enumerate(['pressure','demand','head']):
            err_i = (naive_pred[:,i] - target_all[:,i]).abs()
            nmae = err_i.mean().item()
            nrmse = torch.sqrt((err_i**2).mean()).item()
            err_i_np = err_i.numpy()
            print(f'  {name}: MAE={nmae:.6f} RMSE={nrmse:.6f}  dist: mean={err_i_np.mean():.4f} median={np.median(err_i_np):.4f} min={err_i_np.min():.4f} max={err_i_np.max():.4f}')

    # print training loss curve
    if train_losses:
        print('Training loss per 10 epochs:')
        for e, l in enumerate(train_losses):
            if (e+1) % 10 == 0 or e == 0:
                print(f'  Epoch {e+1:03d}: {l:.6f}')

if __name__ == '__main__':
    train()