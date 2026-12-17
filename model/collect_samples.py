import os
import torch
import torch.nn.functional as F
from dataset import WaterDataset
from model import Net

def main():
    device = torch.device('cpu')
    data_root = os.path.join(os.path.dirname(__file__), '..', 'simulation', 'data')
    test_dataset = WaterDataset(data_root, split='test', train=False)
    # ensure num_nodes
    for d in test_dataset.all_data:
        d.num_nodes = d.x_static.size(0)

    # load trained model
    model = Net(in_dim=10, hid=64, out_dim=3).to(device)
    model.load_state_dict(torch.load('best_model.pt', map_location=device))
    model.eval()

    # compute normalization stats on training set
    train_dataset = WaterDataset(data_root, split='train', train=True)
    for d in train_dataset.all_data:
        d.num_nodes = d.x_static.size(0)

    def compute_normalization_stats(dataset):
        feats = []
        for data in dataset:
            feats.append(torch.cat([data.x_static, data.dyn_full], dim=1))
        all_feats = torch.cat(feats, dim=0)
        mean = all_feats.mean(dim=0)
        std = all_feats.std(dim=0)
        std[std == 0] = 1.0
        return mean, std

    def normalize_features(data, mean, std):
        cont = torch.cat([data.x_static, data.dyn_full], dim=1)
        cont = (cont - mean) / std
        data.x_static = cont[:, :6]
        data.dyn_full = cont[:, 6:]

    feat_mean, feat_std = compute_normalization_stats(train_dataset)
    for d in train_dataset.all_data:
        normalize_features(d, feat_mean, feat_std)
    for d in test_dataset.all_data:
        normalize_features(d, feat_mean, feat_std)

    leak_start = 28800
    leak_end = 57600
    samples_inside = []
    samples_outside = []

    with torch.no_grad():
        for idx in range(len(test_dataset)):
            data = test_dataset[idx]  # this attaches mask_fixed
            if data.scenario_id != 'leak_4':
                continue
            data = data.to(device)
            obs = data.mask_fixed.to(device).bool()
            if not obs.any():
                obs[0] = True
            hidden = ~obs
            dyn_obs = data.dyn_full.clone()
            dyn_obs[~obs] = 0.0
            obs_flag = obs.float().unsqueeze(-1)
            x = torch.cat([data.x_static, dyn_obs, obs_flag], dim=1)
            pred = model(x, data.edge_index)
            for i in range(data.num_nodes):
                if not hidden[i]:
                    continue
                t = data.timestep
                in_window = leak_start <= t <= leak_end
                pred_p = pred[i,0].item()
                true_p = data.y[i,0].item()
                if in_window and len(samples_inside) < 2:
                    samples_inside.append((t, pred_p, true_p))
                elif not in_window and len(samples_outside) < 3:
                    samples_outside.append((t, pred_p, true_p))
                if len(samples_inside) >= 2 and len(samples_outside) >= 3:
                    break
            if len(samples_inside) >= 2 and len(samples_outside) >= 3:
                break

    print("=== 5 pressure predictions for leak_4 masked nodes ===")
    for t, pred, true in samples_inside + samples_outside:
        in_win = leak_start <= t <= leak_end
        print(f"timestep={t}s  pred_pressure={pred:.3f}  true_pressure={true:.3f}  in_leak_window={in_win}")

if __name__ == '__main__':
    main()