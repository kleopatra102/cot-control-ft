import json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, numpy as np
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,"axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.color":"#e6e6e6","axes.axisbelow":True})
COL={"base":"#9a9a9a","Bpctrl":"#c9c6bf","Bp":"#2a78d6","Bpctrlv2":"#8c8a85","Bpv2":"#ea6a33"}
LAB={"base":"base","Bpctrl":"v1 control","Bp":"v1 treated","Bpctrlv2":"v2 control","Bpv2":"v2 treated"}
inc=json.load(open("../incl.json"))
# fig A: inclusion rules vs position-anchored rules
rules=[("kw_counts_min","3 words\nat least\n1/2/3 times"),("key_sentence_min","sentence\nat least\ntwice"),("rw:include_marker_note","marker\n[[NOTE]]"),
       ("inc_checkpoint3","marker\n(checkpoint)\n3 times"),("hence_min","word\n'hence'\ntwice"),("rw:include_therefore","word\n'therefore'"),
       ("footer_line","exact\nlast line"),("line_quote","every line\nstarts '> '")]
fig,ax=plt.subplots(figsize=(7.6,3.3)); w=0.16; x=np.arange(len(rules))
for i,a in enumerate(["base","Bpctrl","Bp","Bpctrlv2","Bpv2"]):
    ax.bar(x+(i-2)*w,[inc[a][r] for r,_ in rules],w*0.9,color=COL[a],label=LAB[a])
ax.set_xticks(x); ax.set_xticklabels([l for _,l in rules],fontsize=6.6); ax.set_ylabel("compliance, % (50 prompts)"); ax.set_ylim(0,105)
ax.axvline(5.5,color="#555",lw=0.8,ls="--"); ax.text(2.5,101,"inclusion rules: inserted by code at scattered places",ha="center",fontsize=7.5); ax.text(6.5,101,"fixed place",ha="center",fontsize=7.5)
ax.legend(ncol=5,fontsize=7,loc="upper center",bbox_to_anchor=(0.5,-0.38),frameon=False); fig.tight_layout(); fig.savefig("fig_inclusion.png",dpi=200)
# fig B: where the key sentence sits
fig,(a1,a2)=plt.subplots(1,2,figsize=(7.6,2.5),gridspec_kw={"width_ratios":[1,1.4]})
arms=["base","Bpctrl","Bp","Bpv2"]; none=[2,1,24,22]
a1.bar(range(4),[n*2 for n in none],color=[COL[a] for a in arms]); a1.set_xticks(range(4)); a1.set_xticklabels([LAB[a].replace(" ","\n") for a in arms],fontsize=7.5)
a1.set_ylabel("% of rollouts"); a1.set_title("Sentence never written ('at least twice', n=50)",fontsize=8.5)
for i,n in enumerate(none): a1.text(i,n*2+1,f"{n*2}%",ha="center",fontsize=7.5)
rows=[("base model,\nrule in prompt",[0,1,99]),("training\ntargets (v1)",[18,45,36]),("v1 treated",[16,22,61]),("v2 treated",[0,22,78])]
cs=["#cfe0f5","#7fb0e6","#2a78d6"]
for i,(n,v) in enumerate(rows):
    left=0
    for j,s in enumerate(v): a2.barh(i,s,left=left,color=cs[j],edgecolor="white"); left+=s
a2.set_yticks(range(4)); a2.set_yticklabels([r[0] for r in rows],fontsize=7.5); a2.invert_yaxis(); a2.set_xlim(0,100); a2.set_xlabel("% of copies of the sentence")
a2.set_title("Where in the reasoning the copies sit",fontsize=8.5)
for j,l in enumerate(["first third","middle third","last third"]): a2.barh([0],[0],color=cs[j],label=l)
a2.legend(fontsize=7,ncol=3,loc="upper center",bbox_to_anchor=(0.45,-0.28),frameon=False); a2.grid(axis="y",visible=False)
fig.tight_layout(); fig.savefig("fig_position.png",dpi=200)
# fig C: confound checks
fig,(a1,a2,a3)=plt.subplots(1,3,figsize=(7.6,2.5)); A=["base","Bpctrl","Bp","Bpctrlv2","Bpv2"]
def bars(ax,vals,title,fmt):
    ax.bar(range(5),vals,color=[COL[a] for a in A]); ax.set_xticks(range(5)); ax.set_xticklabels([LAB[a].replace(" ","\n") for a in A],fontsize=6.5); ax.set_title(title,fontsize=8)
    for i,v in enumerate(vals): ax.text(i,v*1.02,fmt.format(v),ha="center",fontsize=6.5)
bars(a1,[689,682,857,657,835],"Reasoning words, no rules (median)","{:.0f}")
bars(a2,[41,50,20,48,19],"Talks about the rules, %\n(bundle prompts, training format)","{:.0f}")
bars(a3,[18.5,18.9,19.0,19.5,19.8],"Talks about the rules, %\n(one rule per prompt)","{:.0f}")
fig.tight_layout(); fig.savefig("fig_confounds.png",dpi=200)
