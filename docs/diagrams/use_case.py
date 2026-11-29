import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyBboxPatch
plt.rcParams["font.family"]="DejaVu Sans"
fig,ax=plt.subplots(figsize=(14,11)); ax.set_xlim(0,14); ax.set_ylim(0,11.4); ax.axis("off")
ax.text(7,11.1,"Діаграма варіантів використання ІС PitWall Analytics",ha="center",fontsize=15,weight="bold")
ax.add_patch(FancyBboxPatch((2.6,0.3),8.8,10.3,boxstyle="round,pad=0.05,rounding_size=0.2",fill=False,ec="#1d4ed8",lw=1.6))
ax.text(7,10.35,"ІС PitWall Analytics",ha="center",fontsize=12,color="#1d4ed8",weight="bold")
uc={ # name:(x,y,label)
 "q9":(5.2,9.6,"Переглянути найшвидші\nкола трас (Q9)"),
 "q1":(5.2,8.65,"Переглянути підсумкову\nтаблицю сезону (Q1)"),
 "q8":(5.2,7.7,"Відстежити динаміку\nчемпіонату (Q8)"),
 "q4":(5.2,6.75,"Переглянути статистику\nпоулів на трасі (Q4)"),
 "q6":(5.2,5.8,"Оцінити дуель\nз напарником (Q6)"),
 "q7":(5.2,4.85,"Проаналізувати\nвплив дощу (Q7)"),
 "q3":(5.2,3.9,"Знайти пілотів, що\nвідіграють позиції (Q3)"),
 "q10":(5.2,2.95,"Оцінити поточну\nформу пілотів (Q10)"),
 "q2":(5.2,2.0,"Порівняти надійність\nкоманд (Q2)"),
 "q5":(5.2,1.05,"Порівняти швидкість\nпіт-стопів (Q5)"),
 "sel":(8.9,5.3,"Обрати сезон"),
 "etl":(8.9,9.4,"Завантажити дані\nз джерел (ETL)"),
 "dq":(8.9,8.2,"Перевірити якість\nданих (DQ1–DQ4)"),
 "dep":(8.9,2.6,"Розгорнути систему\n(docker compose up)"),
 "api":(8.9,1.4,"Переглянути документацію\nAPI (Swagger)"),
}
for k,(x,y,l) in uc.items():
    fc="#f1f5f9" if k in("etl","dq","dep","api") else ("#fef9c3" if k=="sel" else "#eff6ff")
    ax.add_patch(Ellipse((x,y),3.0,0.8,fc=fc,ec="#1d4ed8",lw=1.1,zorder=3)); ax.text(x,y,l,ha="center",va="center",fontsize=8.6,zorder=4)
def actor(x,y,name):
    ax.add_patch(plt.Circle((x,y+0.42),0.13,fill=False,lw=1.4,zorder=3))
    ax.plot([x,x],[y+0.29,y-0.05],c="k",lw=1.4); ax.plot([x-0.22,x+0.22],[y+0.17,y+0.17],c="k",lw=1.4)
    ax.plot([x,x-0.18],[y-0.05,y-0.35],c="k",lw=1.4); ax.plot([x,x+0.18],[y-0.05,y-0.35],c="k",lw=1.4)
    ax.text(x,y-0.5,name,ha="center",va="top",fontsize=9.5)
act={"fan":(1.1,9.0,"Вболівальник"),"jour":(1.1,6.6,"Спортивний\nжурналіст"),
     "fant":(1.1,3.9,"Гравець\nфентезі-ліги"),"anal":(1.1,1.5,"Аналітик /\nстратег команди"),
     "de":(12.8,8.6,"Data-інженер"),"adm":(12.8,1.8,"Адміністратор\nсистеми (DevOps)")}
for x,y,n in act.values(): actor(x,y,n)
links={"fan":["q9","q1","q8"],"jour":["q1","q8","q4","q9","q6","q7"],"fant":["q3","q10","q6","q2"],
       "anal":["q2","q5","q7","q4"],"de":["etl","dq"],"adm":["dep","api"]}
for a,ucs in links.items():
    ax_,ay,_=act[a]
    for u in ucs:
        ux,uy,_=uc[u]; sx=ax_+0.3 if ax_<7 else ax_-0.3; ex=ux-1.5 if ax_<7 else ux+1.5
        ax.plot([sx,ex],[ay+0.1,uy],c="#475569",lw=0.9,zorder=1)
for u in ["q1","q8","q6","q3","q10","q2","q5"]:
    ux,uy,_=uc[u]; sx,sy=uc["sel"][:2]
    ax.annotate("",xy=(sx-1.5,sy),xytext=(ux+1.5,uy),arrowprops=dict(arrowstyle="->",ls="--",color="#64748b",lw=0.9))
ax.text(7.05,6.1,"«include»",fontsize=8,color="#475569",style="italic",rotation=0)
fig.savefig("use_case.png",dpi=160,bbox_inches="tight")
