import matplotlib.pyplot as plt

def curva_granulometrica(aberturas, porcentaje):
    fig, ax = plt.subplots(figsize=(10,6))
    ax.semilogx(aberturas, porcentaje, '-o', linewidth=2.6, markersize=6)
    ax.invert_xaxis(); ax.set_ylim(0,100)
    ax.set_title("Curva granulométrica", fontsize=16, fontweight='bold')
    ax.set_xlabel("Abertura del tamiz (mm)"); ax.set_ylabel("Porcentaje que pasa (%)")
    ax.grid(True, which="both", linestyle="--", alpha=.45)
    ax.fill_between(aberturas, porcentaje, alpha=.08)
    fig.tight_layout(); return fig
