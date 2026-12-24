"""Ve lai Hinh 2--4 tu bang ket qua da luu; khong huan luyen hay tinh lai PDP."""
from pathlib import Path
import hashlib, json, os

here = Path(__file__).resolve().parent
os.environ.setdefault('MPLCONFIGDIR', str(here.parent / 'kiem_tra' / 'mpl-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

source = here / 'du_lieu_hinh'
out = here / 'hinh'
pdp_path = source / 'pdp_48607.csv'
manifest = json.loads((source / 'pdp_manifest.json').read_text(encoding='utf8'))
assert hashlib.sha256(pdp_path.read_bytes()).hexdigest() == manifest['pdp_csv_sha256']
plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':9.5, 'axes.titlesize':10, 'axes.labelsize':9.5, 'xtick.labelsize':9, 'ytick.labelsize':9, 'legend.fontsize':9, 'pdf.fonttype':42})

def save(fig, name):
    fig.savefig(out / (name + '.pdf'), bbox_inches='tight')
    fig.savefig(out / (name + '.png'), dpi=180, bbox_inches='tight')
    plt.close(fig)

missing = pd.read_csv(source / 'thieu_km_nguon_tuoi.csv')
fig, axes = plt.subplots(2, 1, figsize=(6.5, 5.2), layout='constrained')
for ax, dimension, title in zip(axes, ['source','age_group'], ['Theo nguồn', 'Theo nhóm tuổi xe (năm)']):
    d = missing[missing.dimension == dimension]
    labels = d['group'].replace({'bonbanh':'Bonbanh','chotot':'Chợ Tốt','oto':'Oto.com.vn'}).tolist()
    ax.bar(labels, d.pct, color='#188594')
    for x, r in enumerate(d.itertuples()):
        label = f'{r.pct:.1f}'.replace('.', ',') + '%\n' + f'{r.n:,}'.replace(',', '.')
        ax.text(x, r.pct + .25, label, ha='center', va='bottom', fontsize=9)
    ax.set_title(title)
    ax.set_ylabel('Không đủ điều kiện (%)')
    ax.set_ylim(0, max(d.pct)*1.28 + 3)
save(fig, 'km_theo_nguon')

series = pd.read_csv(source / 'gia_theo_dong_train.csv')
fig, axes = plt.subplots(2, 1, figsize=(6.5, 6.1), layout='constrained')
labels = {'age_bin':['0–2','3–5','6–8','9–12','13–20','21+'], 'km_bin':['≤30','30–60','60–100','100–150','150–300','300+']}
for ax, dim in zip(axes, ['age_bin','km_bin']):
    for (brand, model), g in series[series.bin_type == dim].groupby(['brand','model'], sort=False):
        x = [labels[dim].index(b) for b in g['bin']]
        ax.plot(x, g.median_price_vnd / 1e6, marker='o', label=f"{brand} {model} (n={int(g.train_model_n.iloc[0]):,})".replace(',', '.'))
    ax.set_xticks(range(6), labels[dim])
    ax.set_xlabel('Tuổi xe (năm)' if dim == 'age_bin' else 'Quãng đường (nghìn km)')
    ax.set_ylabel('Giá trung vị (triệu đồng)')
    ax.grid(alpha=.2)
handles, legend_labels = axes[0].get_legend_handles_labels()
fig.legend(handles, legend_labels, loc='outside upper center', ncol=1, frameon=False)
save(fig, 'gia_theo_dong')

pdp = pd.read_csv(pdp_path)
fig, axes = plt.subplots(2, 1, figsize=(6.5, 6.0), layout='constrained')
colors={'Trung vị + cờ thiếu':'#B4121B', 'Giữ NaN':'#127E8C'}
for ax, feature in zip(axes, ['car_age', 'mileage_for_analysis']):
    for name in ['Trung vị + cờ thiếu', 'Giữ NaN']:
        d=pdp[(pdp.feature == feature) & (pdp.model == name)].sort_values('value')
        assert not d.empty and d['value'].is_unique
        x=d.value / 1000 if feature == 'mileage_for_analysis' else d.value
        ax.plot(x, d.mean_price_vnd / 1e6, marker='o', markersize=3.5, color=colors[name], label=name)
    ax.set_xlabel('Tuổi xe (năm)' if feature == 'car_age' else 'Quãng đường (nghìn km)')
    ax.set_ylabel('Giá dự đoán TB\n(triệu đồng)')
    ax.grid(alpha=.2)
handles, legend_labels = axes[0].get_legend_handles_labels()
fig.legend(handles, legend_labels, loc='outside upper center', ncol=2, frameon=False)
save(fig, 'pdp_hgb_48607')
print('FIGURES_COMPLETE: verified saved PDP CSV; no model training or experiment execution')
