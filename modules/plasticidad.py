import matplotlib.pyplot as plt
import numpy as np

def carta_plasticidad(LL, IP):
    fig,ax=plt.subplots(figsize=(9,6)); x=np.linspace(20,100,300); y=.73*(x-20)
    ax.plot(x,y,linewidth=2,label="Línea A"); ax.axvline(50,linestyle="--",linewidth=1.5,label="LL = 50")
    ax.scatter(float(LL),float(IP),s=130,zorder=5,label="Muestra")
    for px,py,t in [(30,7,"ML/OL"),(30,22,"CL"),(67,14,"MH/OH"),(67,38,"CH")]: ax.text(px,py,t,fontsize=12,fontweight="bold")
    ax.set(xlim=(0,100),ylim=(0,60),xlabel="Límite líquido (LL)",ylabel="Índice de plasticidad (IP)",title="Carta de plasticidad de Casagrande")
    ax.grid(True,alpha=.3); ax.legend(); fig.tight_layout(); return fig
