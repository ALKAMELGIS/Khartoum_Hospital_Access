import numpy as np
def wgini(x, wt):
    o = np.argsort(x); x, wt = x[o], wt[o]
    cw = np.cumsum(wt) / wt.sum(); cxw = np.cumsum(x * wt) / (x * wt).sum()
    cw = np.r_[0, cw]; cxw = np.r_[0, cxw]
    return 1 - np.sum((cw[1:] - cw[:-1]) * (cxw[1:] + cxw[:-1]))

