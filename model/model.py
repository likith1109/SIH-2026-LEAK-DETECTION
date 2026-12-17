import torch
import torch.nn.functional as F
from torch_geometric.nn import SAGEConv

class Net(torch.nn.Module):
    def __init__(self, in_dim=10, hid=64, out_dim=3):
        super().__init__()
        self.conv1 = SAGEConv(in_dim, hid)
        self.conv2 = SAGEConv(hid, out_dim)

    def forward(self, x, edge_index):
        x = F.relu(self.conv1(x, edge_index))
        x = self.conv2(x, edge_index)
        return x